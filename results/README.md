# 研究資料與圖表對照

從根目錄執行 `make plots` 或 `make analysis`，無需 PCAP。`results/` 是引用來源。所有新執行結果均在 `outputs/`，不會回寫封存。

| 定位 | 來源 | 重建位置 |
|---|---|---|
| Part 1 正式比較 | [42 列 CSV](figure6_comparison.csv)、[原設定](configuration.json) | `outputs/plots/figure6/`，報告圖 5-1 |
| Part 2 正式掃描 | [147 列 CSV](sensitivity/ss_sweep.csv)、[原設定](sensitivity/configuration.json) 中的 `figure6_ss` | `outputs/plots/sensitivity/`，圖 5-2 |
| Part 3 正式量測與補充分析 | [唯一正式 run](native-container/README.md)，含主網格、sweep、A3–A6、逐查詢紀錄及 batch 重播 | `outputs/analysis/accuracy/plots/` 圖 5-3 至 5-14，`outputs/analysis/benchmark/plots/` 圖 5-15 至 5-20 |
| 手算驗證 | [案例與期望值](validation/WALKTHROUGH_ZH.md)、[逐項界限](validation/window_bounds.csv) | `make windowed-walkthrough` 寫入 `outputs/validation/` |
| Historical results | [Linux VM 序列重跑](linux/2026-12-01/RESULTS_ZH.md) | [歷史計時統計](../benchmarks/linux/README.md)，僅供方法比較 |

Part 1 歷史原始 CSV 尚無平手欄位。新程式會額外輸出這些欄位。兩個 JSON 描述當時環境，Part 2 JSON 中的舊七方法視窗設定只供追溯。正式視窗設定取自 Part 3 的 `accuracy_parameters.txt`。歷史計時不可當成另一台主機的比較基準。

## 報告用統計圖

`outputs/plots/` 的新版圖以相同原始資料重畫，版面與原封存圖可能不同。`windowed_recall_*` 同時畫出全部、重設邊界與兩次重設中點。`highcard_granularity_*` 比較總預算及區塊數。`merge_certification_*` 顯示同一串流 Bound-Aware 減 Naive 的百分點差，以及成員認證率。三組檔名尾碼是 α。`mawi.png` 比較同一鏈路的五個連續片段。`update_*` 與 `query_cdf_*` 尾碼是 M。`memory.png` 以 Periodic 為分母，原始位元組數見 `persistent_bytes.csv`。

原報告存檔中部分圖、表以跨 α 或情境的平均顯示趨勢，跨條件的 SD 只描述離散程度。需呈現固定設定的抽樣變異時使用新版圖。CDF 的觀測單位是查詢，5 個情境 × 3 α × 3 seeds × 5 輪 × 39 查詢，同一串流重播的觀測相關。

## Seed 與資料完整性

舊分析 `analysis/accuracy/runs.csv` 的混合整數欄位在合併時轉為浮點。8,496 列中 7,968 列的 seed 不能精確還原，63 個原始值縮成 59 個。比對原始 CSV 發現，每個舊配對鍵仍只對應一個原始 seed。改以字串保留 uint64 並加入 seed 及查詢間隔後，2,832 列設定摘要、三組配對統計及 episode 分類的數值均與舊表一致。需要精確 seed 時請讀 `raw.tar.gz` 內的原始 CSV 或 `make analysis` 產生的 `outputs/analysis/accuracy/runs.csv`。封存內的路徑、主機紀錄、表格和原始 manifest 均保留當時內容。

`make regression` 按原始順序比較 Figure 6、固定預算掃描及三組視窗實驗的共同確定性欄位。只略過 update、query、runtime 與 allocator live delta。欲檢查完整性可執行 `make verify-results`。
