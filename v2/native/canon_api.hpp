#pragma once
// Antarmuka biner minimum untuk EDSDK Windows 13.x x64.
// Tidak ada SDK, import library atau implementasi Canon dalam build publik.
#include <windows.h>
#include <cstdint>
#include <cstddef>
#include <filesystem>
#include <stdexcept>

namespace canon {
using Word = std::uint32_t;
using Size = std::uint64_t;
using Handle = void *;
using ObjectHandler = Word(WINAPI *)(Word, Handle, void *);
using StateHandler = Word(WINAPI *)(Word, Word, void *);
struct Capacity {
    int clusters, sectorSize, reset;
};
struct Device {
    char port[256], model[256];
    Word type, reserved;
};
struct Item {
    Size length;
    Word folder, group, options;
    char name[256];
    Word format, timestamp;
};
static_assert(sizeof(Handle) == 8 && sizeof(Capacity) == 12 && sizeof(Device) == 520);
static_assert(offsetof(Item, name) == 20 && offsetof(Item, timestamp) == 280);

constexpr Word Battery = 8, SaveTo = 11, Output = 0x500, Mode = 0x501;
constexpr Word Host = 2, PC = 2, Extend = 1, Shutter = 4, HalfOff = 0, Full = 3, ManualFull = 0x10003;
constexpr Word Objects = 0x200, Transfer = 0x208, States = 0x300, Shutdown = 0x301, SleepSoon = 0x303,
               CaptureError = 0x305;
constexpr Word Busy = 0x81, BusyPTP = 0x2019, NotReady = 0xa102, AFError = 0x8d01;

// Resolusi simbol dilakukan sebelum sesi dibuka. Semua fungsi memakai ABI x64.
class Api {
    HMODULE module = nullptr;
    template <class Fn> void bind(Fn &fn, const char *name) {
        fn = reinterpret_cast<Fn>(GetProcAddress(module, name));
        if (!fn)
            throw std::runtime_error("SDK_INCOMPATIBLE");
    }

  public:
    Api() = default;
    Api(const Api &) = delete;
    ~Api() {
        if (module)
            FreeLibrary(module);
    }
    Word(WINAPI *initialize)(), (WINAPI * terminate)(), (WINAPI * events)();
    Word(WINAPI *release)(Handle), (WINAPI * list)(Handle *);
    Word(WINAPI *count)(Handle, Word *), (WINAPI * child)(Handle, int, Handle *);
    Word(WINAPI *device)(Handle, Device *);
    Word(WINAPI *open)(Handle), (WINAPI * close)(Handle);
    Word(WINAPI *onObject)(Handle, Word, ObjectHandler, void *);
    Word(WINAPI *onState)(Handle, Word, StateHandler, void *);
    Word(WINAPI *read)(Handle, Word, int, Word, void *);
    Word(WINAPI *write)(Handle, Word, int, Word, const void *);
    Word(WINAPI *capacity)(Handle, Capacity);
    Word(WINAPI *command)(Handle, Word, int);
    Word(WINAPI *info)(Handle, Item *);
    Word(WINAPI *memory)(Size, Handle *);
    Word(WINAPI *evf)(Handle, Handle *);
    Word(WINAPI *preview)(Handle, Handle);
    Word(WINAPI *download)(Handle, Size, Handle);
    Word(WINAPI *complete)(Handle), (WINAPI * cancel)(Handle);
    Word(WINAPI *length)(Handle, Size *), (WINAPI * pointer)(Handle, void **);

    void load() {
        wchar_t exe[32768]{};
        auto n = GetModuleFileNameW(nullptr, exe, 32768);
        if (!n || n >= 32768)
            throw std::runtime_error("INTERNAL");
        auto dir = std::filesystem::path(exe).parent_path() / L"runtime";
        auto file = dir / L"EDSDK.dll";
        if (!std::filesystem::is_regular_file(file))
            throw std::runtime_error("SDK_MISSING");
        // Hanya runtime di bawah direktori program dan DLL sistem Windows.
        if (!SetDefaultDllDirectories(LOAD_LIBRARY_SEARCH_SYSTEM32 | LOAD_LIBRARY_SEARCH_USER_DIRS) ||
            !AddDllDirectory(dir.c_str()))
            throw std::runtime_error("SDK_INCOMPATIBLE");
        module = LoadLibraryExW(file.c_str(), nullptr,
                                LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR | LOAD_LIBRARY_SEARCH_SYSTEM32);
        if (!module)
            throw std::runtime_error(GetLastError() == ERROR_BAD_EXE_FORMAT ? "SDK_ARCH"
                                                                            : "SDK_DEPENDENCY");
        bind(initialize, "EdsInitializeSDK");
        bind(terminate, "EdsTerminateSDK");
        bind(events, "EdsGetEvent");
        bind(release, "EdsRelease");
        bind(list, "EdsGetCameraList");
        bind(count, "EdsGetChildCount");
        bind(child, "EdsGetChildAtIndex");
        bind(device, "EdsGetDeviceInfo");
        bind(open, "EdsOpenSession");
        bind(close, "EdsCloseSession");
        bind(onObject, "EdsSetObjectEventHandler");
        bind(onState, "EdsSetCameraStateEventHandler");
        bind(read, "EdsGetPropertyData");
        bind(write, "EdsSetPropertyData");
        bind(capacity, "EdsSetCapacity");
        bind(command, "EdsSendCommand");
        bind(info, "EdsGetDirectoryItemInfo");
        bind(memory, "EdsCreateMemoryStream");
        bind(evf, "EdsCreateEvfImageRef");
        bind(preview, "EdsDownloadEvfImage");
        bind(download, "EdsDownload");
        bind(complete, "EdsDownloadComplete");
        bind(cancel, "EdsDownloadCancel");
        bind(length, "EdsGetLength");
        bind(pointer, "EdsGetPointer");
    }
};
} // namespace canon
