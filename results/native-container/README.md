# 實體機 Container 實驗：Run 索引

報告：[`RESULTS_ZH.md`](RESULTS_ZH.md)（RQ1–RQ5，以及修訂 A3–A6）。報告中的所有數字都來自下面這一個 run。

| Run | Commit | Stage | 用途 |
|---|---|---|---|
| [`2026-12-07/20261207T151750Z-dbe7258/`](2026-12-07/20261207T151750Z-dbe7258/) | `dbe7258` | verify, accuracy, benchmark, supplementary, phase, trace, analysis（正式模式） | 報告的唯一資料來源 |

## 重現

在 repository 根目錄、乾淨的工作目錄上執行（需要 Docker；A5 需要 `data/` 下的 MAWI Trace，見 [`docs/REAL_TRACE.md`](../../docs/REAL_TRACE.md)）：

```sh
git checkout dbe7258
SpaceSaving_CountSketch_Integrated/container/run_experiments.sh --stages verify,accuracy,benchmark,supplementary,phase,trace,analysis
```

在 i7-12700KF 上約 15 分鐘。各 stage 一律依 verify、accuracy、benchmark、supplementary、phase、trace、analysis 的順序執行；supplementary 與 phase 以同一個 run 的 accuracy 結果為參考。準確率與 A3–A6 的結果是決定性的，在同一個 commit 上重跑時，除了計時欄位以外應完全相同；benchmark 的計時數字每次執行都會略有不同。

## Run 目錄的內容

直接放在目錄中的（可以直接閱讀）：

| 路徑 | 內容 |
|---|---|
| `run_info.txt` | commit、stage、模式、CPU 設定、參考 run、起訖時間 |
| `MANIFEST.sha256` | 執行結束時每個結果檔的 SHA-256（`logs/host_launcher.log` 除外） |
| `analysis/` | 所有分析表與圖：`accuracy/`、`supplementary/`、`benchmark/`、`shift_interval/`、`block_boundary/`、`phase/`、`trace/` |
| `analysis*.log` | 各分析步驟的 Log |
| `env/`、`host/` | Container 隔離檢查、主機與 Docker 環境 |
| `tests/` | 各 stage 的 `make test` 紀錄 |
| `*_parameters.txt`、`*source_sha256.txt` | 各 stage 的參數與原始碼 checksum |
| `raw.tar.gz` | 以下目錄的原始檔：`benchmark/`、`challenging/`、`diagnostics/`、`logs/`、`phase/`、`regression/`、`sensitivity/`、`sweeps/`、`trace/`、`validation/` |

`raw.tar.gz` 是在執行結束、MANIFEST 寫好之後才打包的，解開後的路徑與 MANIFEST 中的路徑相同。驗證：

```sh
cd 2026-12-07/20261207T151750Z-dbe7258
tar -xzf raw.tar.gz
sha256sum -c --quiet MANIFEST.sha256 && echo OK
```

`trace/` 中只有轉換統計、每個 run 的結果 CSV 與逐查詢 Log；MAWI Trace 本身與轉換後的 Flow ID 串流不在 repository 中。

## 先前的 run

在最終版本之前，相同的實驗曾分成數次執行：正式 run、A3／A4 補充 run、A6 相位 run、A5 Trace run、benchmark 重跑，以及一次 quick 回歸。它們保留在 commit `dbe7258` 的 `results/native-container/2026-12-06/` 與 `2026-12-07/` 中：

```sh
git show dbe7258:SpaceSaving_CountSketch_Integrated/results/native-container/2026-12-06/
```

上面的 run 在最終程式上重跑了全部 stage：準確率與 A3–A6 的原始 CSV 非計時欄位與它們相同；逐查詢 Log 只差在 Cumulative 的 `membership_certified`（改為不適用）；分析表在去掉 accuracy 表格中的 `sweep:shift_interval` 列之後逐 byte 相同；benchmark 以本 run 為準。

`--quick` 產生的 run 目錄（`*-quick/`）只用來檢查流程，不納入 Git。
