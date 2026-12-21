#include <windows.h>
#include <intrin.h>
#include <dxgi1_4.h>
#include <pdh.h>
#include <pdhmsg.h>
#include <wrl/client.h>
#include <cstdint>
#include <cstdlib>
#include <cwchar>
#include <iostream>
#include <string>
#include <vector>

using Microsoft::WRL::ComPtr;

static std::string json_string(const wchar_t* value) {
    int size = WideCharToMultiByte(CP_UTF8, 0, value, -1, nullptr, 0, nullptr, nullptr);
    std::string utf8(size, '\0');
    WideCharToMultiByte(CP_UTF8, 0, value, -1, utf8.data(), size, nullptr, nullptr);
    std::string out = "\"";
    for (int i = 0; i + 1 < size; ++i) {
        unsigned char c = utf8[i];
        if (c == '"' || c == '\\') out += '\\';
        if (c >= 32) out += static_cast<char>(c);
    }
    return out + '"';
}

static int adapters() {
    ComPtr<IDXGIFactory1> factory;
    if (FAILED(CreateDXGIFactory1(IID_PPV_ARGS(&factory)))) return 2;
    std::cout << "[";
    bool first = true;
    for (UINT i = 0;; ++i) {
        ComPtr<IDXGIAdapter1> adapter;
        HRESULT result = factory->EnumAdapters1(i, &adapter);
        if (result == DXGI_ERROR_NOT_FOUND) break;
        if (FAILED(result)) return 2;
        DXGI_ADAPTER_DESC1 desc{};
        if (FAILED(adapter->GetDesc1(&desc)) || desc.Flags & DXGI_ADAPTER_FLAG_SOFTWARE) continue;
        if (!first) std::cout << ",";
        first = false;
        std::cout << "{\"name\":" << json_string(desc.Description)
            << ",\"vendor_id\":" << desc.VendorId << ",\"device_id\":" << desc.DeviceId
            << ",\"dedicated_bytes\":" << desc.DedicatedVideoMemory
            << ",\"shared_bytes\":" << desc.SharedSystemMemory;
        // DXGI budgets belong to this diagnostic process, not to the inference engine.
        ComPtr<IDXGIAdapter3> modern;
        if (SUCCEEDED(adapter.As(&modern))) {
            DXGI_QUERY_VIDEO_MEMORY_INFO info{};
            if (SUCCEEDED(modern->QueryVideoMemoryInfo(0, DXGI_MEMORY_SEGMENT_GROUP_LOCAL, &info)))
                std::cout << ",\"probe_local_budget_bytes\":" << info.Budget;
            if (SUCCEEDED(modern->QueryVideoMemoryInfo(0, DXGI_MEMORY_SEGMENT_GROUP_NON_LOCAL, &info)))
                std::cout << ",\"probe_nonlocal_budget_bytes\":" << info.Budget;
        }
        std::cout << "}";
    }
    std::cout << "]";
    return 0;
}

static int dedicated_usage(unsigned long pid) {
    PDH_HQUERY query{};
    if (PdhOpenQueryW(nullptr, 0, &query) != ERROR_SUCCESS) return 2;
    struct Guard { PDH_HQUERY q; ~Guard(){PdhCloseQuery(q);} } guard{query};
    PDH_HCOUNTER counter{};
    if (PdhAddEnglishCounterW(query,L"\\GPU Process Memory(*)\\Dedicated Usage",0,&counter) != ERROR_SUCCESS
        || PdhCollectQueryData(query) != ERROR_SUCCESS) return 2;
    DWORD bytes = 0, count = 0;
    if (PdhGetFormattedCounterArrayW(counter,PDH_FMT_LARGE,&bytes,&count,nullptr) != PDH_MORE_DATA || !bytes) return 2;
    std::vector<unsigned char> buffer(bytes);
    auto items = reinterpret_cast<PDH_FMT_COUNTERVALUE_ITEM_W*>(buffer.data());
    if (PdhGetFormattedCounterArrayW(counter,PDH_FMT_LARGE,&bytes,&count,items) != ERROR_SUCCESS) return 2;
    std::wstring prefix = L"pid_" + std::to_wstring(pid) + L"_";
    bool found = false;
    std::uint64_t total = 0;
    for (DWORD i=0;i<count;++i) {
        const auto& item=items[i];
        if (!item.szName || _wcsnicmp(item.szName,prefix.c_str(),prefix.size()) != 0) continue;
        if (item.FmtValue.CStatus != PDH_CSTATUS_VALID_DATA && item.FmtValue.CStatus != PDH_CSTATUS_NEW_DATA) continue;
        if (item.FmtValue.largeValue < 0) continue;
        found = true;
        total += static_cast<std::uint64_t>(item.FmtValue.largeValue);
    }
    if (!found) return 3;
    std::cout << total;
    return 0;
}

int wmain(int argc,wchar_t** argv) {
    if (argc == 1) return adapters();
    if (argc == 2 && !wcscmp(argv[1], L"--cpu")) {
        int regs[4]{};
        __cpuid(regs, 0);
        const int last = regs[0];
        if (last < 1) return 2;
        __cpuid(regs, 1);
        const int flags = regs[2];
        const bool avx = IsProcessorFeaturePresent(PF_AVX_INSTRUCTIONS_AVAILABLE) != FALSE;
        bool bmi2 = false;
        if (last >= 7) {
            __cpuidex(regs, 7, 0);
            bmi2 = (regs[1] & (1 << 8)) != 0;
        }
        std::cout << std::boolalpha << "{\"fma\":" << (avx && (flags & (1 << 12)))
                  << ",\"f16c\":" << (avx && (flags & (1 << 29)))
                  << ",\"bmi2\":" << bmi2 << "}";
        return 0;
    }
    if (argc != 3 || wcscmp(argv[1],L"--pid")) return 1;
    wchar_t* end = nullptr;
    unsigned long pid = wcstoul(argv[2],&end,10);
    if (!pid || *end) return 1;
    return dedicated_usage(pid);
}
