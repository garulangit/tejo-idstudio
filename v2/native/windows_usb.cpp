#include "ptp.hpp"
#include <windows.h>
#include <PortableDeviceApi.h>
#include <PortableDevice.h>
#include <wrl/client.h>
#include <initguid.h>
#include <WpdMtpExtensions.h>
#include <cwctype>

namespace tj::ptp {
using Microsoft::WRL::ComPtr;
using Bag = ComPtr<IPortableDeviceValues>;
static void check(HRESULT hr) {
    if (SUCCEEDED(hr))
        return;
    if (hr == E_ACCESSDENIED || hr == HRESULT_FROM_WIN32(ERROR_SHARING_VIOLATION))
        throw std::runtime_error("BUSY");
    if (hr == E_NOTIMPL || hr == E_NOINTERFACE || hr == HRESULT_FROM_WIN32(ERROR_NOT_SUPPORTED))
        throw std::runtime_error("UNSUPPORTED");
    if (hr == HRESULT_FROM_WIN32(ERROR_DEVICE_NOT_CONNECTED))
        throw std::runtime_error("DISCONNECTED");
    throw std::runtime_error("WPD");
}
template <class T> ComPtr<T> instance(REFCLSID cls) {
    ComPtr<T> value;
    check(CoCreateInstance(cls, nullptr, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(value.GetAddressOf())));
    return value;
}
static Bag values() { return instance<IPortableDeviceValues>(CLSID_PortableDeviceValues); }
static Bag command(const PROPERTYKEY &key) {
    auto q = values();
    check(q->SetGuidValue(WPD_PROPERTY_COMMON_COMMAND_CATEGORY, key.fmtid));
    check(q->SetUnsignedIntegerValue(WPD_PROPERTY_COMMON_COMMAND_ID, key.pid));
    return q;
}
static U number(const Bag &out, const PROPERTYKEY &key) {
    DWORD n = 0;
    check(out->GetUnsignedIntegerValue(key, &n));
    return n;
}
struct DeviceList {
    std::vector<LPWSTR> ids;
    ~DeviceList() {
        for (auto id : ids)
            CoTaskMemFree(id);
    }
};
struct Memory {
    BYTE *data = nullptr;
    ~Memory() { CoTaskMemFree(data); }
};
class WindowsUsb final : public Transport {
    ComPtr<IPortableDevice> camera;
    Bag run(const Bag &input, bool response = false) {
        Bag result;
        check(camera->SendCommand(0, input.Get(), result.GetAddressOf()));
        require(result.Get() != nullptr, "WPD");
        HRESULT status = E_FAIL;
        check(result->GetErrorValue(WPD_PROPERTY_COMMON_HRESULT, &status));
        // A failed MTP operation can carry a more specific camera response.
        // Preserve it so BUSY/NOT_READY (during EVF startup) are retryable.
        DWORD code = 0;
        if (response && FAILED(status) &&
            SUCCEEDED(result->GetUnsignedIntegerValue(WPD_PROPERTY_MTP_EXT_RESPONSE_CODE, &code)) &&
            code && code != Ok)
            return result;
        check(status);
        return result;
    }
    Bag phase(const PROPERTYKEY &op, const std::wstring &context) {
        auto req = command(op);
        check(req->SetStringValue(WPD_PROPERTY_MTP_EXT_TRANSFER_CONTEXT, context.c_str()));
        return req;
    }
    Bytes read(const Bag &reply, const std::wstring &context, size_t limit) {
        ULONGLONG size = 0;
        check(reply->GetUnsignedLargeIntegerValue(WPD_PROPERTY_MTP_EXT_TRANSFER_TOTAL_DATA_SIZE, &size));
        bool unbounded = size == 0xffffffffUL || size == ~0ULL;
        require(unbounded || size <= limit, "PTP_DATA");
        DWORD optimal = 0;
        reply->GetUnsignedIntegerValue(WPD_PROPERTY_MTP_EXT_OPTIMAL_TRANSFER_BUFFER_SIZE, &optimal);
        auto step = std::clamp<DWORD>(optimal ? optimal : 65536, 4096, 1048576);
        Bytes result;
        while (unbounded || result.size() < size) {
            DWORD requested =
                unbounded ? step : static_cast<DWORD>(std::min<ULONGLONG>(step, size - result.size()));
            auto req = phase(WPD_COMMAND_MTP_EXT_READ_DATA, context);
            check(req->SetUnsignedIntegerValue(WPD_PROPERTY_MTP_EXT_TRANSFER_NUM_BYTES_TO_READ,
                                               requested));
            Bytes buffer(requested);
            check(req->SetBufferValue(WPD_PROPERTY_MTP_EXT_TRANSFER_DATA, buffer.data(), requested));
            auto part = run(req);
            auto count = number(part, WPD_PROPERTY_MTP_EXT_TRANSFER_NUM_BYTES_READ);
            if (!count)
                break;
            Memory mem;
            DWORD bytes = 0;
            check(part->GetBufferValue(WPD_PROPERTY_MTP_EXT_TRANSFER_DATA, &mem.data, &bytes));
            require(mem.data && count <= bytes && count <= requested && result.size() + count <= limit,
                    "PTP_DATA");
            result.insert(result.end(), mem.data, mem.data + count);
            if (unbounded && count < requested)
                break;
        }
        return result;
    }

