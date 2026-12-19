# Block-based Windowed Space-Saving for Recent Top-k Flow Monitoring

國立陽明交通大學「軟體定義網路及網路功能虛擬化（SDNFV）」期末專題

當熱門 Flow 更替，累積排名容易留下過去的熱點。定期清空又會在兩次重設之間遺失部分近期流量。我們重現 Space-Saving 的部分比較實驗，再測試一項修改：固定總計數器數量，分塊保留最近的封包摘要，查詢時合併。實測顯示，完整覆蓋近期視窗有助於追蹤快速切換的熱門 Flow，但高基數與低預算同時出現時，切得太細反而會損失準確度。

## 快速驗證

從一般完整 clone 的根目錄執行。以下流程使用 Linux、GNU Make、支援 C++17 的 g++、Bash、awk、diff、gzip 及 Python 3.10 以上。編譯與 `make test` 不需要 Python 分析套件。繪圖及分析使用 [NumPy、pandas、Matplotlib](requirements.txt)。無需 Docker 或 MAWI。

```sh
git clone https://github.com/hojinpongcs09-lab/space-saving-reproduction.git
cd space-saving-reproduction
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
make -j4
make test
make test-analysis
make smoke
```

`make test` 執行單元測試、隨機性質測試、手算驗證、trace 輸入與 benchmark 一致性檢查。`make smoke` 在 `outputs/smoke/` 產生 Figure 6 小型圖表、九情境視窗 CSV 與兩輪 benchmark。這些小樣本僅用於驗證流程。`make clean` 只清除 `build/`。

## 不重跑實驗，從正式結果重畫

```sh
make verify-results
make plots
make analysis
```

- `verify-results` 在暫存目錄解開[正式 run](results/native-container/README.md)，驗證壓縮檔及 867 筆 SHA-256，從逐查詢紀錄重算主要比較與認證正確性。
- `plots` 產生 `outputs/plots/` 內 19 張高解析 PNG，包括 Figure 6、預算敏感度、視窗覆蓋、高基數與分塊、合併差異、認證、MAWI、更新、查詢 CDF 和常駐記憶體。合成資料逐 α 畫三個 seed 的平均 ± 樣本標準差。更新先在同一 seed 內平均五輪，CDF 合併所有正式查詢，常駐空間由資料結構計算。
- `analysis` 重建 `outputs/analysis/` 下七組明細與報告中的補充圖。原始封存僅供讀取，詳見[資料來源和圖表對照](results/README.md)。兩者都無需下載 PCAP。

## 重跑量測

| 根目錄指令 | 範圍 | 本機輸出 |
|---|---|---|
| `make reproduce` | Figure 6，7 個 α × 3 seeds × 2 方法 | `outputs/figure6/` |
| `make sensitivity` | 同樣串流，6 種固定預算及 α 政策 | `outputs/sensitivity/` |
| `make windowed` | 原四情境與五個挑戰情境 M=1,600，另跑 highcard M=400 | `outputs/windowed/` |
| `make regression` | 重跑以上三項，逐列比對正式資料，排除計時與 allocator 差異 | 共 909 列 |
| `make windowed-walkthrough` | [兩個手算案例](examples/windowed_validation/README.md) | `outputs/validation/` |

- `make reproduce` 與 `make sensitivity` 各自產生原始 CSV、`summary_by_alpha.csv`、`configuration.json` 和 PNG，分別存入 `outputs/figure6/` 與 `outputs/sensitivity/`。
- `make windowed` 包含 `make periodic-comparison`、`make challenging`、`make highcard`，也可分別執行。每個目標在 `outputs/windowed/` 產生實驗 CSV（`<目標名>.csv`）與逐查詢 CSV（`<目標名>.queries.csv`）。

一般桌機預留數分鐘。時間與記憶體配置受平台、編譯器及系統負載影響。正式設定用 GNU libstdc++，其他標準函式庫的亂數分布實作可能不同。

