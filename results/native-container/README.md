# 實體機 Container 實驗：Run 索引

報告：[`RESULTS_ZH.md`](RESULTS_ZH.md)（RQ1–RQ5，以及修訂 A3–A6）。報告中的所有數字都來自下面這一個 run。

| Run | Commit | Stage | 用途 |
|---|---|---|---|
| [`2026-12-07/20261207T151750Z-dbe7258/`](2026-12-07/20261207T151750Z-dbe7258/) | `dbe7258` | verify, accuracy, benchmark, supplementary, phase, trace, analysis（正式模式） | 報告的唯一資料來源 |

## 重現

在根目錄執行 `make verify-results`、`make plots`、`make analysis`。資料擷取及校驗都在暫存目錄完成。新圖表與明細寫入 `outputs/`，無需原始封包或 Docker。請見[資料對照](../README.md)。

重新量測使用目前的[實驗入口](../../container/README.md)。正式 run 的 `dbe7258` 標示當時的來源。完整重跑需要[本機 MAWI](../../docs/REAL_TRACE.md)，原機耗時約 15 分鐘。未下載時可省略 trace 階段。

```sh
container/run_experiments.sh --stages verify,accuracy,benchmark,supplementary,phase,analysis
```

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

原始 manifest 在打包之前產生。`make verify-results` 先檢查 `raw.tar.gz` 與 `MANIFEST.sha256` 的 SHA-256，再核對解壓後與直接保存的檔案，共 867 筆。歷史紀錄中的路徑指向當時版本。
