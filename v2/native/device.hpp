#pragma once
#include <algorithm>
#include <chrono>
#include <cstdint>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

namespace tj {
using Bytes = std::vector<std::uint8_t>;
using Clock = std::chrono::steady_clock;
using namespace std::chrono_literals;
constexpr size_t MaxPhoto = 64'000'000, MaxFrame = 2'500'000;
inline void require(bool ok, const char *why) {
    if (!ok)
        throw std::runtime_error(why);
}
inline bool jpeg(const Bytes &b) { return b.size() > 4 && b[0] == 255 && b[1] == 216 && b[2] == 255; }
struct Device {
    virtual ~Device() = default;
    virtual std::string probe() = 0;
    virtual void connect() = 0;
    virtual void start() = 0;
    virtual void stop() = 0;
    virtual void press(bool autofocus) = 0;
    virtual Bytes frame() = 0;
    // Kosong berarti belum ada transfer. Jangan pernah memakai frame EVF untuk hasil foto.
    virtual Bytes poll(bool armed) = 0;
    virtual void focus() { throw std::runtime_error("UNSUPPORTED"); }
    virtual void setIso(int) { throw std::runtime_error("UNSUPPORTED"); }
    std::vector<int> isoChoices;
    int iso = -1;
    int battery = -1;
    bool raw = false;
};
std::unique_ptr<Device> makeUsb();
std::unique_ptr<Device> makeSdk();
} // namespace tj
