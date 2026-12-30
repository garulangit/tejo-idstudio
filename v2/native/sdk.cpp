#include "device.hpp"
#include "canon_api.hpp"
#include <cstring>
#include <cstdio>

namespace tj {
using namespace canon;
namespace {
class Eos final : public tj::Device {
    Api sdk;
    Handle camera = nullptr, pending = nullptr;
    bool initialized = false, opened = false, configured = false, live = false;
    bool connected = true, extend = false, duplicate = false, failed = false;
    Word originalOutput = 0, originalMode = 0, originalSave = 0;
    struct Ref {
        Api &api;
        Handle value = nullptr;
        ~Ref() {
            if (value)
                api.release(value);
        }
    };
    int savedIso = -1;
    // Retry hanya operasi idempoten, tidak pernah perintah jepret atau unduhan.
    template<class F> Word retry(F operation) {
        for (int i=0;;++i) {
            auto rc = operation();
            if ((rc != Busy && rc != BusyPTP) || i == 4) return rc;
            if (initialized) sdk.events();
            if (!connected) return 0x80;
            Sleep(80 * (i+1));
        }
    }
    static void check(Word code) {
        if (!code)
            return;
        if (code == Busy || code == BusyPTP)
            throw std::runtime_error("BUSY");
        if (code == AFError)
            throw std::runtime_error("AF_FAILED");
        if (code == 0xc1 || code == 0x80)
            throw std::runtime_error("DISCONNECTED");
        if (code == 0x8d06 || code == 0x8d07 || code == 0x8d08)
            throw std::runtime_error("CARD");
        if (code == 0x8d0e || code == 0x8d0d)
            throw std::runtime_error("PHOTO_MODE");
        char message[32];
        std::snprintf(message, sizeof message, "SDK_ERROR_%08X", static_cast<unsigned>(code));
        throw std::runtime_error(message);
    }
    Word get(Word id) {
        Word result{};
        check(retry([&]{ return sdk.read(camera, id, 0, sizeof result, &result); }));
        return result;
    }
    Word put(Word id, Word value) { return retry([&]{ return sdk.write(camera, id, 0, sizeof value, &value); }); }
    // Handler SDK hanya menyimpan referensi. Unduh setelah EdsGetEvent selesai.
    static Word WINAPI objectEvent(Word event, Handle object, void *ctx) noexcept {
        auto &self = *static_cast<Eos *>(ctx);
        if (!object)
            return 0;
        if (event == Transfer) {
            if (!self.pending) {
                self.pending = object;
                return 0;
            }
            // RAW + JPEG dapat dikirim pada putaran event yang sama.
            if (!self.secondary) {
                self.secondary = object;
                return 0;
            }
            self.sdk.cancel(object);
            self.duplicate = true;
        }
        self.sdk.release(object);
        return 0;
    }
    Handle secondary = nullptr;
    static Word WINAPI stateEvent(Word event, Word, void *ctx) noexcept {
        auto &self = *static_cast<Eos *>(ctx);
        if (event == Shutdown)
            self.connected = false;
        if (event == CaptureError)
            self.failed = true;
        if (event == SleepSoon)
            self.extend = true;
        return 0;
    }
    Bytes copy(Handle stream, Size limit) {
        Size n = 0;
        void *ptr = nullptr;
        check(sdk.length(stream, &n));
        check(sdk.pointer(stream, &ptr));
        require(ptr && n && n <= limit, "INVALID_JPEG");
        auto p = static_cast<const std::uint8_t *>(ptr);
        return Bytes(p, p + n);
    }

