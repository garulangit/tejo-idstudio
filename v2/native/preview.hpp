#pragma once
#include "device.hpp"
#include <windows.h>
#include <objbase.h>
#include <ocidl.h>
#include <wincodec.h>
#include <winrt/base.h>

namespace tj {
// WIC bawaan Windows. Hanya untuk frame EVF pada thread STA milik bridge.
class Preview {
    winrt::com_ptr<IWICImagingFactory> factory;

    static void check(HRESULT result) { require(SUCCEEDED(result), "INVALID_JPEG"); }

public:
    Bytes fit(Bytes bytes) {
        constexpr UINT width = 960;
        if (!factory)
            check(CoCreateInstance(CLSID_WICImagingFactory, nullptr, CLSCTX_INPROC_SERVER,
                                   IID_IWICImagingFactory, factory.put_void()));

        winrt::com_ptr<IWICStream> input;
        check(factory->CreateStream(input.put()));
        check(input->InitializeFromMemory(bytes.data(), static_cast<DWORD>(bytes.size())));
        winrt::com_ptr<IWICBitmapDecoder> decoder;
        check(factory->CreateDecoder(GUID_ContainerFormatJpeg, nullptr, decoder.put()));
        check(decoder->Initialize(input.get(), WICDecodeMetadataCacheOnDemand));
        winrt::com_ptr<IWICBitmapFrameDecode> frame;
        check(decoder->GetFrame(0, frame.put()));
        UINT w = 0, h = 0;
        check(frame->GetSize(&w, &h));
        require(w && h && uint64_t(w) * h <= 16'000'000, "INVALID_JPEG");
        if (w <= width)
            return bytes; // Tidak perbesar atau kompres ulang EVF kecil.

        const UINT height = std::max(1u, (h * width + w / 2) / w);
        winrt::com_ptr<IWICBitmapScaler> scaler;
        check(factory->CreateBitmapScaler(scaler.put()));
        check(scaler->Initialize(frame.get(), width, height, WICBitmapInterpolationModeLinear));
        winrt::com_ptr<IWICBitmapSource> rgb;
        check(WICConvertBitmapSource(GUID_WICPixelFormat24bppBGR, scaler.get(), rgb.put()));

        winrt::com_ptr<IStream> output;
        check(CreateStreamOnHGlobal(nullptr, TRUE, output.put()));
        winrt::com_ptr<IWICBitmapEncoder> encoder;
        check(factory->CreateEncoder(GUID_ContainerFormatJpeg, nullptr, encoder.put()));
        check(encoder->Initialize(output.get(), WICBitmapEncoderNoCache));
        winrt::com_ptr<IWICBitmapFrameEncode> target;
        winrt::com_ptr<IPropertyBag2> options;
        check(encoder->CreateNewFrame(target.put(), options.put()));
        wchar_t key[] = L"ImageQuality";
        PROPBAG2 setting{};
        setting.pstrName = key;
        VARIANT quality{};
        quality.vt = VT_R4;
        quality.fltVal = 0.70f;
        check(options->Write(1, &setting, &quality));
        check(target->Initialize(options.get()));
        check(target->SetSize(width, height));
        WICPixelFormatGUID format = GUID_WICPixelFormat24bppBGR;
        check(target->SetPixelFormat(&format));
        check(target->WriteSource(rgb.get(), nullptr));
        check(target->Commit());
        check(encoder->Commit());

        STATSTG info{};
        check(output->Stat(&info, STATFLAG_NONAME));
        require(info.cbSize.QuadPart <= MaxFrame, "INVALID_JPEG");
        Bytes result(static_cast<size_t>(info.cbSize.QuadPart));
        check(output->Seek({}, STREAM_SEEK_SET, nullptr));
        ULONG copied = 0;
        check(output->Read(result.data(), static_cast<ULONG>(result.size()), &copied));
        require(copied == result.size() && jpeg(result), "INVALID_JPEG");
        return result;
    }
};
} // namespace tj
