# 實體機 Container 實驗：最終結果分析（2026-12-06）

**研究主題：Improving Recent Top-k Flow Monitoring with Block-based Windowed Space-Saving**

本文件依據同一次正式執行的原始資料撰寫，所有數字均可由下列檔案重新產生：

| 內容 | 位置 |
|---|---|
| 正式執行（原始 CSV、Log、環境、MANIFEST） | [`20261206T170536Z-35a53fc/`](20261206T170536Z-35a53fc/) |
| 自動產生的準確率表格與圖 | [`analysis/accuracy/ACCURACY_TABLES.md`](20261206T170536Z-35a53fc/analysis/accuracy/ACCURACY_TABLES.md)、`analysis/accuracy/plots/` |
| 自動產生的效能表格與圖 | [`analysis/benchmark/BENCHMARK_TABLES.md`](20261206T170536Z-35a53fc/analysis/benchmark/BENCHMARK_TABLES.md)、`analysis/benchmark/plots/` |
| 補充統計（成對比較、認證、最佳 B、合併誤差診斷） | [`diagnostics/SUPPLEMENTARY_TABLES.md`](diagnostics/SUPPLEMENTARY_TABLES.md)；來源與限制見 [`diagnostics/PROVENANCE.md`](diagnostics/PROVENANCE.md) |
| 快速演練（只驗證流程，不作為結果） | `20261206T170353Z-0bbe646-quick/`（未納入 Git） |

> 數字以「平均 ± 標準差」或「平均 [最小, 最大]」表示。每格的成對比較使用 3 個 α × 3 個 Seed = 9 組同 Seed 配對；不同 α 的配對**不是**獨立樣本，因此本文不做顯著性檢定，只報告效果大小、範圍與 9 組中的勝／平／負次數。差異以百分點（pp）表示。

## 1. 執行環境與可追溯性

| 項目 | 值 |
|---|---|
| 主機 | 實體機（`systemd-detect-virt` = `none`），Gigabyte B760M DS3H AX DDR4 |
| CPU | Intel Core i7-12700KF，20 logical CPUs；P-core = CPU 0–15（8 核 × SMT 2），E-core = CPU 16–19 |
| RAM | 31 GiB |
| Kernel | Linux 7.0.0-44-generic（Ubuntu 24.04 HWE），x86_64 |
| CPU 頻率設定 | governor = `powersave`，turbo 開啟（依要求未修改 Host 設定，只記錄） |
| Docker | Rootful Docker；Image `sdnfv-ss-bench:latest`（`sha256:37ba7506…`），Base `debian:bookworm-slim@sha256:99c0b25c…` |
| Compiler | g++ 12.2.0（Debian 12.2.0-14+deb12u1），`-O3 -std=c++17` |
| Git | `35a53fc`（branch `research/bare-metal-container-experiments`，工作目錄乾淨）；回歸基準 `cabdc85`（main，PR #7 之後） |
| 準確率 Container | cpuset 0–7，10 GiB，pids 512，`--network none`，非 root，`--cap-drop ALL`，唯讀 rootfs 與原始碼 |
| Benchmark Container | cpuset 10,11（同一 P-core 的兩個 SMT thread），行程固定在 CPU 10，4 GiB，`--network none` |
| 完整性 | `MANIFEST.sha256` 記錄執行結束時每個結果檔的 SHA-256。`benchmark/main/query_raw.csv` 在執行後才以 `gzip -9 -n` 壓縮進 Git，因此直接執行 `sha256sum -c MANIFEST.sha256` 會回報該檔不存在；以 `zcat benchmark/main/query_raw.csv.gz \| sha256sum` 驗證，解壓後內容與 MANIFEST 記錄一致（見 `COMPRESSED_FILES.txt`），其餘檔案逐一驗證通過。`source_sha256.txt` 記錄每個原始碼檔的 checksum |

限制的實際生效情形（cpuset、memory、pids、非 root、無 capability、無網路、唯讀）都已在 Container 內檢查並通過，記憶體與 pids 上限也用刻意超量的探測確認會被擋下（`env/`）。Benchmark 期間開發 Container（CPU 0–7）在執行中但處於閒置狀態。

## 2. 實驗設定（預先登記，見 `docs/CHALLENGING_WORKLOADS.md`）

共同設定：N = 2,000,000 封包、背景 Zipf(α) 共 A = 10,000 個 ID、W = 100,000（以封包數計的視窗）、k = 20、查詢間隔 Q = 50,000（共 39 個查詢點：20 個在 W 的倍數上，稱「對齊」；19 個在 W/2 處，稱「非對齊」）、α ∈ {1, 1.5, 2}、每個 α 3 個 Seed。8 種方法設定：Cumulative、Periodic-Reset、Naive B=2/4/8、Bound-Aware B=2/4/8，全部使用同一串流、同一查詢點、同一個 Exact Sliding Window Oracle 與 Tie-aware 指標。

| 實驗 | 規模 | 狀態 |
|---|---|---|
| 單元測試（`make test` 的 8 個測試程式，含 637,971 項性質檢查；這是該 run 當時的數量，目前為 11 項） | — | 全部通過 |
| Workload 回歸：新 binary vs `cabdc85` binary 的 CSV | small 設定 + 完整 M=1600 | **IDENTICAL**（只略過計時欄位） |
| Periodic-Reset Counter Sensitivity（原四種情境） | 4 情境 × 3 α × 3 Seed × 6 M × 8 方法 | **1,728 / 1,728 列** |
| Challenging Workloads 主網格 | 5 情境 × 3 α × 3 Seed × 6 M × 8 方法 | **2,160 / 2,160 列** |
| 預先登記的因素 Sweep | switching 週期、burst 長度×強度、highcard 比例、視窗大小（M ∈ {400, 1600}） | 全部完成 |
| Batch Benchmark | 5 情境 × 3 α × 3 Seed × M ∈ {400, 1600, 6400} × 5 種 update 結構 × 5 輪（+1 輪 warm-up） | 完成，checksum 各輪一致 |
| 原 instrumented timing（`windowed_experiment`） | M=1600，3 輪 | 完成 |

所有實驗：**Bound violation = 0**；Block 方法每次查詢都涵蓋完整 W；Periodic-Reset 在對齊點涵蓋完整 W、非對齊點只涵蓋目前 Reset 區間（平均觀察到視窗的 75.64% = (20×1 + 19×0.5)/39）。

**事前修訂（皆在正式執行前，原因見 `docs/CHALLENGING_WORKLOADS.md`）**：A1：W = 200,000 時原定 Q = 50,000 無法讓 B=2 對齊 Block 邊界，改用 Q′ = lcm(Q, W/2) = 100,000；A2：補回未能編譯的 `workloads.hpp` 缺漏區段，參數不變。

## 3. 研究問題

### RQ1：Block-based 是否比 Cumulative 和 Periodic-Reset 更能追蹤近期 Top-k？

**結論：是，但改善「幾乎完全來自非對齊查詢」，且在原四種情境的改善只有約 1 pp；在熱門 Flow 會在一個 W 之內出現又消失的流量下，改善約 7–10 pp（所有查詢平均；只看非對齊查詢約 16–20 pp，真實 Trace 為 +19 到 +27 pp（5-tuple）、約 +10 pp（來源位址），見第 8、9 節）。高基數＋低記憶體時 Block-based 明顯較差。**

Tie-aware Recall（%），M = 1600，平均 3 α × 3 Seed：

