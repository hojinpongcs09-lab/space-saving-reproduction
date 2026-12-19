# Linux VM 的序列效能量測

此流程為既有 Windowed／Periodic 預設 M=1600 比較提供同環境重跑、環境紀錄與誤差棒。不修改演算法或現有計時器。已量測的結果見 [2026-12-01 報告](../../results/linux/2026-12-01/RESULTS_ZH.md)。

## 已執行條件

- 主機 Apple M5 Pro、24 GiB、macOS 26.6.2；Colima VZ Linux ARM64 VM，2 vCPU、4 GiB。
- Debian 12 容器；GCC 12.2.0、C++17、`-O3`，完整套件版本與核心見 environment.txt。
- 容器固定可用 vCPU 0、2 GiB 上限、網路關閉。沒有刻意同時啟動其他 benchmark；主機背景工作、頻率、溫度與實體核心配置無法完全控制。
- 原始演算法來源為 `3f816ef`；來源檔與原始輸出 SHA-256、映像識別、主機與容器設定均保存於結果目錄。
- 編譯及六組測試先完成；另跑小型 `--validate`，不與時間量測混合。
- 暖機：完整 N=2M、static、alpha=1、一個種子，排除於統計。這不是每一情境／配置單獨暖機；後續仍有固定順序與快取影響。
- 三輪依序執行預設完整比較：N=2M、A=10K、W=100K、M=1600、k=20、Q=50K、B=2/4/8、alpha=1/1.5/2、四種情境、每種三個種子。每輪 288 筆，合計 864 筆。
- 相同種子跨三輪重用同一串流。不可把 3 種子 × 3 輪當成 9 個獨立樣本。

## 重跑

在 repo 根目錄執行。先啟動 Docker；若使用 Colima，可用 `colima start --cpu 2 --memory 4`。不同主機應使用新結果目錄，避免覆蓋既有量測。

```sh
docker build -t space-saving-linux-bench:2026-12-01 SpaceSaving_CountSketch_Integrated/benchmarks/linux
mkdir -p /tmp/space-saving-linux-new
docker run --rm --network none --cpuset-cpus=0 --memory=2g \
  -v "$PWD/SpaceSaving_CountSketch_Integrated:/source:ro" \
  -v /tmp/space-saving-linux-new:/results \
  space-saving-linux-bench:2026-12-01 sh /source/benchmarks/linux/run.sh
docker run --rm --network none --cpuset-cpus=0 --memory=2g \
  -v "$PWD/SpaceSaving_CountSketch_Integrated:/source:ro" \
  -v /tmp/space-saving-linux-new:/results \
  space-saving-linux-bench:2026-12-01 python3 /source/benchmarks/linux/summarize.py /results
```

映像固定基底 digest，但 apt 套件來源會隨時間更新；要精確重建當次工具鏈，需保存／使用記錄的映像，或以 Debian snapshot 固定套件。單靠同一 Dockerfile 不保證相同套件版本。容器中會複製專案並清除複製品的 build 後重新編譯，不改寫主機既有 build 或舊實驗結果。

## 統計定義與檔案

- `round_1/2/3.csv`：原始量測；log 與 conditions 記錄執行狀態及 guest 負載。
- `validation.csv/log`、`build-test.log`：獨立正確性與 Linux 測試紀錄。
- `warmup.csv/log`：不納入結果的暖機，保留供追溯。
- `per_seed_timing.csv`：每種子先對三輪取平均、計算 round SD 與 CV。
- `timing_summary.csv`：每個 scenario／alpha／method／B，以三個種子均值計算平均及樣本 SD；另外列同種子 round CV 的中位數。
- 三張圖只畫 alpha=1 的四種情境，縱軸從零開始；其他 alpha 的統計保留在 CSV。誤差棒為三個種子均值的樣本 SD，不是信賴區間，也不包含全部重跑抖動的獨立估計。
- 總時間為每個 run 的逐更新與查詢計時加總，不含資料生成、oracle 與計分，不能當作端到端執行時間。Naive／Bound 共用更新量測，不能當成獨立更新樣本。

這完成的是同一 Linux VM 下的可追溯重跑，不是實體 Linux 主機量測。若課程要求裸機或隊伍共同主機，需在該主機另跑，不能將本資料重新標成裸機結果。Figure 6、全部六種 M、真實 trace 與新的批次計時器都不在本次範圍。
