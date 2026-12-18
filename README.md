# Block-based Windowed Space-Saving for Recent Top-k Flow Monitoring

軟體定義網路及網路功能虛擬化（SDNFV）課程期末專題：**Accuracy, Certification, and Resource Trade-offs**。

> **研究方向已與助教確認為 Sliding Window（近期 Top-k）。** 早期規劃的「D10 門檻告警（`c ≥ T` vs. `c − e ≥ T`）」已不是本專題的主要研究問題，最多只作為額外的小型功能驗證，不應拿來當作近期 Top-k 的核心成果。

## 研究問題

> Under a fixed counter budget, how do block granularity and summary aggregation strategies affect the accuracy, certifiability, detection delay, and processing overhead of recent Top-k flow monitoring?

**在有限 Counter 預算下，Block 的切分粒度與摘要合併策略，會如何影響近期熱門 Flow 偵測的準確率、結果可認證性、偵測延遲及執行成本？**

一句話：我們不是在研究怎麼偵測「封包數超過門檻的 Flow」，而是在研究**有限記憶體下如何維護最近 W 筆封包中最熱門的 k 個 Flow，以及不同近似方法在準確率、可信度與效能上的取捨。**

## 專題三個部分

| 部分 | 內容 | 角色 |
| --- | --- | --- |
| **Part 1 · 原論文重現** | Figure 6：Space-Saving vs CountSketch，Zipf α = 0–3 下的 Precision / Recall / Runtime / Memory | 基礎 |
| **Part 2 · 額外參數實驗** | Space-Saving Counter Budget Sensitivity：α-specific 配置 vs 固定 M ∈ {500, 1K, 2K, 4K, 8K, 10K} | 補充 |
| **Part 3 · 主要研究修改** | Block-based Windowed Space-Saving：比較 Cumulative、Periodic-Reset、Naive Block Merge、Bound-Aware Block Merge（B = 2、4、8） | **核心** |

Part 3 的重點：

- 每個 Block 一份獨立 Space-Saving 摘要（總預算 M 平分給 B 個 Block），以 Ring Buffer 讓整個 Block 過期，而不是逐筆刪除。
- **Bound-Aware Merge** 利用 `c − e ≤ f ≤ c` 對各 Block 上下界加總，以區間中點排名，並在 `min L(S) > max(U(非選), U_unseen)` 時給出 **Top-k Membership Certification**。
- 以 Exact Sliding Window 作為 Ground Truth；同時報告 all-query 與 aligned-only（完整 W 邊界）準確率，避免對 Periodic-Reset 不公平。
- 限制：只支援 Block 邊界查詢（Block-aligned window）；Detection Delay 為每 50K 查詢取樣；Memory 不含 Merge 暫存空間與 Ground Truth。

## 程式與文件位置

主要整合專案：[`SpaceSaving_CountSketch_Integrated/`](SpaceSaving_CountSketch_Integrated/)

```sh
cd SpaceSaving_CountSketch_Integrated
make -j4 all
make test                    # Space-Saving、CountSketch、Windowed、Tie-aware、Periodic-Reset、手算 walkthrough
make periodic-comparison     # 四種方法家族、M=1600 的主要比較
make windowed-walkthrough    # 可手算的小型視窗驗證
```

| 主題 | 文件 |
| --- | --- |
| 整合專案說明與所有實驗指令 | [README](SpaceSaving_CountSketch_Integrated/README.md) |
| 期末整合書面報告與簡報 | [書面報告](report/sdnfv_final_report.md)、[簡報 (PPTX)](report/sdnfv_final_slides.pptx)、[簡報產生腳本](report/generate_slides.py) |
| 實體機 Container 正式實驗最終分析 | [RESULTS_ZH.md](SpaceSaving_CountSketch_Integrated/results/native-container/RESULTS_ZH.md)、[Run 索引](SpaceSaving_CountSketch_Integrated/results/native-container/README.md) |
| Windowed 方法、上下界與認證定義 | [WINDOWED_METHOD.md](SpaceSaving_CountSketch_Integrated/docs/WINDOWED_METHOD.md) |
| Challenging Workloads 與修訂 A1–A6 | [CHALLENGING_WORKLOADS.md](SpaceSaving_CountSketch_Integrated/docs/CHALLENGING_WORKLOADS.md)、[REAL_TRACE.md](SpaceSaving_CountSketch_Integrated/docs/REAL_TRACE.md) |
| 正確性稽核與 Benchmark 方法學 | [CORRECTNESS_AUDIT.md](SpaceSaving_CountSketch_Integrated/docs/CORRECTNESS_AUDIT.md)、[BENCHMARK_METHODOLOGY.md](SpaceSaving_CountSketch_Integrated/docs/BENCHMARK_METHODOLOGY.md) |
| Sensitivity 實驗定義與指標 | [SENSITIVITY_PROTOCOL.md](SpaceSaving_CountSketch_Integrated/docs/SENSITIVITY_PROTOCOL.md) |
| Periodic-Reset 比較結果 | [results/periodic/RESULTS_SUMMARY.md](SpaceSaving_CountSketch_Integrated/results/periodic/RESULTS_SUMMARY.md) |
| Sensitivity 結果 | [results/sensitivity/RESULTS_SUMMARY.md](SpaceSaving_CountSketch_Integrated/results/sensitivity/RESULTS_SUMMARY.md) |
| 相關研究 | [RELATED_WORK.md](SpaceSaving_CountSketch_Integrated/docs/RELATED_WORK.md)、[Sliding Window 文獻對照（FSP／FSW）](SpaceSaving_CountSketch_Integrated/docs/SLIDING_WINDOW_PAPER_COMPARISON_ZH.md) |
| 可手算的視窗驗證 | [案例說明](SpaceSaving_CountSketch_Integrated/examples/windowed_validation/README.md)、[結果表](SpaceSaving_CountSketch_Integrated/results/validation/WALKTHROUGH_ZH.md)、[工作說明](SpaceSaving_CountSketch_Integrated/docs/WINDOWED_VALIDATION_CONTRIBUTION_ZH.md) |
| 目前進度與待辦 | [PROJECT_STATUS.md](SpaceSaving_CountSketch_Integrated/docs/PROJECT_STATUS.md) |

