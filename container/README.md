# Linux Docker 實驗

在 repository 根目錄使用一般使用者帳號、完整 Git 歷史、Python 3、Bash、GNU coreutils、tar、git、util-linux 與本機 Docker Engine（cgroup v2、可使用 cpuset、memory 與 pids 控制器）。建置映像需要網路，實驗容器無網路、無 capabilities、禁止提升權限，唯讀根檔案系統及來源，暫存建置在 tmpfs。首輪建置後可加 `--reuse-image` 使用現有 `sdnfv-ss-bench:latest`，每次記錄實際 image ID。Debian 基底固定 digest，apt 套件版本記於 verify 階段。

```sh
container/run_experiments.sh --check --quick
container/run_experiments.sh --quick
container/run_experiments.sh --stages verify,accuracy,benchmark,supplementary,phase,analysis
container/run_experiments.sh --stages verify,benchmark,analysis
# 有本機 MAWI 才加入 trace
container/run_experiments.sh --stages verify,accuracy,benchmark,supplementary,phase,trace,analysis
```

- Quick 只做流程驗證，縮小 N、W、M、重複數和計時輪次。預設階段為 verify、accuracy、benchmark、analysis。完整七階段原機約 15 分鐘，其他機器耗時會變。verify 會在拋棄式容器內測試記憶體與 PID 上限，預期記憶體探針被終止。
- accuracy 包含原四情境、五種挑戰負載、四組 sweep，並從歷史 commit `cabdc85` 的原路徑建置對照程式。淺層 clone 請先執行 `git fetch --unshallow`。supplementary 與 phase 使用同一 run 的 accuracy，單獨執行時需加 `--official outputs/native-container/<日期>/<含 accuracy 的 run>`。trace 讀取[指定 MAWI 檔案](../docs/REAL_TRACE.md)，轉換的 ID 不寫回主機。
- benchmark 固定單一 CPU 依序重播，每個正式設定先暖機，再測五輪。請減少其他工作並記錄同一實體核心上的 SMT 負載。分析使用 batch 欄位，accuracy 的逐筆計時無法替代。
- `--check` 只檢查 Git、輸入、CPU 與 RAM，實際 Docker 限制由 verify 階段確認。portable 預設根據 Linux affinity 選至多四個實體核心各一執行緒，benchmark 選第一個可用 CPU 及其可用 SMT siblings，程序固定於其中一個。兩階段不並行。Quick 預設 2 workers、2 GiB，full 至多 4 workers、accuracy 4 GiB、benchmark 2 GiB。請預留 OS 空間，可用單核與 `--jobs 1`，記憶體不足時減少平行度。
- 例如 `--accuracy-cpus 2-3 --bench-cpus 2 --bench-pin 2 --jobs 2 --memory-gib 3`，CPU 編號先用 `lscpu -e=CPU,CORE,SOCKET` 和 `taskset -pc $$` 確認。`--profile original` 選 0–7、6 workers、10 GiB，benchmark 10,11（須同一核心的完整 SMT 組）、pin 10、4 GiB。即使使用此 profile，新結果仍屬本機量測。
- 可在任意乾淨分支或 detached HEAD 執行本版腳本。預設拒絕未提交變更。`--allow-dirty` 只放行已追蹤的變更並存 patch，未追蹤檔案仍會被拒絕。每次以 UTC 時間及 HEAD 建立獨立的 `outputs/native-container/<日期>/<run-id>/`，同名即停止。
- `run_info.txt`、`host/`、`env/`、`.inputs/`、各階段 parameters、原始 CSV、`analysis/`、`MANIFEST.sha256` 提供追溯資訊。進入 run 目錄執行 `sha256sum -c MANIFEST.sha256`。來源快照另記於 `host/source_snapshot.sha256`。本機紀錄可能包含環境與 patch，請勿直接公開。
