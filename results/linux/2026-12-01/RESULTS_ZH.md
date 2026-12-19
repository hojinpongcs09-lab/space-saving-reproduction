# Historical results · Linux 虛擬機效能重跑結果

此處以 ARM64 VM 逐筆交錯計時。正式效能結論請見[實體機 Batch Benchmark](../../native-container/RESULTS_ZH.md)。

三輪各 288 筆，共 864 筆。每個情境／alpha／方法先對同種子三輪取平均，再對三個種子算平均與樣本標準差。誤差棒不是九個獨立樣本，也不是信賴區間。

三輪所有非時間欄位完全一致。暖機與獨立驗證結果不納入平均。

## Shift、alpha=1 的量測

| 方法 | B | 更新 ms（平均 ± 種子 SD） | 查詢 ms（平均 ± 種子 SD） | 查詢重跑 CV 中位數 % |
|---|---:|---:|---:|---:|
| Bound-Aware-Block-Merge | 2 | 60.9449 ± 0.4372 | 5.7828 ± 0.1016 | 1.62 |
| Bound-Aware-Block-Merge | 4 | 58.3957 ± 0.3085 | 6.0011 ± 0.0644 | 1.19 |
| Bound-Aware-Block-Merge | 8 | 56.5329 ± 0.2711 | 6.6249 ± 0.0421 | 1.00 |
| Cumulative-SpaceSaving | 0 | 69.0556 ± 1.6669 | 2.0405 ± 0.0261 | 2.06 |
| Naive-Block-Merge | 2 | 60.9449 ± 0.4372 | 4.0687 ± 0.0302 | 3.10 |
| Naive-Block-Merge | 4 | 58.3957 ± 0.3085 | 3.9864 ± 0.0904 | 1.47 |
| Naive-Block-Merge | 8 | 56.5329 ± 0.2711 | 3.7841 ± 0.0770 | 1.01 |
| Periodic-Reset-SpaceSaving | 0 | 62.0962 ± 0.7309 | 2.0518 ± 0.0229 | 2.52 |

![update_ms](./update_ms_alpha1.png)

![query_ms](./query_ms_alpha1.png)

![runtime_ms](./runtime_ms_alpha1.png)

所有條件的同種子查詢重跑 CV：中位數 1.41%，最大 7.87%。較大的 CV 應回查 per_seed_timing.csv，不能從均值直接推論顯著性。

完整三種 alpha、四種情境數值見 [timing_summary.csv](timing_summary.csv)，同種子抖動見 [per_seed_timing.csv](per_seed_timing.csv)。

量測限制：Mac 上的 Colima ARM64 Linux VM；非實體 Linux 主機。固定 vCPU affinity 不代表固定實體核心／頻率。原程式逐更新計時、固定方法順序、共享 Naive／Bound 更新路徑，仍有計時成本與快取影響。時間為完整 run 的總和，未包含資料生成與精確基準，不代表端到端吞吐。

本次只重跑 M=1600 的 Windowed／Periodic 比較；未重跑 Figure 6 或六種預算 sweep。主機其他負載無法完全隔離，不宣稱裸機效能、普遍最快或顯著優勢。