| 情境 | Cumulative | Periodic-Reset | Naive B=2 | Naive B=4 | Naive B=8 | Bound B=2 | Bound B=4 | Bound B=8 |
|---|---|---|---|---|---|---|---|---|
| static | 98.95 | 99.22 | 100.00 | 100.00 | 99.86 | 100.00 | 100.00 | 99.80 |
| shift | 68.45 | 99.22 | 100.00 | 100.00 | 99.97 | 100.00 | 100.00 | 99.91 |
| gradual | 69.56 | 98.82 | 100.00 | 99.99 | 99.91 | 100.00 | 100.00 | 99.89 |
| overlap | 79.59 | 99.22 | 100.00 | 100.00 | 99.97 | 100.00 | 100.00 | 99.91 |
| switching | 49.72 | 90.91 | 100.00 | 100.00 | 100.00 | 99.91 | 99.76 | 99.57 |
| burst | 61.25 | 89.96 | 99.93 | 99.94 | 99.93 | 99.87 | 99.69 | 99.22 |
| repeated | 25.10 | 90.80 | 99.87 | 99.76 | 99.59 | 99.90 | 99.80 | 99.47 |
| neartie | 77.19 | 91.77 | 100.00 | 99.97 | 99.03 | 100.00 | 99.97 | 98.56 |
| highcard | 97.99 | 98.92 | 99.69 | 97.08 | 90.27 | 99.62 | 97.48 | 92.75 |

同 Seed 配對差（Block − Periodic-Reset，pp，平均 ± SD，括號為 9 組中的勝/平/負）：

| 情境 | M | Naive B=2 | Naive B=8 | Bound B=2 | Bound B=8 |
|---|---|---|---|---|---|
| static | 1600 | +0.78 ±0.21 (9/0/0) | +0.64 ±0.20 (9/0/0) | +0.78 ±0.21 (9/0/0) | +0.58 ±0.25 (9/0/0) |
| shift | 1600 | +0.78 ±0.28 (9/0/0) | +0.75 ±0.26 (9/0/0) | +0.78 ±0.28 (9/0/0) | +0.70 ±0.24 (9/0/0) |
| switching | 1600 | +9.09 ±1.04 (9/0/0) | +9.09 ±1.04 (9/0/0) | +9.00 ±1.02 (9/0/0) | +8.66 ±1.16 (9/0/0) |
| burst | 1600 | +9.97 ±0.70 (9/0/0) | +9.97 ±0.71 (9/0/0) | +9.91 ±0.72 (9/0/0) | +9.26 ±1.31 (9/0/0) |
| repeated | 1600 | +9.07 ±0.15 (9/0/0) | +8.79 ±0.46 (9/0/0) | +9.10 ±0.13 (9/0/0) | +8.68 ±0.62 (9/0/0) |
| neartie | 1600 | +8.23 ±1.62 (9/0/0) | +7.26 ±2.45 (9/0/0) | +8.23 ±1.62 (9/0/0) | +6.79 ±3.00 (9/0/0) |
| highcard | 400 | −14.10 ±4.41 (0/0/9) | −27.69 ±5.43 (0/0/9) | −9.97 ±3.34 (0/0/9) | −22.81 ±6.41 (0/0/9) |
| highcard | 1600 | +0.77 ±0.50 (8/1/0) | −8.65 ±2.22 (0/0/9) | +0.70 ±0.65 (7/0/2) | −6.17 ±2.78 (0/0/9) |

重點：

1. **差異的來源主要是查詢時點。** Periodic-Reset 在對齊點的 Recall 為 99.7–100%（M ≥ 1600），與 Block-based 相同或略高；只在非對齊點下降（原四種情境 97.6–98.4%；switching、burst、repeated、neartie 79–83%；highcard 97.8%）。只看對齊查詢時，324 個（情境×M×方法）格中 291 格沒有任何一組配對是 Block 較好，且常常較差（例：highcard M=1600 B=8 −9.64 pp，burst M=400 B=8 −3.64 pp），因為兩者都看完整 W，但 Block 把 M 分給 B 個摘要。**例外**是 switching 在 M ≤ 800：即使在對齊點，Naive B=2/4 仍比 Periodic 高 +1.0 到 +2.4 pp（6/3/0），可能原因（推測，未做專門診斷）是 Periodic 的單一摘要在一個 W 內經歷多次熱門 Flow 更替，較晚出現的熱門 Flow 進入摘要時繼承了較大的 error。完整表格見 `diagnostics/SUPPLEMENTARY_TABLES.md` §2。
2. **原四種情境存在 Accuracy Saturation。** M ≥ 1600 時所有 Block 設定都在 99.8–100%，Periodic-Reset 98.8–99.2%，改善 +0.6 到 +1.2 pp；雖然 9/9 配對同方向，但數值很小，不應誇大。這與舊結果（Periodic 約 99.12%、Cumulative 約 79.13%）一致——本次四情境平均 Periodic = 99.12%、Cumulative = 79.14%。
3. **Challenging 情境才出現實際差距。** switching、burst、repeated、neartie 在 M ≥ 1600 時，Block-based 比 Periodic-Reset 高約 +6.8 到 +10.0 pp，9/9 配對都較好。Top-k 集合完全正確的比例差距更大：burst M=1600 時 Periodic 58.1%，Naive B=2/4/8 為 98.6–98.9%；switching M=1600 時 Periodic 60.7%，Naive 100%。
4. **Cumulative 在任何分布改變下都不適用**：shift 68%、switching 50%、burst 61%、repeated 25%；只在 static 與 highcard 上和其他方法接近。
5. **因素 Sweep（M = 400 / 1600，平均 3 α）**：
   - Hot-flow 持續時間：switching 週期 0.25W → 1.5W 時，Periodic-Reset 由 74.4/78.2% 升到 94.4/95.4%；Naive B=4 維持 96.2–100%。熱門 Flow 越短命，Periodic 大致越差，但不是單調的（M=1600 時 1.0W 為 85.6%，低於 0.75W 的 90.9%）；原因是切換點相對 Reset 的相位，見第 7 節 A3。
   - Burst：Periodic 86.5–97.2%；Naive B=2 在 M=1600 為 98.9–100%。burst 強度越高，Cumulative 掉得越多（share 0.5、長度 0.1W：54%）。
   - 視窗大小：W = 50,000 時 Q = W，**所有查詢點都是 Reset 邊界**，Periodic-Reset 達 98.7–100%，與 Block 相當。這不是 Periodic 變好，而是查詢只落在它的有利時點；這支持第 1 點。W = 200,000（Q′ = 100,000）時 Periodic 回到 88–91%。
   - Flow cardinality：highcard 單次出現 ID 的比例 0.25 → 0.75，在 M=400 時 Naive B=2 由 97.0% 降到 59.9%，Periodic 由 99.0% 降到 74.7%。
6. **偵測延遲不具鑑別力。** 本框架只在每 Q = 50,000 封包取樣一次，Periodic 與 Block 的平均延遲都接近 0；但 Periodic 的偵測涵蓋率為 95.8–99.5%（Block 為 100%），Cumulative 只有 10–13%。