### 完整 Part 3 與實體機 Benchmark

另需 Linux Docker Engine、cgroup v2 及完整 Git 歷史。可從包含本版腳本的乾淨分支或 detached HEAD 操作。第一次建置需要網路。原機七階段約 15 分鐘。下列命令是獨立選項，輸出各自存入 `outputs/native-container/<UTC 日期>/<run-id>/`。

```sh
container/run_experiments.sh --quick
container/run_experiments.sh --stages verify,accuracy,benchmark,supplementary,phase,analysis
container/run_experiments.sh --stages verify,benchmark,analysis
```

第二行涵蓋六預算主網格、因素掃描、A3 切換間隔、A4 區塊邊界及 A6 查詢相位。第三行單獨跑完整 Batch Benchmark。預設依主機 affinity 配置，可用 `--jobs 1` 降低負載。原機設定加 `--profile original`，硬體需求與隔離見[操作手冊](container/README.md)。比對時使用相同情境、α、seed、M、B、W 與查詢間隔的摘要。更新與查詢時間以同機 batch 重播為準。

選用 A5 時，依 [MAWI 來源與條件](docs/REAL_TRACE.md)取得 [MAWI samplepoint-F](http://mawi.nezu.wide.ad.jp/mawi/samplepoint-F/2026/202612061400.pcap.gz) 的 `202612061400.pcap.gz`（約 10 GB），放入 `data/mawi/samplepoint-F/2026-12-06/`。執行下列命令會核對雜湊，再以 [pcap_to_ids](docs/REAL_TRACE_IMPLEMENTATION.md) 轉換 5-tuple 與來源位址。ID 串流僅存在容器暫存空間。

```sh
container/run_experiments.sh --stages verify,accuracy,benchmark,supplementary,phase,trace,analysis
```

## 研究設計

**原論文**　Ahmed Metwally、Divyakant Agrawal、Amr El Abbadi，[*Efficient Computation of Frequent and Top-k Elements in Data Streams*](https://doi.org/10.1007/978-3-540-30570-5_27)，ICDT 2005，398–412。

1. **Figure 6 部分重現**。比較 Space-Saving、CountSketch 的 Precision、Recall、Runtime 與 Memory。沿用 Top-100、千萬筆 Zipf 串流與 α=0–3，未實作 Probabilistic-InPlace。字母表 10,000、Vose alias IID、seed、7×8192 sketch 都是本專案選擇。δ=0.01 僅記錄目標，未驗證失敗率。兩者空間不等，重現範圍限於機制與趨勢。
2. **Counter Budget Sensitivity**。用固定 M=500 到 10,000 對照 α 政策。[UCSB 技術報告](https://www.cs.ucsb.edu/research/tech-reports/2005-23) Theorem 7 的理想 Zipf 條件無法保證有限 IID 樣本。α<1 退回全字母表，α≥1 的配置上限也是字母表大小。詳見[設定與指標](docs/SENSITIVITY_PROTOCOL.md)。
3. **近期 Top-k**。假設分塊可改善兩次重設之間的 Recall，但每塊 M/B 變少可能增加替換誤差。固定 N=2,000,000、W=100,000、k=20、Q=50,000，以 [Exact Sliding Window](include/exact_sliding_window.hpp) 逐筆維護最近 W 筆的精確頻率。相同資料與 39 個查詢點比較四個方法家族。

| 方法 | 更新與查詢 |
|---|---|
| Cumulative | 單一摘要保留全部歷史 |
| Periodic-Reset | 每 W 筆先查詢，下一筆才重設。中途查詢僅涵蓋當期 |
| Naive Block Merge | B=2、4、8 份摘要，直接加總出現的估計次數 |
| Bound-Aware Block Merge | 相同更新路徑，合併上下界後以中點排名，可認證成員與順序 |

[方法與界限](docs/WINDOWED_METHOD.md) · [九種負載與實驗設計](docs/CHALLENGING_WORKLOADS.md) · [Correctness audit](docs/CORRECTNESS_AUDIT.md) · [計時方法](docs/BENCHMARK_METHODOLOGY.md)

## 正式結果與限制

Figure 6 的 Space-Saving 在此設定下七個 α 的 Recall 均為 100%，CountSketch 在 α=0 為 10.33%，α≥1.5 為 100%。Space-Saving 的執行時間較短，常駐記憶體到測試點 α≥2 才低於 CountSketch。α=0、M=1,000 固定預算的 Tie-aware Recall 僅 1.67%，顯示全字母表配置的重要性。

以下為 Tie-aware Recall。合成結果等權平均 α=1、1.5、2 各三個 seed。MAWI 則平均同一鏈路的五個連續片段。

| 負載 | Cumulative | Periodic | Naive B=2 | Bound-Aware B=2 |
|---|---:|---:|---:|---:|
| Switching，M=1,600 | 49.72% | 90.91% | 100.00% | 99.91% |
| Highcard，M=400 | 94.90% | 95.24% | 81.14% | 85.27% |
| MAWI 5-tuple，M=1,600，非重設邊界 | 68.11% | 72.89% | 98.21% | 98.79% |

MAWI 此設定 Naive 高出 Periodic **25.32 個百分點**。Highcard、M=400 再切成八塊，Naive 降至 67.55%。主網格 56,862 次 Bound-Aware 查詢中 44,078 次通過成員認證（77.52%），MAWI 通過 3,730 次，皆未見錯誤認證。未認證表示界限不足以證明答案，仍可能答對。

[正式實體機結果](results/native-container/RESULTS_ZH.md)來自 i7-12700KF、Ubuntu 24.04、Debian 容器、g++ 12.2、單執行緒固定 CPU 10。M=1,600、B=2 時 Naive 與 Bound-Aware 查詢中位數為 130.171 與 196.611 µs，兩個中位數之比 1.51×，逐查詢配對倍率的中位數 1.54×。Block8 比 Periodic 多 1,104 B，在 M=1,600 約 0.54%，M=400 約 2.15%。

可能的部署由 Data Plane 擷取 Flow Key、更新和輪替摘要，Control Plane 取得摘要、合併、排名與認證。更頻繁查詢會增加計算、傳輸與同步負擔。目前僅量測 CPU 軟體原型，查詢限完整區塊邊界。單一短 trace 無法代表其他網路，尚未驗證 P4、交換器線速或控制器部署。

## 專案導覽與分工

- `include/`、`src/` 為 C++ 實作，`tests/`、`examples/` 提供測試與手算資料，`scripts/`、`container/` 負責分析及實驗。`results/` 保存正式證據，`benchmarks/linux/` 僅用於[歷史 VM 資料](benchmarks/linux/README.md)。
- [完整書面報告與參考文獻](report/sdnfv_final_report.md) · [相關研究](docs/RELATED_WORK.md) · [FSP / FSW 對照](docs/SLIDING_WINDOW_PAPER_COMPARISON_ZH.md)。19 頁簡報原檔在本機 `report/Space-Saving.pptx`，含學號，未公開。
- **鄭秉豐（Akhilesh1004）**　Space-Saving、CountSketch、Figure 6、預算敏感度、視窗擴充與對照、精確基準、平手評估與認證、挑戰負載、MAWI、實體機 Batch Benchmark、正確性稽核與文獻調查，協助簡報內容、報告順序與版面。
- **何錦鵬（hojinpongcs09-lab）**　建立與規劃 repository、整合 Figure 6 與授權說明、滑動視窗文獻和 FSP / FSW 對照、手算驗證、Linux VM 序列重跑。
- **李曄（li-yeh）**　彙整實驗結果、撰寫期末報告、製作原版簡報、整理跨實驗結論與限制。

底層資料結構參考 G. Cormode 的 LCU 設計，沿用原始署名及非商業條件，詳見 [Third-party notices](THIRD_PARTY_NOTICES.md)。
