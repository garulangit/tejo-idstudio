// Satu thread STA untuk seluruh masa hidup kamera. stdout hanya JSON Lines.
#include "device.hpp"
#include <windows.h>
#include <wincrypt.h>
#include <winrt/Windows.Foundation.h>
#include <winrt/Windows.Data.Json.h>
#include "preview.hpp"
#include <filesystem>
#include <iostream>
#include <regex>
#include <utility>

using namespace tj;
using std::string;
namespace fs = std::filesystem;
using winrt::Windows::Data::Json::JsonObject;
static string id(const JsonObject &q, const wchar_t *key) {
    auto text = winrt::to_string(q.GetNamedString(key));
    static const std::regex uuid("[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}");
    require(std::regex_match(text, uuid), "INTERNAL");
    return text;
}
static void emit(const string &fields) { std::cout << "{\"v\":1," << fields << "}" << std::endl; }
static string encode(const Bytes &bytes) {
    auto n = static_cast<DWORD>(bytes.size());
    DWORD length = 0, flags = CRYPT_STRING_BASE64 | CRYPT_STRING_NOCRLF;
    require(CryptBinaryToStringA(bytes.data(), n, flags, nullptr, &length), "INTERNAL");
    string result(length, '\0');
    require(CryptBinaryToStringA(bytes.data(), n, flags, result.data(), &length), "INTERNAL");
    result.resize(length);
    return result;
}
static void store(const fs::path &root, const string &token, const Bytes &data) {
    require(data.size() <= MaxPhoto && jpeg(data), "INVALID_JPEG");
    auto temp = root / (token + ".part"), dest = root / (token + ".jpg");
    auto file =
        CreateFileW(temp.c_str(), GENERIC_WRITE, 0, nullptr, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, nullptr);
    require(file != INVALID_HANDLE_VALUE, "WRITE_FAILED");
    DWORD size = 0;
    bool ok = WriteFile(file, data.data(), static_cast<DWORD>(data.size()), &size, nullptr) &&
              size == data.size() && FlushFileBuffers(file);
    CloseHandle(file);
    require(ok && MoveFileExW(temp.c_str(), dest.c_str(), MOVEFILE_WRITE_THROUGH), "WRITE_FAILED");
}
struct Bridge {
    Device &camera;
    fs::path root;
    string backend, stream, session, capture;
    bool probed = false, opened = false, hasFrame = false;
    Clock::time_point next{}, deadline{}, lastFrame{};
    unsigned long long sequence = 0;
    Preview preview;
    string ids() const { return "\"sessionId\":\"" + session + "\",\"captureId\":\"" + capture + "\""; }
    void fail(const string &reason) {
        if (!capture.empty()) {
            emit("\"type\":\"failed\"," + ids() + ",\"error\":\"" + reason + "\"");
            capture.clear();
        } else
            emit("\"type\":\"state\",\"state\":\"fault\",\"backend\":\"" + backend + "\",\"error\":\"" +
                 reason + "\"");
    }
    bool process(const string &line) {
        auto q = JsonObject::Parse(winrt::to_hstring(line));
        auto req = id(q, L"requestId");
        string prefix = "\"type\":\"reply\",\"requestId\":\"" + req + "\",";
        try {
            auto op = winrt::to_string(q.GetNamedString(L"op"));
            require(q.GetNamedNumber(L"v") == 1 && q.GetNamedNumber(L"timeoutMs") > 0, "UNSUPPORTED");
            string extra;
            if (op == "probe" && !probed) {
                string model = camera.probe();
                for (auto &ch : model)
                    if (ch < 32 || ch > 126 || ch == '"' || ch == '\\')
                        ch = ' ';
                require(!model.empty(), "NO_DEVICE");
                extra = ",\"devices\":[{\"id\":\"0\",\"model\":\"" + model + "\"}]";
                probed = true;
            } else if (op == "connect" && probed && !opened) {
                require(q.GetNamedString(L"deviceId") == L"0", "NO_DEVICE");
                camera.connect();
                opened = true;
                extra = ",\"battery\":" + std::to_string(camera.battery) +
                        ",\"iso\":" + std::to_string(camera.iso) + ",\"isoChoices\":[";
                for (auto choice: camera.isoChoices) {
                    if (extra.back() != '[') extra += ",";
                    extra += std::to_string(choice);
                }
                extra += "]";
            } else if (op == "focus" && !stream.empty() && hasFrame && capture.empty()) {
                camera.focus();
            } else if (op == "iso" && !stream.empty() && capture.empty()) {
                double value = q.GetNamedNumber(L"value");
                require(value >= 0 && value <= 65535 && value == static_cast<int>(value), "UNSUPPORTED");
                camera.setIso(static_cast<int>(value));
                extra = ",\"iso\":" + std::to_string(camera.iso);
            } else if (op == "live.start" && opened && stream.empty()) {
                camera.start();
                stream = req;
                lastFrame = Clock::now();
                hasFrame = false;
            } else if (op == "live.stop" && opened && capture.empty()) {
                camera.stop();
                stream.clear();
                hasFrame = false;
            } else if (op == "capture" && !stream.empty() && hasFrame && capture.empty()) {
                string sid = id(q, L"sessionId"), cid = id(q, L"captureId");
                require(session.empty() || session == sid, "STALE_SESSION");
                camera.poll(false);
                camera.press(q.GetNamedBoolean(L"autofocus", true));
                session = sid;
                capture = cid;
                deadline = Clock::now() + std::chrono::milliseconds(static_cast<int>(std::clamp(
                                              q.GetNamedNumber(L"timeoutMs"), 500.0, 30000.0)));
            } else if (op == "cancel" && !capture.empty() && capture == id(q, L"captureId") &&
                       session == id(q, L"sessionId")) {
                emit(prefix + "\"ok\":true");
                fail("CANCELLED");
                return false;
            } else if (op == "close") {
                emit(prefix + "\"ok\":true");
                if (!capture.empty())
                    fail("CANCELLED");
                return false;
            } else
                throw std::runtime_error("BUSY");
            emit(prefix + "\"ok\":true" + extra);
            return true;
        } catch (const std::runtime_error &e) {
            emit(prefix + "\"ok\":false,\"error\":\"" + e.what() + "\"");
        } catch (...) {
            emit(prefix + "\"ok\":false,\"error\":\"INTERNAL\"");
        }
        if (!capture.empty())
            fail("CANCELLED");
        return false;
    }
    void tick() {
        if (!opened || Clock::now() < next)
            return;
        next = Clock::now() + (capture.empty() ? 33ms : 35ms);
        const bool armed = !capture.empty();
        auto photo = camera.poll(armed);
        if (armed) {
            require(Clock::now() < deadline, camera.raw ? "RAW_ONLY" : "TIMEOUT");
            if (photo.empty())
                return;
            store(root, capture, photo);
            emit("\"type\":\"downloaded\"," + ids() + ",\"fileToken\":\"" + capture +
                 ".jpg\",\"bytes\":" + std::to_string(photo.size()));
            capture.clear();
            hasFrame = false;
            lastFrame = Clock::now();
        } else if (!stream.empty()) {
            auto bytes = camera.frame();
            require(Clock::now() - lastFrame < 9s, "EVF_TIMEOUT");
            if (bytes.empty())
                return;
            require(jpeg(bytes) && bytes.size() <= MaxFrame, "INVALID_JPEG");
            bytes = preview.fit(std::move(bytes));
            lastFrame = Clock::now();
            hasFrame = true;
            emit("\"type\":\"frame\",\"streamId\":\"" + stream + "\",\"seq\":" +
                 std::to_string(++sequence) + ",\"jpegBase64\":\"" + encode(bytes) + "\"");
        }
    }
    void run() {
        auto in = GetStdHandle(STD_INPUT_HANDLE);
        // Sleep(5) bisa dibulatkan ke 15,6 ms. Timer lokal hanya untuk EVF,
        // tanpa mengubah resolusi timer sistem atau penantian saat transfer.
        winrt::handle evfTimer{CreateWaitableTimerExW(nullptr, nullptr,
            CREATE_WAITABLE_TIMER_HIGH_RESOLUTION, TIMER_MODIFY_STATE | SYNCHRONIZE)};
        string line;
        try {
            while (std::cout.good()) {
                MSG msg;
                while (PeekMessageW(&msg, nullptr, 0, 0, PM_REMOVE)) {
                    TranslateMessage(&msg);
                    DispatchMessageW(&msg);
                }
                DWORD count = 0;
                if (!PeekNamedPipe(in, nullptr, 0, nullptr, &count, nullptr))
                    break;
                if (count) {
                    char chunk[4096];
                    DWORD n = 0;
                    if (!ReadFile(in, chunk, std::min<DWORD>(sizeof chunk, count), &n, nullptr) || !n)
                        break;
                    for (DWORD i = 0; i < n; i++) {
                        if (chunk[i] == '\n') {
                            if (!process(line))
                                return;
                            line.clear();
                        } else {
                            require(line.size() < 4096, "INTERNAL");
                            line += chunk[i];
                        }
                    }
                }
                tick();
                if (!stream.empty() && capture.empty() && evfTimer) {
                    LARGE_INTEGER delay{};
                    delay.QuadPart = -50'000; // Relatif 5 ms dalam satuan 100 ns.
                    if (SetWaitableTimer(evfTimer.get(), &delay, 0, nullptr, nullptr, FALSE) &&
                        WaitForSingleObject(evfTimer.get(), 16) == WAIT_OBJECT_0)
                        continue;
                }
                Sleep(5);
            }
            if (!capture.empty())
                fail("CANCELLED");
        } catch (const std::runtime_error &e) {
            fail(e.what());
        } catch (...) {
            fail("INTERNAL");
        }
    }
};
int wmain(int argc, wchar_t **argv) {
    if (argc != 3 || (wcscmp(argv[1], L"--usb") && wcscmp(argv[1], L"--edsdk")))
        return 2;
    SetErrorMode(SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX);
    try {
        winrt::init_apartment(winrt::apartment_type::single_threaded);
        struct Apartment { ~Apartment() { winrt::uninit_apartment(); } } apartment;
        bool usb = wcscmp(argv[1], L"--usb") == 0;
        auto camera = usb ? makeUsb() : makeSdk();
        Bridge{*camera, fs::path(argv[2]), usb ? "usb" : "canon"}.run();
        return 0;
    } catch (...) {
        return 3;
    }
}