7. **熱門 Flow 跨越 Reset 邊界時，Periodic-Reset 才會失準（逐查詢分析）。** 依注入 Episode 的時間表，把 burst／switching 的每個查詢點分成三類：對齊查詢（t = nW，Periodic 涵蓋完整 W）；非對齊且有熱門 Flow 落在 `[t−W, 上次 Reset)`（Periodic 已清掉的那段視窗）；非對齊但沒有。Tie-aware Recall（%），平均 ± SD 為 3 α × 3 Seed 的 run 平均：

   | 情境 | M | 類別（每 run 查詢數） | Periodic-Reset | Naive B=2 | Naive B=8 | Bound B=2 | Bound B=8 |
   |---|---|---|---|---|---|---|---|
   | burst | 400 | 對齊（20） | 99.92 ±0.25 | 99.89 ±0.25 | 96.28 ±5.25 | 99.75 ±0.48 | 96.47 ±3.52 |
   | burst | 400 | 非對齊、熱門 Flow 在 Reset 前（平均 18，各 run 17–19） | **78.46 ±1.32** | 99.35 ±0.94 | 95.83 ±5.71 | 98.83 ±1.70 | 94.30 ±6.66 |
   | burst | 1600 | 對齊（20） | 100.00 ±0.00 | 100.00 ±0.00 | 99.97 ±0.08 | 99.97 ±0.08 | 99.72 ±0.52 |
   | burst | 1600 | 非對齊、熱門 Flow 在 Reset 前（平均 18，各 run 17–19） | **78.46 ±1.32** | 99.88 ±0.25 | 99.88 ±0.20 | 99.78 ±0.36 | 98.67 ±2.02 |
   | switching | 400 | 對齊（20） | 97.64 ±2.67 | 100.00 ±0.00 | 96.94 ±4.52 | 99.47 ±0.64 | 90.64 ±12.24 |
   | switching | 400 | 非對齊、熱門 Flow 在 Reset 前（19） | **80.35 ±2.19** | 100.00 ±0.00 | 97.28 ±4.02 | 99.62 ±0.60 | 90.67 ±12.74 |
   | switching | 1600 | 對齊（20） | 99.67 ±0.50 | 100.00 ±0.00 | 100.00 ±0.00 | 99.89 ±0.22 | 99.50 ±0.60 |
   | switching | 1600 | 非對齊、熱門 Flow 在 Reset 前（19） | **81.70 ±2.11** | 100.00 ±0.00 | 100.00 ±0.00 | 99.94 ±0.12 | 99.65 ±0.54 |

   - Periodic-Reset 的損失幾乎全部集中在「熱門 Flow 有一部分落在上次 Reset 之前」的非對齊查詢：約 78–82%。增加 M 幾乎沒有幫助：burst 在 M=400 與 M=1600 都是 78.46%，switching 只從 80.35% 升到 81.70%（M=1600），M ≥ 6400 為 81.90%。這主要是覆蓋範圍的問題，不是 counter 不夠。
   - 同一批查詢中，Block-based（M/B ≥ 200）維持 98.7–100%。
   - switching 的熱門 Flow 是連續更替的，因此**每一個**非對齊查詢都屬於這一類。burst 在 18/19 個非對齊查詢屬於這一類；剩下「非對齊但沒有熱門 Flow 在 Reset 前」的只有每 run 約 1 個（8 個 run 共 9 個查詢），樣本太少，不作結論。
   - 本表只依 Reset 邊界分類。熱門 Flow 是否跨越 **Block** 邊界，見第 7 節補充 Run（修訂 A4）：沒有發現一致的影響。
   - 來源：`diagnostics/episode_categories_corrected.csv`，由 `scripts/episode_categories.awk` 從正式 run 的逐查詢 Log 與 Episode 時間表計算，各類查詢數與預期一致（對齊 20、非對齊 19）。**更正**：正式 run 內的 `analysis/accuracy/episode_categories.csv` 是用舊分類規則產生的，會把「Episode 在視窗開始前就已開始」的對齊查詢誤歸入「在 Reset 前」一類，使該類的 Periodic Recall 偏高（83.55%）。該檔保留不覆寫，請以更正版為準；`scripts/analyze_accuracy.py` 已改為相同的正確規則。

8. **對照預期 E1–E5（`docs/CHALLENGING_WORKLOADS.md`；2026-12-07 補判定，數字由正式 run 的 `summary_by_config.csv` 重算，3 α 平均）。**
   - **E1 成立。** 非對齊查詢的損失見第 7 點；對齊查詢時，M ≥ 1600 的 Block 與 Periodic 相差 ≤ 0.33 pp。例外是 M=400、B=8（M/B = 50），Block 低 0.7–7.0 pp（Naive 0.7–3.6、Bound-Aware 3.4–7.0；switching 的 Bound-Aware B=8 最多）。
   - **E2 大部分不成立。** 預期 neartie 時「所有方法的 Recall 與集合正確率都下降，認證很少」。實際上 M ≥ 1600 時 Block 的 Recall 為 98.6–100%、集合正確率 76–100%，Bound-Aware 的認證率為 52–80%（static 為 77–98%，較低但不算少見）。符合預期的只有 Periodic（Recall 91.8%、集合正確率 51.6%）、Cumulative（77.2%、2.6%）與 M/B 小的設定（M=400、B=8：67–71%、集合正確率 0）。「Bound-Aware 不一定勝過 Naive」成立（M=400：B=2 −0.4、B=4 +0.9、B=8 +3.9 pp）。
   - **E3 成立。** highcard、M=400 時 B 越大損失越大（相對 Periodic：Naive B=2 −14.1、B=8 −27.7 pp），Bound-Aware 比 Naive 好 +4.1 到 +4.9 pp。
   - **E4 成立。** repeated 時 Cumulative 最差，Recall 只有 24.4–26.1%。
   - **E5 前半不成立。** 預期「W 越大，所有方法的準確率都下降」：switching 的 W sweep 中，Naive B=2 在三種 W 都是 100%，Cumulative 反而隨 W 上升（M=1600：48.1 → 54.3%）；Periodic 從 W=100,000 到 200,000 降約 1 pp，Block 最多只降 0.19 pp（switching、M=400、Bound-Aware B=8）。另外，W = 50,000 時 Q = W，所有查詢都是對齊的，那一欄不能拿來比較 Periodic。
   - **E5 後半部分成立。** switching 週期越短，Periodic 大致越差（0.25W 為 78.2%，1.5W 為 95.4%，M=1600），但不是單調的（見第 5 點）；burst 的差距隨流量比例變大而變大（M=1600、Naive B=2，依比例 0.1／0.3／0.5 平均為 5.0／8.6／9.7 pp），但與長度的關係不是單調的（0.2W 最大，0.05W 與 0.5W 較小），所以「burst 越短，Periodic 損失越多」不成立。

### RQ2：固定 Counter Budget 下，B=2、4、8 的差異

**結論：在本實驗網格中，Block 數越多並不更好；B=2 在 54 個情境×M 格中，有 51 格（Naive）與 54 格（Bound-Aware）是最佳或並列最佳。** 三個例外都是 burst（M=800–3200），Naive B=4 只比 B=2 高 < 0.1 pp。

- **每個 Block 的 Counters（M/B）不足是主要失效原因。** M=400 時 B=8 每個 Block 只有 50 個 counter（k=20），原四種情境的 Recall 掉到 90.6–92.4%（Naive），與 Periodic 的配對差達 −6.8 到 −8.6 pp（3/0/6）；M=800（每塊 100）時約 97%；M/B ≥ 200 時多數情境接近飽和，但 highcard 仍需要更多（M=1600 B=8：90.3%）。
- **為什麼較大的 B 在這裡沒有好處：** B 的實際用途是讓查詢粒度變細（可以每 W/B 查詢一次）並讓過期更細緻。本網格的 Q = 50,000 = W/2，B=2 已經能回答每一個查詢點，所以 B=4/8 只付出 counter 分割的代價，卻沒有用到它們的查詢粒度優勢。**這是網格設計造成的限制，不代表 B=8 永遠沒用**：若需要每 W/8 回答一次，B=2 根本無法在那些時點回答。
- 唯一在 Recall 上看到較細 Block 有幫助的條件：switching 週期 0.25W。M=400 時 Naive B=4（96.2%）高於 B=2（91.6%）；M=1600 時 B=4／B=8（100.0／99.8%）也比 B=2（98.1%）高約 1.7–1.9 pp。可能的原因是熱門 Flow 的壽命短於 B=2 的 Block（0.5W）。這是所有 sweep 中 B=4 或 B=8 比 B=2 高超過 0.1 pp 的僅有三格。另見第 8 節：需要更頻繁查詢時，較大的 B 才有用。

