#pragma once
#include "device.hpp"
#include <span>
#include <optional>
#include <thread>
#include <initializer_list>

namespace tj::ptp {
using U = std::uint32_t;
using Args = std::initializer_list<U>;
using View = std::span<const std::uint8_t>;
constexpr U Ok = 0x2001, Unsupported = 0x2005, Busy = 0x2019, NotReady = 0xa102;
struct Reply {
    U code;
    Bytes data;
};
struct Transport {
    virtual ~Transport() = default;
    virtual std::string open() = 0;
    virtual Reply call(U op, Args args, bool read, const Bytes &body) = 0;
};
inline U le(View p, size_t offset) {
    require(p.size() >= offset + 4, "PTP_DATA");
    return U(p[offset]) | U(p[offset + 1]) << 8 | U(p[offset + 2]) << 16 | U(p[offset + 3]) << 24;
}
inline void append(Bytes &dst, U n) {
    for (int i = 0; i < 32; i += 8)
        dst.push_back(std::uint8_t(n >> i));
}
template <typename F> void records(View bytes, F accept) {
    while (!bytes.empty()) {
        auto len = le(bytes, 0);
        if (len == 0)
            break;
        require(len >= 8 && len <= bytes.size(), "PTP_DATA");
        auto type = le(bytes, 4);
        if (!type)
            break;
        if (!accept(type, bytes.first(len)))
            break;
        bytes = bytes.subspan(len);
    }
}
struct Transfer {
    U id, size;
    bool jpg;
};
struct Changes {
    std::optional<U> target, mode, output;
    std::vector<Transfer> transfers;
    void parse(View bytes) {
        records(bytes, [this](U kind, View record) {
            if (kind == 0xc189 && record.size() >= 16) {
                auto key = le(record, 8), value = le(record, 12);
                if (key == 0xd11c)
                    target = value;
                if (key == 0xd1b1)
                    mode = value & 0xffff;
                if (key == 0xd1b0)
                    output = value;
            } else if (kind == 0xc186 || kind == 0xc1a9 || kind == 0xc1b8) {
                require(transfers.size() < 8, "STALE_SESSION");
                auto format = le(record, 12) & 0xffff;
                transfers.push_back(
                    {le(record, 8), le(record, 20), format == 0x3801 || format == 0x3808});
            }
            return true;
        });
    }
};
inline Bytes preview(const Bytes &bytes) {
    if (jpeg(bytes))
        return bytes;
    Bytes frame;
    records(bytes, [&](U kind, View record) {
        if ((kind == 1 || kind == 9 || kind == 11) && record.size() > 12 && record[8] == 255 &&
            record[9] == 216) {
            require(record.size() - 8 <= MaxFrame, "INVALID_JPEG");
            frame.assign(record.begin() + 8, record.end());
            return false;
        }
        return true;
    });
    return frame;
}

class R50 final : public Device {
    std::unique_ptr<Transport> io;
    bool remote = false, reporting = false, host = false, live = false;
    Changes saved;
    Clock::time_point keep{};
    static Bytes checked(Reply r) {
        if (r.code == Busy)
            throw std::runtime_error("BUSY");
        if (r.code == Unsupported)
            throw std::runtime_error("UNSUPPORTED");
        require(r.code == Ok, "USB_COMMAND");
        return std::move(r.data);
    }
    void send(U op, Args args = {}) { checked(io->call(op, args, false, {})); }
    void attempt(U op, Args args) noexcept {
        try {
            send(op, args);
        } catch (...) {
        }
    }
    void setProperty(U key, U value) {
        Bytes b;
        append(b, 12);
        append(b, key);
        append(b, value);
        checked(io->call(0x9110, {}, false, b));
    }
    void restore(U key, std::optional<U> previous) noexcept {
        if (previous)
            try {
                setProperty(key, *previous);
            } catch (...) {
            }
    }
    void receive(Changes &events) {
        auto r = io->call(0x9116, {}, true, {});
        if (r.code != NotReady && r.code != Busy)
            events.parse(checked(std::move(r)));
    }
    Bytes fetch(Transfer t) {
        require(t.size > 0 && t.size <= MaxPhoto, "INVALID_JPEG");
        Bytes image;
        image.reserve(t.size);
        // Negotiate a read operation only at offset zero. Never repeat a shutter command.
        constexpr U ops[] = {0x9107, 0x9172, 0x912c, 0x9104, 0x101b};
        size_t choice = 0;
        while (image.size() < t.size) {
            U offset = static_cast<U>(image.size());
            U block = std::min(1u << 20, t.size - offset);
            Reply r{};
            for (;;) {
                U op = ops[choice];
                try {
                    if (op == 0x9104)
                        r = io->call(op, {t.id}, true, {});
                    else if (op == 0x912c)
                        r = io->call(op, {t.id, offset, block, 0}, true, {});
                    else
                        r = io->call(op, {t.id, offset, block}, true, {});
                } catch (const std::runtime_error &e) {
                    if (std::string(e.what()) != "UNSUPPORTED")
                        throw;
                    r = {Unsupported, {}};
                }
                if (r.code != Unsupported || offset || choice + 1 >= std::size(ops))
                    break;
                ++choice;
            }
            auto part = checked(std::move(r));
            if (ops[choice] == 0x9104) {
                require(part.size() == t.size, "INVALID_JPEG");
                block = t.size;
            }
            require(!part.empty() && part.size() <= block, "INVALID_JPEG");
            image.insert(image.end(), part.begin(), part.end());
        }
        require(jpeg(image), "INVALID_JPEG");
        return image;
    }

