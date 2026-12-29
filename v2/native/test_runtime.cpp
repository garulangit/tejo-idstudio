// Hanya untuk uji proses Windows. Tidak dikirim dalam ZIP aplikasi.
#include "canon_api.hpp"
#include <cstring>
#include <fstream>
#include <iterator>
#include <vector>

using namespace canon;
namespace {
std::vector<char> preview, photo;
std::vector<char> *stream = nullptr;
int identity = 0;
Word sensitivity = 72, target = 1, mode = 0, output = 1;
bool opened = false, ready = false, pressed = false, transfer = false, complete = false, closed = false;
ObjectHandler handler = nullptr;
void *owner = nullptr;
bool load(const char *name, std::vector<char> &data) {
    std::ifstream in(name, std::ios::binary);
    data.assign(std::istreambuf_iterator<char>(in), std::istreambuf_iterator<char>());
    return !data.empty();
}
Word *property(Word key) {
    switch (key) {
    case Iso:
        return &sensitivity;
    case SaveTo:
        return &target;
    case Mode:
        return &mode;
    case Output:
        return &output;
    default:
        return nullptr;
    }
}
} // namespace
#define EXPORT extern "C" __declspec(dllexport) Word WINAPI
EXPORT EdsInitializeSDK() { return load("preview.jpg", preview) && load("photo.jpg", photo) ? 0 : 1; }
EXPORT EdsTerminateSDK() {
    if (closed && !opened && !handler && target == 1 && mode == 0 && output == 1 && sensitivity == 72 && complete)
        std::ofstream("restored.txt") << "OK";
    return 0;
}
EXPORT EdsGetEvent() {
    if (transfer && handler) {
        transfer = false;
        return handler(0x208, &identity, owner);
    }
    return 0;
}
EXPORT EdsRelease(Handle) { return 0; }
EXPORT EdsGetCameraList(Handle *list) {
    *list = &identity;
    return 0;
}
EXPORT EdsGetChildCount(Handle, Word *count) {
    *count = 1;
    return 0;
}
EXPORT EdsGetChildAtIndex(Handle, int index, Handle *item) {
    *item = &identity;
    return index != 0;
}
EXPORT EdsGetDeviceInfo(Handle, Device *info) {
    strcpy_s(info->model, "Canon EOS R50");
    return 0;
}
EXPORT EdsOpenSession(Handle) {
    static int attempts = 0;
    if (attempts++ == 0) return Busy;
    opened = true;
    return 0;
}
EXPORT EdsCloseSession(Handle) {
    closed = opened;
    opened = false;
    return 0;
}
EXPORT EdsSetObjectEventHandler(Handle, Word event, ObjectHandler cb, void *ctx) {
    handler = cb;
    owner = ctx;
    return event != 0x200;
}
EXPORT EdsSetCameraStateEventHandler(Handle, Word event, StateHandler, void *) { return event != 0x300; }
EXPORT EdsGetPropertyDesc(Handle, Word key, Choices *out) {
    if(key != Iso) return 1;
    *out = {2, 2, 3, {0, 72, 80}};
    return 0;
}
EXPORT EdsGetPropertyData(Handle, Word key, int, Word n, void *dst) {
    if (!opened || n != 4 || (key != Battery && !property(key)))
        return 1;
    *static_cast<Word *>(dst) = key == Battery ? 85 : *property(key);
    return 0;
}
EXPORT EdsSetPropertyData(Handle, Word key, int, Word n, const void *src) {
    if (!opened || n != 4 || !property(key))
        return 1;
    *property(key) = *static_cast<const Word *>(src);
    return 0;
}
EXPORT EdsSetCapacity(Handle, Capacity cap) {
    ready = target == 2 && cap.clusters > 0 && cap.sectorSize == 4096 && cap.reset == 1;
    return !ready;
}
EXPORT EdsSendCommand(Handle, Word op, int value) {
    if (op == 0x102 && ready && (value == 0 || value == 1)) return 0;
    if (!ready || op != 4 || !handler)
        return 1;
    if (value == 3 || value == 0x10003) {
        pressed = true;
        complete = false;
        return 0;
    }
    if (value != 0 || !pressed)
        return 1;
    pressed = false;
    transfer = true;
    return 0;
}
EXPORT EdsGetDirectoryItemInfo(Handle, Item *info) {
    strcpy_s(info->name, "IMG.JPG");
    info->length = photo.size();
    return 0;
}
EXPORT EdsCreateMemoryStream(Size, Handle *h) {
    *h = &identity;
    return 0;
}
EXPORT EdsCreateEvfImageRef(Handle, Handle *h) {
    *h = &identity;
    return 0;
}
EXPORT EdsDownloadEvfImage(Handle, Handle) {
    if (!ready || mode != 1 || !(output & 2))
        return 1;
    stream = &preview;
    return 0;
}
EXPORT EdsDownload(Handle, Size length, Handle) {
    stream = &photo;
    return length != photo.size();
}
EXPORT EdsDownloadComplete(Handle) {
    complete = stream == &photo;
    return !complete;
}
EXPORT EdsDownloadCancel(Handle) {
    complete = false;
    return 0;
}
EXPORT EdsGetLength(Handle, Size *length) {
    *length = stream->size();
    return 0;
}
EXPORT EdsGetPointer(Handle, void **data) {
    *data = stream->data();
    return 0;
}