### RQ3：Bound-Aware Merge 的優勢與成本

**結論：Bound-Aware 的準確率優勢只出現在「每個 Block counter 很少、且雜訊 Flow 會累積很大的 error」時（合成流量；真實 Trace 見下段）；在熱門 Flow 頻繁更替（switching、burst）時反而比 Naive 差。它真正的獨特價值是 Certification：被認證的查詢結果 100% 正確。**

**真實 Trace 不支持低 M/B 時的優勢（第 9 節）：** MAWI Trace 是高基數、含大量雜訊 Flow 的流量，但 M/B ≤ 100 時，Bound-Aware 在 6 個設定中都低於 Naive（其中來源位址、M=400、B=4 只低 0.05 pp，近乎平手；非對齊查詢：5-tuple、M=400、B=8 低 11.8 pp；其餘 −0.05 到 −4.0 pp）；M/B = 200 時互有勝負（−1.3 到 +1.1 pp）。這與 switching／burst 中「短命熱門 Flow 不利於 Bound-Aware」的機制一致。因此下面「M/B ≤ 100 時 Bound-Aware 可多 1–5 pp」只適用於合成流量。

Bound-Aware − Naive（同 B，pp，平均 [最小, 最大]）：

| 情境 | 條件 | 結果 |
|---|---|---|
| 原四種情境 | M=400，B=4/8 | **+0.95 到 +2.14**（B=8 static：+2.14 [−0.51, +5.51]） |
| 原四種情境 | M ≥ 1600 | −0.06 到 +0.01（飽和，B=8 在 M=1600 稍差） |
| highcard | M=400 | **+4.13 到 +4.89** |
| highcard | M=1600，B=8 | +2.48 [+0.77, +4.10] |
| switching | M=400，B=8 | **−6.45 [−17.69, −0.64]** |
| switching / burst | 其餘所有 M、B | 平均皆 ≤ 0（0 到 −1.57；個別配對最高 +1.03） |
| neartie | M=400，B=8 | +3.90；M=1600 B=8：−0.47 |

**機制（`merge_error_diagnostic`，以預先產生的同一串流重新計算，非事後調參）：**

- 合併上界 U 對「某些 Block 沒有追蹤到」的 Flow 會加上該 Block 的最小 counter（保守假設它可能藏在那裡）。在 switching/burst 中，剛出現或正在消失的熱門 Flow 只集中在少數 Block，這個保守量讓它們的區間中點被高估。統計上，Bound-Aware 選進的「不該進 Top-k」的 Flow，在 switching 中 649/649 個都是注入的新 ID，其「未追蹤 Block 膨脹量」平均為第 k 名真實次數的 1.31 倍（M=400、B=8），而它們的 Σe ≈ 0。Naive 只加總實際存下的次數，不受影響。
- 在 highcard／static／shift 的低 M 情況下，Naive 選錯的 Flow 主要是累積了大 error 的雜訊 Flow（Σe 約為第 k 名的 1.0–1.9 倍）；Bound-Aware 扣掉 e 後把它們排除，因此較準。
- 換句話說：**區間中點同時會「扣掉 error」（有利）與「加上未追蹤 Block 的保守上界」（不利），哪個效應較大取決於流量是否有短命的熱門 Flow。**

**Certification：**

- 健全性：在全部 44,078 次被認證的查詢中，Tie-aware Top-k 集合 **100% 正確**（`diagnostics/SUPPLEMENTARY_TABLES.md` §1）。被認證查詢的 Recall = 100%；未被認證的查詢 Recall 約 92.7–95.0%，集合完全正確率只有約 48–49%。也就是說，認證旗標確實能把「保證正確」與「可能有錯」的查詢分開。
- 認證率（%）隨 M/B 變化很大：原四種情境 M ≥ 1600、B ≤ 4 時 97.7–99.1%；M=400 B=8 只有 13–17%；highcard M=400 為 0%；neartie 最高 80.1%（第 k 名附近有 40 個頻率幾乎相同的 Flow，在統計上本來就無法嚴格分離）；switching M=1600 為 77–83%。

**查詢成本（實體機 Batch Benchmark，中位數 µs）：**

| M | Naive B=2 / 4 / 8 | Bound B=2 / 4 / 8 | Bound / Naive |
|---|---|---|---|
| 400 | 31.4 / 27.8 / 25.6 | 45.0 / 49.3 / 48.6 | 1.46 / 1.78 / 2.03 |
| 1600 | 133.4 / 116.9 / 104.1 | 200.3 / 209.7 / 208.4 | 1.52 / 1.79 / 2.05 |
| 6400 | 263.9 / 311.5 / 369.7 | 388.2 / 515.7 / 703.9 | 1.50 / 1.67 / 1.90 |

額外成本主要來自區間合併與排名（merge_rank），挑選與認證本身只佔 1.7–39 µs。

### RQ4：Runtime 與 Memory

**主要證據為本次實體機 Batch Benchmark；PR #7 的 Linux VM 數據（ARM64 Colima VM、逐筆計時）只作為原始量測方法的參考，不與本次數值直接比較。**

**Update（batch 計時，ns/packet，平均 15 個條件 [最小, 最大]；正式 run `20261206T170536Z-35a53fc`，重跑的數字見下方「計時模式重跑」）：**

| M | Cumulative | Periodic-Reset | Block B=2 | Block B=4 | Block B=8 |
|---|---|---|---|---|---|
| 400 | 13.5 [7.3, 18.4] | 16.0 [10.8, 20.6] | 15.8 [10.6, 20.0] | 16.1 [10.9, 20.5] | 16.7 [11.0, 21.4] |
| 1600 | 14.2 [9.3, 19.3] | 16.5 [10.9, 21.5] | 15.9 [10.7, 20.1] | 15.9 [10.8, 20.0] | 16.3 [10.9, 20.6] |
| 6400 | 14.1 [6.9, 21.8] | 16.3 [11.0, 23.8] | 16.1 [10.9, 21.9] | 16.2 [11.1, 21.0] | 16.3 [11.1, 20.6] |

