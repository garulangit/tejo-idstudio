// Perangkat uji in-memory untuk memeriksa urutan perintah dan format paket.
#include "ptp.hpp"
#include <iostream>
#include <utility>
using namespace tj::ptp;
using tj::Bytes;
static void verify(bool condition) {
    if (!condition)
        throw std::logic_error("kontrak USB");
}
static void record(Bytes &data, U type, U key, U value) {
    for (U v : {16u, type, key, value})
        append(data, v);
}
static Bytes transfer(U size, U format = 0x3801) {
    Bytes data;
    for (U word : {32u, 0xc1a9u, 42u, format, 0u, size, 0u, 0u})
        append(data, word);
    return data;
}
struct Bus final : Transport {
    Bytes inbox, image{255, 216, 255, 1, 2, 255, 217};
    std::vector<U> log;
    int presses = 0, complete = 0, cancelled = 0;
    bool busy = false;
    U method = 0x9107;
    std::string open() override { return "UJI"; }
    Reply call(U op, Args args, bool read, const Bytes &body) override {
        std::vector<U> a(args);
        log.push_back(op);
        if (op == 0x9116)
            return {Ok, std::exchange(inbox, Bytes{})};
        if (op == 0x9110)
            verify(body.size() == 12 && !read && le(body, 0) == 12);
        if (op == 0x9153) {
            if (busy)
                return {NotReady, {}};
            Bytes b;
            record(b, 17, 0, 0);
            append(b, 15);
            append(b, 11);
            b.insert(b.end(), image.begin(), image.begin() + 7);
            return {Ok, b};
        }
        if (op == 0x9128 && a[0] == 2) {
            presses++;
            if (busy)
                return {Busy, {}};
            inbox = transfer(static_cast<U>(image.size()));
        }
        if (op == 0x9107 || op == 0x9172 || op == 0x912c || op == 0x9104 || op == 0x101b) {
            if (method != op)
                return {Unsupported, {}};
            if (op == 0x9104) {
                verify(a.size() == 1);
                return {Ok, image};
            }
            if (op == 0x912c) {
                verify(a.size() == 4 && a.back() == 0);
                a.pop_back();
            }
            verify(read && a.size() == 3 && a[0] == 42 && a[2] <= 1048576 &&
                   a[1] + a[2] <= image.size());
            return {Ok, Bytes(image.begin() + a[1], image.begin() + a[1] + a[2])};
        }
        if (op == 0x9117)
            complete++;
        if (op == 0x9118)
            cancelled++;
        return {Ok, {}};
    }
};
template <class F> void fails(F action, const char *why) {
    try {
        action();
    } catch (const std::runtime_error &e) {
        verify(std::string(e.what()) == why);
        return;
    }
    throw std::logic_error("seharusnya gagal");
}
int main() {
    for (auto bad : {Bytes{0}, Bytes{4, 0, 0, 0}, Bytes{80, 0, 0, 0, 1, 0, 0, 0}})
        fails([&] { preview(bad); }, "PTP_DATA");
    auto t = std::make_unique<Bus>();
    auto &bus = *t;
    record(bus.inbox, 0xc189, 0xd11c, 1);
    record(bus.inbox, 0xc189, 0xd1b0, 1);
    record(bus.inbox, 0xc189, 0xd1b1, 0);
    R50 camera(std::move(t));
    verify(camera.probe() == "UJI");
    camera.connect();
    camera.start();
    verify(camera.frame() == bus.image);
    bus.image.resize(2000000, 255);
    camera.press(false);
    verify(camera.poll(true) == bus.image && bus.complete == 1 && bus.presses == 1);
    bus.inbox = transfer(90, 0xb108);
    verify(camera.poll(true).empty() && camera.raw);
    bus.inbox = transfer(1024);
    fails([&] { camera.poll(false); }, "STALE_SESSION");
    verify(bus.cancelled == 2);
    bus.busy = true;
    verify(camera.frame().empty());
    fails([&] { camera.press(false); }, "BUSY");
    verify(bus.log.back() == 0x9129 && bus.presses == 2);
    bus.busy = false;
    for (U op : {0x9172, 0x912c, 0x9104, 0x101b}) {
        bus.method = op;
        auto n = bus.presses;
        camera.press(false);
        verify(camera.poll(true) == bus.image && bus.presses == n + 1);
    }
    camera.stop();
    std::cout << "PASS USB PTP synthetic" << std::endl;
}