[`figure6/`](figure6/) 保留最早獨立整合的 Figure 6 重現版本（含 calibrated / equal-memory 圖表），詳見 [figure6/README.md](figure6/README.md) 與 [第三方授權說明](figure6/THIRD_PARTY_NOTICES.md)。

## 研究定位與限制

- 本專題是課程中的**實作、方法組合與實驗分析**；不宣稱首次提出 Sliding Window、Block 淘汰、摘要合併或 Space-Saving 頻率上下界。
- Figure 6 是依照方法的部分重現：未實作 Probabilistic-InPlace，原作者的亂數、部分參數與程式無法完整取得。
- 主要結果為合成資料（Zipf 背景的四種原始情境，加上五種預先登記的 Challenging Workloads）；另以一段 MAWI 真實 Trace（一條鏈路、約 18 秒）補充驗證（報告第 9 節）。
- 視窗以封包數計，不是時間視窗。主網格的查詢間隔為 Q = W/2；B = 4/8 的細粒度查詢與查詢相位另見報告第 8 節（修訂 A6）。

## 分工

| 組員 | 負責範圍 | 交付物 |
| --- | --- | --- |
| [@Akhilesh1004](https://github.com/Akhilesh1004) | **Part 1–3 核心演算法實作與實體機 Container 正式實驗。** Space-Saving、CountSketch、Figure 6 部分重現；Space-Saving Counter Budget Sensitivity；Block-based Windowed Space-Saving（Block Rotation、Naive／Bound-Aware Merge、Top-k Membership／Order Certification）；Exact Sliding Window Ground Truth、Tie-aware 評估；Periodic-Reset Baseline；實體機受限 Docker 流程、Challenging Workloads、A3/A4/A6 補充實驗、MAWI 真實 Trace（A5）、Batch-timed Benchmark 與 16 項 Correctness Audit。 | `figure6/`；`SpaceSaving_CountSketch_Integrated/` 的 `include/`、`src/`、`tests/`、`scripts/`、`container/`、`results/`（`results/validation/` 與 `results/linux/` 除外），以及 `WINDOWED_METHOD.md`、`SENSITIVITY_PROTOCOL.md`、`CHALLENGING_WORKLOADS.md`、`REAL_TRACE.md`、`CORRECTNESS_AUDIT.md`、`BENCHMARK_METHODOLOGY.md`、`RELATED_WORK.md`、`PROJECT_STATUS.md` |
| 何錦鵬（[@hojinpongcs09-lab](https://github.com/hojinpongcs09-lab)） | **Repo 建立、文獻對照、手算驗證與 Linux VM 序列重跑。** 建立 repo 與初版專題規劃；整合 Figure 6 實驗與授權說明；修訂首頁 README；整理 Sliding Window 文獻（FSP／FSW）與本專題方法對照；新增可手算區塊視窗驗證；完成 Colima ARM64 Linux VM `M=1,600` 三輪序列效能重跑與誤差棒基準。 | `docs/SLIDING_WINDOW_PAPER_COMPARISON_ZH.md`、`docs/WINDOWED_VALIDATION_CONTRIBUTION_ZH.md`、`examples/windowed_validation/`、`tests/windowed_walkthrough.cpp`、`results/validation/`、`benchmarks/linux/`、`results/linux/2026-12-01/` |
| 李曄（[@li-yeh](https://github.com/li-yeh)） | **期末整合書面報告、口頭簡報與跨實驗結論統整。** 彙整 Part 1–3 文獻定位、手算驗證、實體機 Container 正式實驗（RQ1–RQ5、A3–A6、MAWI Trace、Batch Benchmark）與 Linux VM 歷史參考數據，完成交叉核對、研究限制界定與實務選型建議。 | `report/sdnfv_final_report.md`、`report/sdnfv_final_slides.pptx`、`report/generate_slides.py` |

## 參考資料

- Metwally, Agrawal, El Abbadi. [Efficient Computation of Frequent and Top-k Elements in Data Streams](https://doi.org/10.1007/978-3-540-30570-5_27). ICDT 2005.
- Homem, Carvalho. [Finding Top-k Elements in a Time-Sliding Window](https://doi.org/10.1007/s12530-010-9020-z). Evolving Systems, 2011.
- [Floating Top-k](https://doi.org/10.1016/j.ins.2018.09.066)（2019）、[Memento](https://arxiv.org/abs/1810.02899)（2018）、[Expiration Filter](https://doi.org/10.1016/j.comnet.2024.111010)（2025）、[Mergeable Summaries](https://doi.org/10.1145/2500128)（2013）。
- [byronknoll 的 C++ Space-Saving 實作](https://github.com/byronknoll/space-saving)、[Frequent Items 演算法比較套件](https://hadjieleftheriou.com/frequent-items/)。

## 實體機 Container 正式實驗（最終結果）

[最終結果分析（RQ1–RQ5）](SpaceSaving_CountSketch_Integrated/results/native-container/RESULTS_ZH.md)：在實體 Linux 主機（i7-12700KF）上以受限 Docker Container，於最終版本上一次跑完全部 stage（[run 索引](SpaceSaving_CountSketch_Integrated/results/native-container/README.md)），完成 Periodic-Reset 六種 M 的 Counter Sensitivity（1,728 列）、五種 Challenging Workloads（2,160 列）、預先登記的因素 Sweep、A3／A4／A6 補充實驗、MAWI 真實 Trace（A5）與新的 Batch-timed Benchmark。重點：

- **非對齊查詢與真實 Trace**：Block-based 相對 Periodic-Reset 的改善主要來自**非對齊查詢**——原四種情境約 +0.6 到 +1.2 pp（已飽和）；熱門 Flow 在一個 W 內更替的情境（`switching`、`burst`、`repeated`、`neartie`）整體約 +7 到 +10 pp（非對齊約 +16 到 +20 pp）；MAWI 真實 Trace（A5，5 段 × 2M 封包）在 M/B ≥ 200 的非對齊查詢 60/60 格 5/5 全勝 Periodic（5-tuple +19 到 +27 pp，來源位址 +10 pp）；A6 證實 Periodic 隨距上次 Reset 相位 φ 單調上升（63%→98%），Block 則幾乎不受相位影響（≤1.0 pp）。只在 Reset 邊界查詢時，Periodic-Reset 通常一樣好或更好；`highcard` 高基數、低記憶體時大 B 明顯較差（−10 到 −28 pp）。
- **Bound-Aware 與認證**：Bound-Aware 僅在**合成流量**且每個 Block counter 很少（M/B ≤ 100）時比 Naive 準（+1 到 +5 pp），在 `switching`／`burst` 與 **MAWI 真實 Trace（M/B ≤ 100 低於 Naive，5-tuple M=400 B=8 低 11.8 pp）**上反而較差，故**不建議預設使用**；其核心價值在於 100% 健全的認證（44,078 次認證查詢全對），查詢延遲約為 Naive 的 1.5–2 倍（高 M、B=8 時換算可達 update 成本的 85%）。
- **Update 成本與計時偏差**：Batch 計時下，Block 與 Periodic-Reset 更新成本同等級（平均差 −2.5% 到 +5.7%，個別配對分散很大，幾個百分點的差距不作解讀），比 Cumulative 慢約 13–26%；原逐筆計時每封包多 11.8–14.1 ns（1.7–2.1×）且在交錯迴圈下會反轉方法排序。

重跑方式見 [整合專案 README](SpaceSaving_CountSketch_Integrated/README.md#bare-metal-container-experiments-final-results) 與 [container/README.md](SpaceSaving_CountSketch_Integrated/container/README.md)。

## Linux VM 效能重跑（歷史結果，原始計時方法）

[2026-12-01 量測結果與誤差棒](SpaceSaving_CountSketch_Integrated/results/linux/2026-12-01/RESULTS_ZH.md)包含同一 Linux ARM64 虛擬機的三輪序列量測與環境紀錄；[重跑流程與限制](SpaceSaving_CountSketch_Integrated/benchmarks/linux/README.md)。此為 ARM64 VM、逐筆計時與交錯執行的結果，保留作為原始量測方法的參考，不代表實體 Linux 主機效能，也不與上方實體機的 Batch Benchmark 數值直接比較。