- 同 Seed 配對：Block B=4 相對 Periodic-Reset 為 −3.1% 到 +1.1%（各 M 的平均），**Block 的更新成本與 Periodic 相同等級**；兩者都比 Cumulative 慢約 12–26%。同一台機器的第二次 benchmark（見下方「計時模式重跑」）為 +1.0% 到 +5.5%，所以 Block 與 Periodic 之間幾個百分點的差距，大小與方向都不穩定，不應解讀。條件間差異主要來自 α（α=1：17–20 ns；α=2：11–13 ns），與方法無關。
- Naive 與 Bound-Aware 共用同一條 update 路徑（同一個資料結構），因此只量測一次。
- **不要使用準確率實驗 CSV 裡的時間欄位。** `sensitivity/`、`challenging/`、`sweeps/` 的 `update_ms`、`query_ms`、`runtime_ms` 是 `windowed_experiment` 原本的逐筆、交錯計時，而且正式 run 中這些 Job 是 6 個同時在 CPU 0–7 上執行（`--jobs 6`），彼此競爭資源。它們只為了與舊 CSV 欄位相容而保留，效能結論一律以 `benchmark/`（單一行程、固定 CPU 10、依序執行）為準。
- 量測穩定度：同條件 5 輪的變異係數中位數 1.0%；執行順序造成的殘差 < 0.25%；Benchmark 行程全程只在 CPU 10 執行。
- **原逐筆計時方法的偏差（同一台機器、同一 commit 的 binary，正式 run）：** 逐筆 `Clock::now()` 每封包多約 12.1–14.6 ns，使時間膨脹 1.7–2.1 倍；在原 `windowed_experiment`（各方法交錯執行）中，Cumulative 看起來最慢（shift、M=1600：29.9 ns），但獨立重播＋batch 計時時它是最快的（12.9 ns），**方法間的排序被反轉**。因此舊的 update 時間只能作為「含計時器開銷的上限」，不能用來排序方法。
- **計時模式重跑（`20261206T220551Z-8fa1adb`，2026-12-07）：** 正式 run 的逐筆計時模式不執行查詢、batch 模式會執行，所以上面的差值可能混入了「查詢對後續 update 的影響」。修正後（`5243e6e`）兩種模式在相同查詢點執行相同查詢，只差在逐筆計時（3,375／3,375 次重播的 checksum 與 batch 相同）。重跑結果：逐筆計時每封包多 12.0–14.3 ns（1.7–2.1 倍），與原本的 12.1–14.6 ns 幾乎相同；Cumulative 在原本的交錯計時中最慢、batch 計時最快的反轉仍然存在（shift：30.0 對 13.0 ns，原本 29.9 對 12.9 ns）；Block 與 Periodic 相對 Cumulative 慢 12.2–25.9%（原本 12.4–26.2%）。兩次 run 的逐筆計時差值，各設定（M × 方法，15 格）只相差 −0.3 到 +0.3 ns；同期 batch 計時本身在兩次 run 間變動 −0.4 到 +0.5 ns，兩者同一量級（這是跨 run 比較，不是同一 run 內的對照）。所以上面的結論不變：加入查詢後，逐筆計時差值的變化仍在 batch 基準本身的 run 間變動範圍內，沒有觀察到查詢帶來可量測的額外影響（但跨 run 比較無法給出嚴格上限）；12–14 ns 的差值主要來自逐筆計時本身（每筆兩次時鐘讀取，以及隨之而來的累加與迴圈開銷）。兩次 run 之間變化最大的是 Periodic：相對 Cumulative 從 +16.6 到 +19.9% 降為 +12.3 到 +15.0%，Block 幾乎沒變。重跑的平均值（ns，M=400／1600／6400）：Cumulative 13.9／14.5／14.3、Periodic 15.7／16.2／15.9、B=2 16.2／16.2／16.4、B=4 16.6／16.3／16.5、B=8 17.1／16.8／16.6。這次執行時開發 Container 沒有停止，但處於閒置狀態。
- **正式 run 的 benchmark 分析檔中，`query_latency_pooled.csv` 與 `accuracy_latency_tradeoff.csv` 的 Cumulative `certified_rate`（0.62–1.00）不可引用：** 那是 Cumulative 對整段串流的保證，不是對最近 W 筆的認證（`cee3fab` 已改為「不適用」）。本報告的認證數字只來自 Bound-Aware。

**Query（中位數 µs，pooled 全部情境；每個查詢點都在對應的真實狀態上執行一次，3 種 Block 查詢操作的順序輪替並記錄位置）：** M=1600 時 Cumulative 67.8、Periodic 64.1、Naive 104–133、Bound 200–210；M=6400 時 Bound B=8 達 704 µs（P99 1,145 µs）。

以「每個查詢間隔 Q = 50,000 封包」換算（中位數查詢時間 ÷ 50,000 筆 update 時間；這是推導值，**不是** End-to-end Throughput）：M=1600 時 Naive B=8 約為 update 成本的 13%、Bound B=8 約 26%；M=6400 時分別約 45% 與 86%。**查詢越頻繁、M 越大，Bound-Aware 的查詢成本越不可忽略。**

**Memory：**

- 常駐資料結構：每個 counter 約 128 bytes，所有方法在同一 M 下幾乎相同；Block 的額外開銷只有每個 Block 約 120–145 bytes（B=8 在 M=1600 比 Cumulative 多 1,104 bytes，0.5%）。
- Peak RSS 探測：預先產生的 2M 封包串流（8 MB）主導 RSS，各方法的增量只有 0–1.8 MB，低於可分辨的程度，**無法據此比較方法**；合併查詢時的暫存空間（候選集合最多為所有 Block 摘要的聯集，≤ M）未單獨量測。

### RQ5：Periodic-Reset 已經很準，為什麼還需要 Block-based？

| 條件 | 建議 | 依據 |
|---|---|---|
| 只需要在 W 的倍數（Reset 邊界）回答 | **Periodic-Reset 就足夠**，而且在低 M 時通常較好（例外：switching 且 M ≤ 800） | 對齊查詢 291/324 格無 Block 勝出；W=50,000 sweep |
| 分布穩定或只偶爾改變，可接受約 1 pp 的誤差 | Periodic-Reset 足夠 | 原四種情境 +0.6 到 +1.2 pp（飽和） |
| 必須在任意 Block 邊界回答「最近 W 筆」，且熱門 Flow 會在 1 個 W 以內更替（switching、burst、repeated shift） | **Block-based**，M/B ≥ 200 | 所有查詢平均 +7 到 +10 pp，9/9 配對；只看非對齊查詢約 +16 到 +20 pp（第 8 節）；真實 Trace +19 到 +27 pp（5-tuple）、約 +10 pp（來源位址）（第 9 節）；集合正確率 58–61% → 99–100%；熱門 Flow 跨越 Reset 邊界的非對齊查詢中 Periodic 只有 78–82%，Block 98.7–100%（RQ1 第 7 點） |
| 需要比每 W/2 更頻繁地回答（例如每 W/8） | **Block-based，B=8**，M/B ≥ 200 | Naive B=8 在多數情境 8 個相位都 ≥ 99.4%；Periodic 在 φ = 1/8 時只有 63–67%（switching、burst、repeated）（第 8 節） |
| 高基數、低記憶體（大量只出現一次的 Flow） | **避免大 B**；M 不足時 Periodic-Reset 更好 | highcard M=400：−10 到 −28 pp |
| 需要知道「這次結果是否可信」 | **Bound-Aware**（認證的結果 100% 正確） | 44,078 次認證查詢全對；但低 M/B 時認證率很低 |
| 熱門 Flow 頻繁更替、查詢頻繁、只要排名 | **Naive** | switching/burst 中 Naive 較準，且查詢快 1.5–2 倍 |
| 每個 Block counter 很少（M/B ≤ 100）且流量含大量雜訊 Flow | 合成流量中 Bound-Aware 可多 1–5 pp；真實 Trace 上反而較差（RQ3、第 9 節），不建議預設使用 | 原四種情境 M=400、highcard；MAWI Trace 為反例 |

一句話：**Block-based Windowed Space-Saving 的價值不在「更高的整體 Recall」，而在「任何 Block 邊界都能看到完整的最近 W 筆」。** 當熱門 Flow 會在一個 Reset 區間之內出現又消失時，這個差別在所有查詢平均約 7–10 pp，只看非對齊查詢約 16–20 pp（第 8 節），真實 Trace 上為 +19 到 +27 pp（5-tuple）、約 +10 pp（來源位址）（第 9 節）；若查詢只發生在 Reset 邊界，Periodic-Reset 用同樣的記憶體就能做得一樣好甚至更好。

## 4. 統計有效性說明