  public:
    std::string open() override {
        auto mgr = instance<IPortableDeviceManager>(CLSID_PortableDeviceManager);
        DWORD count = 0;
        check(mgr->GetDevices(nullptr, &count));
        require(count, "NO_DEVICE");
        DeviceList devices;
        devices.ids.resize(count);
        check(mgr->GetDevices(devices.ids.data(), &count));
        LPWSTR target = nullptr;
        for (auto id : devices.ids) {
            if (!id)
                continue;
            std::wstring key(id);
            for (auto &ch : key)
                ch = static_cast<wchar_t>(std::towlower(ch));
            if (key.find(L"vid_04a9&pid_330d") == std::wstring::npos)
                continue;
            require(!target, "MULTIPLE");
            target = id;
        }
        require(target, "NO_DEVICE");
        auto options = values();
        check(options->SetStringValue(WPD_CLIENT_NAME, L"TJ ID Studio"));
        check(options->SetUnsignedIntegerValue(WPD_CLIENT_MAJOR_VERSION, 2));
        check(options->SetUnsignedIntegerValue(WPD_CLIENT_MINOR_VERSION, 0));
        check(options->SetUnsignedIntegerValue(WPD_CLIENT_REVISION, 0));
        check(options->SetUnsignedIntegerValue(WPD_CLIENT_SECURITY_QUALITY_OF_SERVICE,
                                               SECURITY_IMPERSONATION));
        check(options->SetUnsignedIntegerValue(WPD_CLIENT_DESIRED_ACCESS, GENERIC_READ | GENERIC_WRITE));
        camera = instance<IPortableDevice>(CLSID_PortableDeviceFTM);
        check(camera->Open(target, options.Get()));
        return "Canon EOS R50";
    }
    Reply call(U op, Args args, bool reading, const Bytes &data) override {
        auto q = command(reading        ? WPD_COMMAND_MTP_EXT_EXECUTE_COMMAND_WITH_DATA_TO_READ
                         : data.empty() ? WPD_COMMAND_MTP_EXT_EXECUTE_COMMAND_WITHOUT_DATA_PHASE
                                        : WPD_COMMAND_MTP_EXT_EXECUTE_COMMAND_WITH_DATA_TO_WRITE);
        check(q->SetUnsignedIntegerValue(WPD_PROPERTY_MTP_EXT_OPERATION_CODE, op));
        auto parameters =
            instance<IPortableDevicePropVariantCollection>(CLSID_PortableDevicePropVariantCollection);
        for (auto arg : args) {
            PROPVARIANT v{};
            v.vt = VT_UI4;
            v.ulVal = arg;
            check(parameters->Add(&v));
        }
        check(q->SetIPortableDevicePropVariantCollectionValue(WPD_PROPERTY_MTP_EXT_OPERATION_PARAMS,
                                                              parameters.Get()));
        if (!data.empty())
            check(q->SetUnsignedLargeIntegerValue(WPD_PROPERTY_MTP_EXT_TRANSFER_TOTAL_DATA_SIZE,
                                                  data.size()));
        auto out = run(q, true);
        if (!reading && data.empty())
            return {number(out, WPD_PROPERTY_MTP_EXT_RESPONSE_CODE), {}};
        LPWSTR c = nullptr;
        auto status = out->GetStringValue(WPD_PROPERTY_MTP_EXT_TRANSFER_CONTEXT, &c);
        if (FAILED(status) || !c)
            return {number(out, WPD_PROPERTY_MTP_EXT_RESPONSE_CODE), {}};
        std::wstring context(c);
        CoTaskMemFree(c);
        auto end = phase(WPD_COMMAND_MTP_EXT_END_DATA_TRANSFER, context);
        Bytes result;
        try {
            if (reading)
                result = read(out, context, op == 0x9104 ? MaxPhoto : 8'388'608);
            else {
                auto write = phase(WPD_COMMAND_MTP_EXT_WRITE_DATA, context);
                auto n = static_cast<DWORD>(data.size());
                check(
                    write->SetUnsignedIntegerValue(WPD_PROPERTY_MTP_EXT_TRANSFER_NUM_BYTES_TO_WRITE, n));
                check(write->SetBufferValue(WPD_PROPERTY_MTP_EXT_TRANSFER_DATA,
                                            const_cast<BYTE *>(data.data()), n));
                require(number(run(write), WPD_PROPERTY_MTP_EXT_TRANSFER_NUM_BYTES_WRITTEN) == n,
                        "PTP_DATA");
            }
        } catch (...) {
            try {
                run(end);
            } catch (...) {
            }
            throw;
        }
        return {number(run(end, true), WPD_PROPERTY_MTP_EXT_RESPONSE_CODE), std::move(result)};
    }
    ~WindowsUsb() override {
        if (camera)
            camera->Close();
    }
};
} // namespace tj::ptp
namespace tj {
std::unique_ptr<Device> makeUsb() {
    return std::make_unique<ptp::R50>(std::make_unique<ptp::WindowsUsb>());
}
} // namespace tj
