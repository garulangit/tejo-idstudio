#pragma once
#include <windows.h>
#include <wincrypt.h>
#include <array>
#include <filesystem>
#include <stdexcept>

namespace canon {
// Pegang handle tanpa izin menulis/mengganti selama DLL digunakan.
class Pinned {
    HANDLE file = INVALID_HANDLE_VALUE;
  public:
    Pinned() = default;
    Pinned(const Pinned &) = delete;
    ~Pinned() { if (file != INVALID_HANDLE_VALUE) CloseHandle(file); }
    void verify(const std::filesystem::path &path, const std::string &digest) {
        file = CreateFileW(path.c_str(), GENERIC_READ, FILE_SHARE_READ, nullptr, OPEN_EXISTING,
                           FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
        if (file == INVALID_HANDLE_VALUE) throw std::runtime_error("SDK_MISSING");
        BY_HANDLE_FILE_INFORMATION info{};
        if (!GetFileInformationByHandle(file, &info) || (info.dwFileAttributes & FILE_ATTRIBUTE_REPARSE_POINT) ||
            info.nFileSizeHigh || info.nFileSizeLow > 16 * 1024 * 1024)
            throw std::runtime_error("SDK_HASH");
        HCRYPTPROV provider = 0;
        HCRYPTHASH hash = 0;
        std::array<BYTE, 32768> buf;
        DWORD n = 0, len = 32;
        bool ok = CryptAcquireContextW(&provider, nullptr, nullptr, PROV_RSA_AES, CRYPT_VERIFYCONTEXT)
            && CryptCreateHash(provider, CALG_SHA_256, 0, 0, &hash);
        while (ok) {
            ok = ReadFile(file, buf.data(), static_cast<DWORD>(buf.size()), &n, nullptr) != 0;
            if (!ok || !n) break;
            ok = CryptHashData(hash, buf.data(), n, 0) != 0;
        }
        ok = ok && CryptGetHashParam(hash, HP_HASHVAL, buf.data(), &len, 0) && len == 32;
        if (hash) CryptDestroyHash(hash);
        if (provider) CryptReleaseContext(provider, 0);
        if (!ok) throw std::runtime_error("SDK_HASH");
        const char *digits = "0123456789abcdef";
        std::string actual;
        for (DWORD i=0; i<len; ++i) {
            actual += digits[buf[i] >> 4];
            actual += digits[buf[i] & 15];
        }
        if (actual != digest) throw std::runtime_error("SDK_HASH");
    }
};
} // namespace canon