- 每格為 3 α × 3 Seed；本文只報告平均、SD、範圍與 9 組配對的勝/平/負，不宣稱統計顯著。
- Benchmark 將 Seed 變異（條件間，主要來自 α 與情境）與重複量測變異（同條件 5 輪，CV 中位數 1.0%）分開報告；輪與 Seed 不被當作獨立樣本合併。
- 所有方法在相同串流、相同查詢點、相同 Oracle 下比較；原始 CSV（每次查詢的 log 已 gzip）完整保留。
- 原四種情境在 M ≥ 1600 存在 Accuracy Saturation，已在 RQ1 明確標示。

## 5. 限制

1. 主網格與 Sweep 的流量皆為合成資料（Zipf 背景 + 注入 Flow），結果不能直接推論到真實網路 Trace。第 9 節補上一段真實 Trace（MAWI，約 18 秒的流量），但只有一條鏈路、一個時段。
2. 視窗以封包數計，不是時間視窗。
3. 主網格的查詢間隔 Q = W/2，非對齊查詢都在 φ = 1/2；第 8 節（修訂 A6）補測了 φ = 1/8 … 7/8 與 B=4/8 的細粒度查詢。RQ2 的「B=2 最佳」只適用於 Q = W/2 的查詢網格。
4. Block 方法只能在 Block 邊界查詢；Periodic-Reset 在相同查詢點評估，並分開報告對齊／非對齊。
5. 偵測延遲以 Q 取樣，解析度不足。
6. 效能只在一台實體機、`powersave` governor、turbo 開啟下量測；未改 Host 設定。開發 Container 在 Benchmark 期間處於閒置狀態但仍在執行。
7. 沒有實作 FSW、Memento、Floating Top-k 或 Expiration Filter，它們只作為相關研究，不是已比較的 Baseline。
8. Peak RSS 探測解析度不足以區分方法；合併暫存記憶體未單獨量測。
9. 相關文獻只核對了書目資料與摘要，沒有逐篇閱讀全文核對每項主張（`docs/RELATED_WORK.md`）。
10. `repeated` 的切換時點固定從封包 0 開始，與 Reset 網格的相位由切換間隔決定；沒有測試隨機相位（見第 7 節）。

## 6. 與既有結果的關係

- `results/periodic/`、`results/sensitivity/`、`results/windowed/` 為歷史結果，未覆寫；本次在相同參數下重現了它們的主要數值（第 3 節 RQ1 第 2 點）。舊 sensitivity 沒有 Periodic-Reset 的六種 M，本次補齊為 1,728 列。
- `results/linux/2026-12-01/`（PR #7）為 ARM64 Linux VM、逐筆計時、交錯執行的結果，保留作為原始方法的參考；本次在同一台實體機上重跑同一個 instrumented 方法（`benchmark/instrumented/`），可以和新的 batch 方法直接對照，但不與 VM 的數值直接比較。

## 7. 補充 Run（2026-12-07，修訂 A3、A4）

Run：`20261206T200959Z-6f58681`（同一台主機、同一套 Container 設定，`--stages verify,supplementary`）。26 項隔離檢查（accuracy、benchmark 兩種 Container 各 13 項）與 2 項限制實測，共 28 項 PASS；`make test` 通過；`MANIFEST.sha256` 驗證通過。正式 Run 只以唯讀方式讀取。這次的 binary 已包含 `d6f2d93` 補回的零次數候選下界檢查。

**一致性檢查。**
- epoch 1.3·W 重現正式 Run 的 `repeated` 結果：M=400 與 M=1600 各 72 列，非計時欄位 IDENTICAL；`bound_violations` 全部為 0。
- 修正後的 `analyze_accuracy.py` 在正式 Run 上產生的 Episode 分類，與 awk 版更正表一致（240 列，最大差異 0.00005 pp）。

### A3：切換間隔（`repeated`，非對齊查詢的 Tie-aware Recall，%，M=1600，3 α × 3 Seed）

| 切換間隔 | Periodic-Reset | Naive B=2 | 差異 Naive B=2 − Periodic（pp，9 個配對） | Cumulative |
|---|---|---|---|---|
| 0.25 W | 50.12 ±0.23 | 99.82 ±0.29 | +49.7（9/9 勝） | 21.1 |
| 0.5 W | 50.12 ±0.33 | 99.94 ±0.12 | +49.8（9/9） | 17.4 |
| 0.75 W | 66.87 ±0.69 | 99.59 ±0.63 | +32.7（9/9） | 19.8 |
| 1.0 W | 50.09 ±0.23 | 99.74 ±0.53 | +49.6（9/9） | 24.5 |
| 1.3 W（主網格） | 81.17 ±0.30 | 99.91 ±0.13 | +18.7（9/9） | 23.9 |
| 2.0 W | 75.23 ±0.53 | 100.00 ±0.00 | +24.8（9/9） | 30.1 |

- **預期 E6 的三個子預期：**「間隔越短差距越大」**不成立**；「Cumulative 在每種間隔都變差」成立；「2.0 W 時差距縮小」只有部分成立（比 ≤ 1.0 W 小，但比 1.3 W 大）。差距不是「間隔越短越大」，而是隨間隔非單調變化：0.25、0.5、1.0 W 約 50 pp，0.75 W 為 33 pp，1.3 W 最小（19 pp），2.0 W 又回到 25 pp。全部 12 種 Block 設定（Naive／Bound-Aware × B × M）都呈現同樣的模式。M=400 的 Periodic 數值幾乎相同（50.1、50.1、66.5、50.1、80.7、75.2），所以這不是 counter 不夠。
- **與 RQ1 第 7 點的機制一致。** 非對齊查詢在 t = (n+½)W，Periodic 只看得到後半個視窗。決定損失的，是視窗前半段（Periodic 已清掉的部分）有沒有發生切換、切換後兩種映射各佔多少：
  - 0.25、0.5、1.0 W 時，每個非對齊查詢的視窗都被切換平分成封包數相同的兩部分，Periodic 只看到其中一半。兩種映射的權重相同，會平分 Top-k 名額，所以約 50%，而且與 α 無關。
  - 2.0 W 時，19 個非對齊查詢中，10 個的視窗內沒有切換，9 個剛好在 Reset 點切換（約 50%）。期望值約 76%，實測 75.23% 略低，因為沒有切換的查詢也只看到半個視窗，有抽樣誤差，達不到 100%。
  - 0.75 W 時，切換點相對 Reset 形成固定的 3 個查詢循環（Periodic 可見比例 0.75、0.75、0.5），平均約 2/3，與實測 66.9% 相符；1.3 W 介於其間。
  - 獨立審查用「各映射權重 × Zipf 機率」的期望值模型重算，得到 50.0、50.0、66.8、50.0、81.6、76.3%，實測為 50.1、50.1、66.9、50.1、81.2、75.2%。
  因此，影響差距的是切換點相對 Reset 的**相位**，而不只是間隔長度。本 generator 的切換固定從封包 0 開始，相位完全由間隔決定；隨機相位的情況沒有測試（第 5 節限制 10）。
- 預期中「Cumulative 在每種間隔都變差」成立：非對齊 Recall 只有 17–31%。
- 對齊查詢時，Periodic 在所有間隔都是 99.7–100%（M=1600；M=400 為 98.3–100%），與 Block 相近。
- 低 M/B 仍然是 Block 的弱點：M=400、B=8（M/B=50）時，Naive 的非對齊 Recall 為 92–99%，跨 run 的 SD 達 1.5–9.6 pp；不過 6 種間隔下仍以 8/9 或 9/9 的配對勝過 Periodic。
- 來源：`20261206T200959Z-6f58681/analysis/shift_interval/`。

### A4：Burst 是否跨越 Block 邊界