  public:
    explicit R50(std::unique_ptr<Transport> t) : io(std::move(t)) {}
    std::string probe() override { return io->open(); }
    void connect() override {
        send(0x9114, {1});
        remote = true;
        send(0x9115, {1});
        reporting = true;
        attempt(0x913d, {0x1fff});
        for (int i = 0; i < 12; i++) {
            receive(saved);
            for (auto &t : saved.transfers)
                attempt(0x9118, {t.id});
            require(saved.transfers.empty(), "STALE_SESSION");
            if (saved.target && saved.mode && saved.output)
                break;
            if (i == 2) {
                if (!saved.target)
                    attempt(0x9127, {0xd11c});
                if (!saved.mode)
                    attempt(0x9127, {0xd1b1});
                if (!saved.output)
                    attempt(0x9127, {0xd1b0});
            }
            std::this_thread::sleep_for(50ms);
        }
        require(saved.target.has_value(), "USB_PROPERTIES");
        if (*saved.target != 4) {
            setProperty(0xd11c, 4);
            host = true;
        }
        send(0x911a, {0x0fffffff, 4096, 1});
        keep = Clock::now() + 20s;
    }
    void start() override {
        live = true;
        if (saved.mode.value_or(0) != 1)
            setProperty(0xd1b1, 1);
        if (saved.output.value_or(0) != 2)
            setProperty(0xd1b0, 2);
    }
    void stop() override {
        if (!live)
            return;
        restore(0xd1b0, saved.output.value_or(1));
        restore(0xd1b1, saved.mode.value_or(0));
        live = false;
    }
    Bytes frame() override {
        auto r = io->call(0x9153, {0x200000, 0, 0}, true, {});
        if (r.code == NotReady || r.code == Busy)
            return {};
        return preview(checked(std::move(r)));
    }
    void press(bool af) override {
        raw = false;
        try {
            send(0x9128, {1, af ? 0u : 1u});
            if (af)
                std::this_thread::sleep_for(350ms);
            send(0x9128, {2, af ? 0u : 1u});
        } catch (...) {
            attempt(0x9129, {2});
            attempt(0x9129, {1});
            throw;
        }
        try {
            send(0x9129, {2});
        } catch (...) {
            attempt(0x9129, {1});
            throw;
        }
        send(0x9129, {1});
    }
    Bytes poll(bool armed) override {
        if (Clock::now() >= keep) {
            attempt(0x911d, {});
            keep = Clock::now() + 20s;
        }
        Changes events;
        receive(events);
        Bytes result;
        for (auto &t : events.transfers) {
            if (!t.jpg) {
                attempt(0x9118, {t.id});
                raw = true;
                continue;
            }
            try {
                require(armed && result.empty(), "STALE_SESSION");
                result = fetch(t);
                send(0x9117, {t.id});
            } catch (...) {
                attempt(0x9118, {t.id});
                throw;
            }
        }
        return result;
    }
    ~R50() override {
        stop();
        if (host)
            restore(0xd11c, saved.target);
        if (reporting)
            attempt(0x9115, {0});
        if (remote)
            attempt(0x9114, {0});
    }
};
} // namespace tj::ptp
