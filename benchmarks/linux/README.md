# Historical results · Linux VM

何錦鵬在 Colima ARM64 VM 上序列重跑三輪的[原始結果](../../results/linux/2026-12-01/RESULTS_ZH.md)保留逐筆計時的比較價值。虛擬 CPU、交錯計時和硬體均與實體機不同。原始環境及來源雜湊指向當時版本，現行效能分析請用 [Batch Benchmark](../../docs/BENCHMARK_METHODOLOGY.md)。

從根目錄重算歷史統計，先對同一 seed 的三輪取平均，再對三個 seed 平均值計算 sample SD。

```sh
mkdir -p outputs/linux-vm
cp results/linux/2026-12-01/round_*.csv outputs/linux-vm/
python3 benchmarks/linux/summarize.py outputs/linux-vm
```