規則：任一類別「平均每個 run」少於 5 個查詢的格子不解讀。排除的格子例如：主網格 B=8（只有 1 個查詢屬於「各 burst 都在一個 Block 內」）、長度 0.05 W 時 B=2 的「跨 Block」、長度 0.1 W 時 B=8 的「在一個 Block 內」；另外有些格子根本沒有比較組（例如 0.1 W 的 B=2、0.2 W 的 B=8、0.5 W 的 B=4／8），完整清單見 `block_boundary_summary.csv`。

**揭露：** 這條 5 個查詢的門檻是在補充 Run 之前加進 A4 的，但 A4 只使用正式 Run 已有的 Log，而在訂門檻之前，獨立審查已經看過其中部分 A4 數字（例如只有 1 個查詢、差異 +19 pp 的格子）。因此這條門檻不能算是在看資料之前訂的。若改用更嚴格的「任一 run 少於 5」，主網格剩 12 格、sweep 剩 64 格（62 格在 ±2 pp 內，2 格低於 −2 pp），結論不變。

| 範圍 | 可解讀格數 | 差異：跨 Block − 在一個 Block 內（同一 run，pp） |
|---|---|---|
| 主網格 burst，M = 400–10000，B = 2、4 | 24 | 平均 −0.05 到 +1.58；全部在 ±2 pp 內 |
| burst_shape sweep（4 長度 × 3 比例 × M 400／1600 × B × 2 種 merge） | 72 | 70 格在 ±2 pp 內；2 格低於 −2 pp（M=400，SD 3.6–8.0，範圍跨過 0）；M=1600 時最大 \|差異\| = 1.08 pp |

- **預期 E7：**「M/B 小時跨 Block 較差」**不成立**：沒有一致較低的 Recall，差異的正負號不一致，而且被 run 之間的變異蓋過。「M/B 大時沒有差異」與資料相符（M=1600 時最大 1.08 pp）。
- **檢定力很低：** 可解讀格中，最小的 M/B 只有 50 和 100，跨 run 的 SD 最高約 8 pp，9 個不獨立的配對無法偵測幾個 pp 的差異。
- 類別是觀察性的，與 burst 在視窗中的位置（年齡）混雜，所以「沒有差異」也只是沒有觀察到關聯，不代表已證明沒有影響。
- 來源：`20261206T200959Z-6f58681/analysis/block_boundary/`（`block_boundary_summary.csv`、`block_boundary_paired_diff.csv`）。

## 8. 查詢相位（2026-12-07，修訂 A6）

Run：`20261206T203354Z-838f8f5`（`--stages verify,phase`）。26 + 2 項隔離與限制檢查 PASS，`make test` 通過，`MANIFEST.sha256` 驗證通過。B = 2、4、8 各執行一次，查詢間隔 Q = W/B；9 種情境、M = 400／1600、3 α × 3 Seed，參數與正式 Run 相同。φ = (t mod W)/W 是查詢點距離上次 Reset 經過的視窗比例。

**一致性檢查：PASS**
- W/2 倍數的查詢點上，75,816 筆逐查詢結果與正式 Run 完全相同，沒有缺漏。
- Periodic／Cumulative 在三次執行共同的 24,948 個查詢點上全部一致。
- `bound_violations` = 0。

### Periodic-Reset 的 Recall 隨相位變化（%，M=1600；φ = 0 為對齊查詢）

| 情境 | φ=0 | 1/8 | 2/8 | 3/8 | 4/8 | 5/8 | 6/8 | 7/8 | Naive B=8（8 個相位） |
|---|---|---|---|---|---|---|---|---|---|
| switching | 99.7 | 63.4 | 72.0 | 81.1 | 81.7 | 84.0 | 90.3 | 98.2 | 99.9–100.0 |
| burst | 100.0 | 65.8 | 71.7 | 76.3 | 79.4 | 83.9 | 89.3 | 94.5 | 99.9–100.0 |
| repeated | 99.9 | 67.0 | 72.8 | 76.7 | 81.2 | 85.4 | 89.5 | 95.1 | 99.5–99.8 |
| neartie | 100.0 | 74.6 | 77.1 | 80.5 | 83.1 | 85.7 | 88.8 | 92.7 | 98.9–99.4 |
| static | 100.0 | 96.0 | 97.5 | 98.3 | 98.4 | 98.9 | 99.2 | 99.4 | 99.8–100.0 |
| highcard | 100.0 | 94.6 | 96.2 | 97.4 | 97.8 | 98.2 | 98.6 | 99.2 | 90.0–90.5 |

M=400 時 Periodic 的數值與 M=1600 相近：多數情境差距 ≤ 1 pp，switching 最多 2.0 pp，highcard 最多 4.0 pp。shift、gradual、overlap 與 static 相近（φ=1/8 時 93.8–95.4%）。

### Block − Periodic 差異（pp，Naive B=8，M=1600，9 個配對）

| 情境 | φ=1/8 | φ=1/2 | φ=7/8 | 非對齊 7 個相位平均 | 相位平均（含 φ=0，主要效果量） |
|---|---|---|---|---|---|
| switching | +36.6 | +18.3 | +1.8 | +18.5 | +16.2 ±1.6（9/9） |
| burst | +34.1 | +20.5 | +5.5 | +19.8 | +17.3 ±1.1（9/9） |
| repeated | +32.6 | +18.5 | +4.6 | +18.6 | +16.2 ±0.3（9/9） |
| neartie | +24.6 | +16.1 | +6.7 | +15.9 | +13.8 ±3.7（9/9） |
| static | +3.9 | +1.5 | +0.5 | +1.7 | +1.4 ±0.2（9/9） |
| highcard | −4.1 | −7.6 | −8.7 | −7.1 | −7.4 ±2.0（0/9） |

### 對照預期 E9

- **(a) 成立。** 每一種情境中，Periodic 在 φ = 1/8 時最低，並隨 φ 上升到 7/8（相鄰相位間偶有 ≤ 0.6 pp 的小起伏）。在 switching、burst、repeated 上升最陡（約 63–67% → 95–98%），原本四種情境則很平緩（94–96% → 99%）。neartie 沒有列在預期中，但也很陡（75% → 93%）。
- **(b) 成立。** Block 的 Recall 幾乎不隨相位改變：同一設定下，8 個相位之間最多相差 1.0 pp（M=1600）、2.4 pp（M=400）。M=400、B=8（M/B = 50）時仍維持 RQ2 已知的低水準，例如 neartie 66–67%、static 90.5%。
- **(c) 不成立。** 原本預期相位平均的差距會大於 φ = 1/2 的差距，但實際是較小：例如 switching 的相位平均是 +16.2 pp，φ = 1/2 時是 +18.3 pp。原因：7 個非對齊相位的平均差距幾乎等於 φ = 1/2 的值（+18.5 對 +18.3）；而預先登記的相位平均包含 φ = 0，此時差距接近 0。因此只要非對齊相位的平均沒有明顯大於 φ = 1/2，(c) 就不會成立；預期的文字沒有討論這一點。以上描述只適用於 switching、burst、repeated、neartie（非對齊平均／φ = 1/2 的比值為 0.97–1.02）。原本四種情境中，shift、gradual、overlap 在 B=8（M=1600）時的相位平均略大於 φ = 1/2（例如 shift +2.3 對 +1.6 pp），static 則略小（Naive +1.45 對 +1.52、Bound-Aware +1.35 對 +1.46 pp），但 A6 把這些情境歸為穩定情境，而且相位平均只比 φ = 1/2 高 0.05–0.76 pp（Block − Periodic 的差距本身也只有 1.4–2.5 pp）。Periodic 的 Recall 隨 φ 單調上升，但不是線性：switching 在 3/8 到 5/8 之間只上升 0.6 與 2.3 pp，其他相鄰相位為 6–9 pp。
- **(d) 成立。** highcard 在 M=400 時，Block 在每個相位都輸給 Periodic：Naive B=2 為 −14.1 pp、B=8 為 −26.9 pp（8 個相位的平均；主網格 Q = W/2 的 −27.7 pp 見 RQ1 第 8 點 E3）（Bound-Aware 為 −10.0／−22.1 pp），9/9 配對都輸。M=1600 的 B=8 也輸（Naive −7.4 pp、Bound-Aware −4.9 pp，0/9 勝）。