  public:
    std::string probe() override {
        sdk.load();
        check(sdk.initialize());
        initialized = true;
        Ref list{sdk};
        check(sdk.list(&list.value));
        Word count = 0;
        check(sdk.count(list.value, &count));
        require(count == 1, count ? "MULTIPLE" : "NO_DEVICE");
        check(sdk.child(list.value, 0, &camera));
        canon::Device device{};
        check(sdk.device(camera, &device));
        return std::string(device.model, strnlen_s(device.model, sizeof device.model));
    }
    void connect() override {
        check(retry([&]{ return sdk.open(camera); }));
        opened = true;
        check(sdk.onObject(camera, Objects, objectEvent, this));
        check(sdk.onState(camera, States, stateEvent, this));
        originalSave = get(SaveTo);
        originalMode = get(Mode);
        originalOutput = get(Output);
        Word level = 0;
        if (!sdk.read(camera, Battery, 0, sizeof level, &level) && level <= 100)
            battery = static_cast<int>(level);
        configured = true;
        if (originalSave != Host)
            check(put(SaveTo, Host));
        check(retry([&]{return sdk.capacity(camera, {0x7fffffff, 4096, 1});}));
        Choices choices{};
        Word current{};
        if (!sdk.read(camera, Iso, 0, sizeof current, &current) &&
            !sdk.describe(camera, Iso, &choices) && choices.count > 0 && choices.count <= 128) {
            savedIso = iso = static_cast<int>(current);
            for (int i=0;i<choices.count;++i)
                if (choices.values[i] >= 0) isoChoices.push_back(choices.values[i]);
        }
    }
    void start() override {
        live = true;
        if (originalMode != 1)
            check(put(Mode, 1));
        check(put(Output, originalOutput | PC));
    }
    void stop() override {
        if (live && connected) {
            put(Output, originalOutput);
            if (originalMode != 1)
                put(Mode, originalMode);
        }
        live = false;
    }
    Bytes frame() override {
        Ref stream{sdk}, view{sdk};
        check(sdk.memory(0, &stream.value));
        check(sdk.evf(stream.value, &view.value));
        auto code = sdk.preview(camera, view.value);
        if (code == NotReady || code == Busy || code == BusyPTP)
            return {};
        check(code);
        return copy(stream.value, MaxFrame);
    }
    void focus() override {
        auto on = sdk.command(camera, EvfAf, 1);
        if (!on) {
            for (int i=0;i<10 && connected; ++i) {
                Sleep(40);
                auto event = sdk.events();
                if (event) { on = event; break; }
            }
        }
        auto off = sdk.command(camera, EvfAf, 0);
        check(on);
        check(off);
    }
    void setIso(int value) override {
        require(std::find(isoChoices.begin(), isoChoices.end(), value) != isoChoices.end(), "UNSUPPORTED");
        check(put(Iso, value));
        iso = static_cast<int>(get(Iso));
    }
    void press(bool af) override {
        raw = false;
        auto code = sdk.command(camera, Shutter, af ? Full : ManualFull);
        auto off = sdk.command(camera, Shutter, HalfOff);
        check(code);
        check(off);
    }
    Bytes poll(bool armed) override {
        check(retry([&]{ return sdk.events(); }));
        require(connected, "DISCONNECTED");
        require(!failed, "CAPTURE_FAILED");
        require(!duplicate, "STALE_SESSION");
        if (extend) {
            extend = false;
            check(sdk.command(camera, Extend, 0));
        }
        Bytes result;
        while (pending) {
            Ref item{sdk, pending};
            pending = secondary;
            secondary = nullptr;
            Item meta{};
            auto rc = sdk.info(item.value, &meta);
            if (rc || !armed || meta.folder || !meta.length || meta.length > MaxPhoto) {
                sdk.cancel(item.value);
                check(rc);
                throw std::runtime_error(armed ? "INVALID_JPEG" : "STALE_SESSION");
            }
            auto ext =
                std::filesystem::path(std::string(meta.name, strnlen_s(meta.name, sizeof meta.name)))
                    .extension()
                    .string();
            if (_stricmp(ext.c_str(), ".jpg") && _stricmp(ext.c_str(), ".jpeg")) {
                sdk.cancel(item.value);
                raw = true;
                continue;
            }
            if (!result.empty()) {
                sdk.cancel(item.value);
                throw std::runtime_error("STALE_SESSION");
            }
            Ref stream{sdk};
            rc = sdk.memory(meta.length, &stream.value);
            if (!rc)
                rc = sdk.download(item.value, meta.length, stream.value);
            if (rc) {
                sdk.cancel(item.value);
                check(rc);
            }
            rc = sdk.complete(item.value);
            if (rc) { sdk.cancel(item.value); check(rc); }
            result = copy(stream.value, MaxPhoto);
            require(result.size() == meta.length && jpeg(result), "INVALID_JPEG");
        }
        return result;
    }
    ~Eos() override {
        if (opened) {
            sdk.onObject(camera, Objects, nullptr, nullptr);
            sdk.onState(camera, States, nullptr, nullptr);
            for (auto h : {pending, secondary})
                if (h) {
                    sdk.cancel(h);
                    sdk.release(h);
                }
            stop();
            if (connected && savedIso >= 0 && iso != savedIso)
                put(Iso, static_cast<Word>(savedIso));
            if (connected && configured && originalSave != Host)
                put(SaveTo, originalSave);
            sdk.close(camera);
        }
        if (camera)
            sdk.release(camera);
        if (initialized)
            sdk.terminate();
    }
};
} // namespace
std::unique_ptr<tj::Device> makeSdk() { return std::make_unique<Eos>(); }
} // namespace tj
