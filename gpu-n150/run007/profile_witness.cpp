// Read one synthetic table and return decoded values. No device or OS adapter.
#include <iostream>
#include <vector>
#include <iterator>
#include "kern_dsi_profile.hpp"

int main() {
    std::vector<uint8_t> bytes(std::istreambuf_iterator<char>(std::cin), {});
    const auto p = XELP::DSI::parseProfile({bytes.data(), bytes.size()});
    if (!p.valid()) return 1;
    std::cout << +p.panel << ' ' << p.mode.width << ' ' << p.mode.height << ' '
              << p.mode.clockKHz << ' ' << p.mode.htotal() << ' ' << p.mode.vtotal()
              << ' ' << +p.lanes << ' ' << +p.orientationQuarterTurns;
    for (auto delay : p.ppsUs) std::cout << ' ' << delay;
    std::cout << ' ' << p.pwmHz << ' ' << p.minimum << ' ' << p.brightness
              << ' ' << +p.precision << ' ' << p.sequences.delayUs << '\n';
}