### 對主要結果的意義

- 主網格只在 φ = 1/2 量非對齊查詢，這點**沒有誇大** Block 的優勢：φ = 1/2 的差距大約等於所有非對齊相位的平均。
- 但單一查詢點的差距差異很大：從 φ = 1/8 的 +33 到 +37 pp，到 φ = 7/8 的 +2 到 +6 pp（switching、burst、repeated）。查詢越接近上次 Reset，Periodic 的損失越大。
- **細粒度查詢：** B=8 每 W/8 就能回答一次查詢，B=2 只能每 W/2 回答一次。M=1600（M/B = 200）時，Naive B=8 在 switching、burst、repeated 與原本四種情境的 8 個相位都維持 99.4% 以上（最低是 repeated 的 99.47%）（Bound-Aware B=8 為 98.7–99.9%）；neartie 為 98.9–99.4%（Bound-Aware 98.4–98.9%）；highcard 只有約 90%（Bound-Aware 約 93%）。所以如果需要更頻繁地查詢，B=8 在多數情境可行；但 M/B 太小（M=400）或高基數流量時會失準。
- 來源：`20261206T203354Z-838f8f5/analysis/phase/`（`phase_recall.csv`、`phase_diff.csv`、`phase_effect.csv`、`consistency.txt`）。

## 9. 真實網路 Trace（2026-12-07，修訂 A5）

Run：`20261206T204548Z-dfa2144`（`--stages verify,trace`）。26 + 2 項檢查 PASS；Trace 的 SHA-256 與 `docs/REAL_TRACE.md` 附錄相符；`make test` 通過；`MANIFEST.sha256` 驗證通過。轉換後的 Flow ID 串流只存在 Container 的 `/work`，沒有寫進結果或 Repository。

**資料：** MAWI samplepoint-F，2026-12-06 14:00 的 Trace 開頭，5 段連續片段，每段 2,000,000 個 IP 封包。每段約 3.2–3.8 秒，5 段共約 18 秒；W = 100,000 封包，約 0.2 秒。每段被略過的封包（全部是非 IP）有 1,515–2,079 個。

| Flow Key | 每段不同 Flow 數 | Top-20 佔封包比例 |
|---|---|---|
| 5-tuple | 384,863–483,978 | 25.4–33.7% |
| 來源位址 | 51,416–58,845 | 51.8–59.0% |

參數與主網格相同（W、k、Q = W/2、M = 400–10000、B = 2/4/8、`--validate`）。共 60 個 run，`bound_violations` = 0；3,730 次認證查詢都在 `--validate` 下正確。

### Tie-aware Recall（%，5 段平均 ± SD）

| Key | M | Periodic 對齊 | Periodic 非對齊 | Naive B=2 非對齊 | Naive B=8 非對齊 | Cumulative |
|---|---|---|---|---|---|---|
| 5-tuple | 400 | 94.8 | 72.9 ±4.1 | 92.2 ±1.8 | 82.5 ±1.3 | 68.3 |
| 5-tuple | 1600 | 99.2 | 72.9 ±4.0 | 98.2 ±0.5 | 95.8 ±1.2 | 68.4 |
| 5-tuple | 10000 | 100.0 | 73.1 ±4.0 | 99.9 ±0.1 | 99.6 ±0.3 | 68.4 |
| 來源位址 | 400 | 99.8 | 89.1 ±2.3 | 99.2 ±0.4 | 94.9 ±1.0 | 83.9 |
| 來源位址 | 1600 | 100.0 | 89.2 ±2.2 | 99.9 ±0.1 | 99.5 ±0.3 | 83.9 |

### Block − Periodic 差異（非對齊查詢，pp，同片段配對，5 段）

| Key | Naive B=2（M/B = 200–5000） | Naive B=8，M/B ≥ 200 | M=400、B=8（M/B = 50） |
|---|---|---|---|
| 5-tuple | +19.3 到 +26.9（每格 5/5 勝） | +22.9 到 +26.6（5/5） | Naive +9.6（5/5），Bound-Aware −2.2（2/5） |
| 來源位址 | +10.1 到 +10.7（5/5） | +10.3 到 +10.7（5/5） | Naive +5.8（5/5），Bound-Aware +1.8（4/5） |

對齊查詢時，Block 比 Periodic 略低：M/B ≥ 200 時為 0 到 −4.4 pp；M/B = 50 時明顯較低，例如 5-tuple、Bound-Aware B=8 為 −23.2 pp。這是因為對齊時 Periodic 用全部 M 個 counter 看完整的 W，而 Block 每個區塊只有 M/B 個。

### 對照預期 E8

- **「非對齊時 Block ≥ Periodic（M/B ≥ 200）」成立。** 兩種 Key、所有 M/B ≥ 200 的格子都是 5/5 勝。
- **「差距會比 switching／burst 小」：5-tuple 不成立，來源位址成立。** 在相同的 M（400／1600）下，5-tuple 的差距（+19.3 到 +25.9 pp）與 switching／burst 在 φ = 1/2 的差距（+18.0 到 +20.5 pp，第 8 節）相當，甚至更大；M 更大時可達 +27 pp。來源位址只有 +10 pp。在 0.2 秒的視窗裡，5-tuple 的熱門 Flow 變化很快：Periodic 只看得到半個視窗時，Recall 只有 73%，而且增加 M 也沒有改善（M = 400 到 10000 都是 72.9–73.1%）。
- **「對齊時兩者相近」大致成立**，但 Block 會略低（見上方）。
- **「來源位址較偏斜，所有方法的 Recall 都較高、差異較小」成立**（差異較小：36 格中有 35 格；例外是 M=400、Bound-Aware B=8，+1.8 對 −2.2 pp）。

### 解讀與限制

- 這是本專案中不靠人工注入 Episode 的證據，顯示 Block-based 在非對齊查詢的優勢在真實流量上也存在。可能的原因是真實流量的熱門 Flow 在 0.2 秒的視窗內就會更替，但本 Trace 沒有 Episode 時間表，無法直接驗證這個機制。
- 只有一條鏈路、一個時段的 18 秒；5 段是同一次擷取的連續片段，不是獨立樣本，所以只報告 5/5 這類描述性結果，不做顯著性推論。
- 視窗以封包數計，W 約 0.2 秒；結果不能推論到以秒或分鐘為單位的時間視窗。
- 沒有注入 Episode，所以無法做 Reset 或 Block 邊界的機制分析。
- 揭露：預先登記（`docs/REAL_TRACE.md`）在任何 Trace 內容被讀取之前就已提交。實作期間看過三次 Trace 輸出，時間與內容見 `docs/REAL_TRACE_IMPLEMENTATION.md`：(1) 第一版實作文件提交前，看過第 1 段的轉換統計；(2) 分析腳本與 trace stage 提交前約 30 秒，看過前 400,000 個封包在小參數下的 quick Recall 表與差異表；(3) 所有程式提交後，看過第 1 段在 M=1600、正式參數下的結果。轉換規則、方法與分析規則都沒有因此改變。
- 來源：`20261206T204548Z-dfa2144/analysis/trace/`（`TRACE_RESULTS.md`、`trace_recall.csv`、`trace_paired.csv`、`trace_segments.csv`、`trace_validation.csv`）。
