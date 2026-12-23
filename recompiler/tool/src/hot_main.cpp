// rx_hot <game.elf> <list of F_addresses> <output directory> <bytes per file>: translates the listed functions ("all": every function).
// rx_hot <game.elf> --odd-calls: lists calls whose callee returns values outside the calling convention.
#include "ElfImage.hpp"
#include "GuestImage.hpp"
#include "Translator.hpp"

#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <exception>
#include <fstream>
#include <iostream>
#include <string>

int main(int argc, char** argv) {
    try {
        if (argc < 3) {
            std::cerr << "usage: rx_hot <game.elf> <list|all> <directory> <bytes per file> | rx_hot <game.elf> --odd-calls\n";
            return 2;
        }
        const auto image = rx::ElfImage::Load(argv[1]);
        const auto functions = rx::DiscoverFunctions(image, image.Functions());
        if (std::string(argv[2]) == "--odd-calls") {
            rx::TranslationReport report;
            for (const auto& [address, registers] : rx::FindOddCalls(image, functions, report)) std::printf("%llx %x\n", (unsigned long long)address, registers);
            for (const auto& [name, count] : report.unsupported) std::printf("# %s: %zu\n", name.c_str(), count);
            return 0;
        }
        std::ifstream list(argv[2]);
        std::vector<std::uint64_t> selected;
        for (std::string line; std::getline(list, line);) {
            const auto at = line.find("F_");
            if (at != std::string::npos) selected.push_back(std::strtoull(line.c_str() + at + 2, nullptr, 16));
        }
        if (selected.empty() && std::string(argv[2]) != "all") throw std::runtime_error("empty function list");
        std::sort(selected.begin(), selected.end());
        selected.erase(std::unique(selected.begin(), selected.end()), selected.end());
        const auto report = rx::TranslateSelected(image, functions, selected, rx::ReadJumpImports(argv[1]), argv[3], std::stoul(argv[4]));
        std::printf("%zu functions (%zu listed), %zu instructions, %.1f MB of source, largest %.1f MB\n", report.functions, selected.size(), report.instructions,
                    report.generatedSourceBytes / 1e6, report.largestFunctionSourceBytes / 1e6);
        for (const auto& [name, count] : report.unsupported) std::printf("  %zu  %s\n", count, name.c_str());
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "rx_hot: " << error.what() << "\n";
        return 1;
    }
}
