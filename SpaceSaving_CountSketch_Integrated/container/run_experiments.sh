#!/usr/bin/env bash
# Host launcher for the OFFICIAL containerized experiments (run by the user on
# the bare-metal Linux host). Runs every stage in order, each in a fresh
# --network none container, and writes everything to a new directory
#   SpaceSaving_CountSketch_Integrated/results/native-container/<UTC date>/<run-id>/
#
#   SpaceSaving_CountSketch_Integrated/container/run_experiments.sh            # full run
#   SpaceSaving_CountSketch_Integrated/container/run_experiments.sh --quick    # ~minutes smoke run
#   ... --stages verify,accuracy,benchmark,supplementary,phase,trace,analysis   # everything, one run
#
# Options:
#   --quick                 tiny parameters; checks the whole pipeline end to end
#   --allow-dirty           permit uncommitted changes to TRACKED files (recorded as
#                           host/git_diff.patch); untracked (non-ignored) files are still
#                           refused and listed, so the run's source is exactly HEAD + that patch
#   --stages LIST           comma-separated subset of
#                           verify,accuracy,benchmark,supplementary,phase,trace,analysis
#                           (default: verify,accuracy,benchmark,analysis). Whatever the order in
#                           LIST, stages always run in the order above, so accuracy runs before
#                           supplementary and phase, and analysis runs last. All stages share
#                           one run directory; accuracy writes accuracy_parameters.txt,
#                           source_sha256.txt, logs/{build.log,compiler.txt,failed_jobs.txt,jobs/}
#                           and tests/unit_tests.log, the other stages S write
#                           S_parameters.txt, S_source_sha256.txt, logs/S_*, tests/S_unit_tests.log
#                           (benchmark: benchmark/parameters.txt, benchmark/source_sha256.txt,
#                           logs/benchmark_build.log), so no stage overwrites another's record.
#                             supplementary: amendments A3 (shift-interval sweep) / A4 (block
#                                            boundaries), checked against the reference run
#                             phase:         amendment A6, recall by query phase (Q = W/B per B),
#                                            checked against the reference run's per-query logs
#                             trace:         amendment A5, MAWI real trace read from data/
#                                            (read-only, SHA-256 checked first); converted
#                                            streams stay in the container's /work
#   --official DIR          reference run for supplementary/phase when this run has NO accuracy
#                           stage: an accuracy run directory inside this project (mounted
#                           read-only as /source), absolute or relative to the project directory.
#                           With an accuracy stage the reference is always this run and
#                           --official is refused; without either, supplementary/phase are
#                           refused (there is no built-in default). run_info.txt records it.
#   --accuracy-cpus LIST    cpuset for build/tests/accuracy/analysis (default 0-7)
#   --bench-cpus LIST       cpuset for the benchmark container (default 10,11 = one P-core, both SMT threads)
#   --bench-pin CPU         logical CPU the benchmark process is pinned to (default 10)
#   --jobs N                parallel accuracy jobs (default 6)
#
# Source used inside the containers: a snapshot made here on the host and stored
# as .inputs/source.tar (gitignored; its sha256 is in host/source_snapshot.sha256):
# `git archive HEAD` of this project without results/ for a clean tree, or, with
# --allow-dirty, the tracked files of the working tree. Ignored and untracked
# files are never copied in.
#
# Host safety: the script only reads host information, builds/uses images named
# sdnfv-ss-*, and starts containers with --rm. It never uses sudo, never mounts
# the Docker socket, never uses --privileged/--network host/--pid host, and never
# prunes or touches other images, containers or volumes.
set -euo pipefail

BRANCH="research/bare-metal-container-experiments"
BASELINE_COMMIT="cabdc85"   # main after PR #7, before this branch's changes
IMAGE="sdnfv-ss-bench:latest"
MODE=full; ALLOW_DIRTY=0; STAGES="verify,accuracy,benchmark,analysis"
ACC_CPUS="0-7"; BENCH_CPUS="10,11"; BENCH_PIN="10"; JOBS=6; OFFICIAL_ARG=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --quick) MODE=quick ;;
    --allow-dirty) ALLOW_DIRTY=1 ;;
    --stages) STAGES="$2"; shift ;;
    --accuracy-cpus) ACC_CPUS="$2"; shift ;;
    --bench-cpus) BENCH_CPUS="$2"; shift ;;
    --bench-pin) BENCH_PIN="$2"; shift ;;
    --jobs) JOBS="$2"; shift ;;
    --official) OFFICIAL_ARG="$2"; shift ;;
    -h|--help) sed -n '2,54p' "$0"; exit 0 ;;
    *) echo "unknown option $1" >&2; exit 2 ;;
  esac
  shift
done
has_stage() { [[ ",$STAGES," == *",$1,"* ]]; }
# Reject typos instead of silently skipping a stage. Split on commas only (no
# word splitting or globbing): "verify trace" or an empty list would otherwise
# pass this check while has_stage matches nothing.
IFS=',' read -r -a stage_list <<< "$STAGES"
(( ${#stage_list[@]} > 0 )) || { echo "--stages is empty" >&2; exit 2; }
for st in "${stage_list[@]}"; do
  case "$st" in verify|accuracy|benchmark|analysis|supplementary|phase|trace) ;;
    *) echo "unknown stage '$st' (valid, comma-separated: verify,accuracy,benchmark,analysis,supplementary,phase,trace)" >&2; exit 2 ;;
  esac
done

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
proj="$(cd "$here/.." && pwd)"
repo="$(git -C "$proj" rev-parse --show-toplevel)"

# --official: resolve on the host, then map to the container path under /source.
official_env=(); official_in=""
if [[ -n "$OFFICIAL_ARG" ]]; then
  [[ "$OFFICIAL_ARG" == /* ]] || OFFICIAL_ARG="$proj/$OFFICIAL_ARG"
  [[ -d "$OFFICIAL_ARG" ]] || { echo "--official: not a directory: $OFFICIAL_ARG" >&2; exit 2; }
  official_abs="$(cd "$OFFICIAL_ARG" && pwd -P)"
  proj_abs="$(cd "$proj" && pwd -P)"
  [[ "$official_abs" == "$proj_abs"/* ]] || { echo "--official must be inside $proj_abs (only it is mounted)" >&2; exit 2; }
  [[ -d "$official_abs/challenging" && -d "$official_abs/sensitivity" ]] ||
    { echo "--official: $official_abs has no challenging/ and sensitivity/ (not an accuracy run)" >&2; exit 2; }
  official_in="/source/${official_abs#"$proj_abs"/}"
  official_env=(-e "OFFICIAL=$official_in")
fi
# Reference run of supplementary/phase: this run's accuracy stage, else --official.
reference="none (no supplementary/phase stage)"
if has_stage supplementary || has_stage phase; then
  if has_stage accuracy; then
    [[ -z "$official_in" ]] || { echo "--official cannot be combined with the accuracy stage: supplementary/phase use this run's accuracy results" >&2; exit 2; }
    reference="this run (accuracy stage, /results)"
  elif [[ -n "$official_in" ]]; then
    reference="--official $official_in"
  else
    echo "supplementary/phase need a reference accuracy run: add the accuracy stage or --official DIR" >&2; exit 2
  fi
elif [[ -n "$official_in" ]]; then
  echo "--official is only used by the supplementary and phase stages" >&2; exit 2
fi

# ---- preconditions ---------------------------------------------------------
current="$(git -C "$repo" branch --show-current)"
[[ "$current" == "$BRANCH" ]] || { echo "Refusing: on branch '$current', expected '$BRANCH'." >&2; exit 1; }
dirty="$(git -C "$repo" status --porcelain -- . ':(exclude)SpaceSaving_CountSketch_Integrated/results/native-container')"
if [[ -n "$dirty" && $ALLOW_DIRTY == 0 ]]; then
  echo "Refusing: uncommitted changes (commit first, or pass --allow-dirty):" >&2
  echo "$dirty" >&2; exit 1
fi
# --allow-dirty covers tracked files only: untracked files would not be in
# host/git_diff.patch (git diff HEAD), so the run could not be reproduced.
untracked="$(git -C "$repo" status --porcelain --untracked-files=all -- . \
  ':(exclude)SpaceSaving_CountSketch_Integrated/results/native-container' | grep '^??' || true)"
if [[ -n "$untracked" ]]; then
  echo "Refusing: untracked files (commit, remove or gitignore them):" >&2
  echo "$untracked" >&2; exit 1
fi
if docker ps --format '{{.Names}}' | grep -qx sdnfv-dev && has_stage benchmark; then
  echo "WARNING: the development container 'sdnfv-dev' is running. Leave it idle during the"
  echo "benchmark stage (or stop it) to reduce shared L3/memory-bandwidth interference."
fi
nproc_host="$(nproc)"
mem_total_kb="$(awk '/MemTotal/{print $2}' /proc/meminfo)"
(( mem_total_kb > 16*1024*1024 )) || { echo "Expected >16 GiB RAM for the default limits." >&2; exit 1; }
(( nproc_host >= 12 )) || { echo "Expected >=12 logical CPUs for the default cpusets." >&2; exit 1; }

sha="$(git -C "$repo" rev-parse HEAD)"
date_utc="$(date -u +%F)"
run_id="$(date -u +%Y%m%dT%H%M%SZ)-${sha:0:7}"
[[ $MODE == quick ]] && run_id="${run_id}-quick"
run_dir="$proj/results/native-container/$date_utc/$run_id"
[[ ! -e "$run_dir" ]] || { echo "Refusing to overwrite $run_dir" >&2; exit 1; }
mkdir -p "$run_dir"/{host,env,logs,.inputs}
echo "Run directory: $run_dir"
exec > >(tee -a "$run_dir/logs/host_launcher.log") 2>&1

# ---- host metadata (read-only) ---------------------------------------------
{
  echo "run_id=$run_id"; echo "mode=$MODE"; echo "stages=$STAGES"
  echo "git_sha=$sha"; echo "git_branch=$current"; echo "baseline_commit=$BASELINE_COMMIT"
  echo "dirty=$([[ -n "$dirty" ]] && echo yes || echo no)"
  echo "accuracy_cpuset=$ACC_CPUS"; echo "bench_cpuset=$BENCH_CPUS"; echo "bench_pin=$BENCH_PIN"
  echo "jobs=$JOBS"; echo "reference_run=$reference"
  echo "started_utc=$(date -u +%FT%TZ)"
} > "$run_dir/run_info.txt"
git -C "$repo" log -1 --format='%H %an <%ae> %ad %s' > "$run_dir/host/git_log.txt"
[[ -n "$dirty" ]] && git -C "$repo" diff --binary HEAD > "$run_dir/host/git_diff.patch"

# Source snapshot for the containers (copy_source in container/inside/common.sh
# unpacks it into /work/src). Only files git knows about; results/ is left out.
if [[ -z "$dirty" ]]; then
  git -C "$repo" archive --format=tar "HEAD:SpaceSaving_CountSketch_Integrated" -- . ':(exclude)results' \
    > "$run_dir/.inputs/source.tar"
  source_origin="git archive HEAD"
else   # tracked files as in the working tree = HEAD + host/git_diff.patch (no untracked, checked above)
  ( cd "$proj" && git ls-files -z -- . ':(exclude)results' |
      while IFS= read -r -d '' f; do [[ -e "$f" || -L "$f" ]] && printf '%s\0' "$f"; done |
      tar --null -T - -cf - ) > "$run_dir/.inputs/source.tar"
  source_origin="tracked files of the working tree (HEAD + host/git_diff.patch)"
fi
echo "source=$source_origin" >> "$run_dir/run_info.txt"
( cd "$run_dir" && sha256sum .inputs/source.tar ) > "$run_dir/host/source_snapshot.sha256"
{
  uname -a; echo; cat /etc/os-release; echo
  echo "virt: $(systemd-detect-virt 2>/dev/null || echo unknown)"
  for f in sys_vendor product_name board_vendor board_name bios_version; do
    echo "dmi.$f: $(cat /sys/class/dmi/id/$f 2>/dev/null || echo n/a)"; done
  echo; lscpu; echo; lscpu -e=CPU,CORE,SOCKET,NODE,MAXMHZ,MINMHZ
  echo; echo "cpu_core (P) cpus: $(cat /sys/devices/cpu_core/cpus 2>/dev/null || echo n/a)"
  echo "cpu_atom (E) cpus: $(cat /sys/devices/cpu_atom/cpus 2>/dev/null || echo n/a)"
  echo; for c in ${BENCH_PIN} 0; do
    echo "cpu$c governor: $(cat /sys/devices/system/cpu/cpu$c/cpufreq/scaling_governor 2>/dev/null || echo n/a)"
    echo "cpu$c epp: $(cat /sys/devices/system/cpu/cpu$c/cpufreq/energy_performance_preference 2>/dev/null || echo n/a)"; done
  echo "intel_pstate no_turbo: $(cat /sys/devices/system/cpu/intel_pstate/no_turbo 2>/dev/null || echo n/a)"
  echo; cat /proc/meminfo | head -5; echo; cat /proc/loadavg; uptime
} > "$run_dir/host/host_environment.txt" 2>&1
docker version > "$run_dir/host/docker_version.txt" 2>&1
# Rootless: the daemon lists "name=rootless" among its SecurityOptions.
docker_secopts="$(docker info --format '{{json .SecurityOptions}}' 2>/dev/null || true)"
docker_rootless=$([[ "$docker_secopts" == *'"name=rootless'* ]] && echo true || echo false)
{ docker info --format 'ServerVersion={{.ServerVersion}} CgroupDriver={{.CgroupDriver}} CgroupVersion={{.CgroupVersion}} SecurityOptions={{json .SecurityOptions}}' 2>&1
  echo "Rootless=$docker_rootless"; } > "$run_dir/host/docker_info.txt"

# Baseline sources (pre-change windowed_experiment) for the regression stage.
git -C "$repo" archive --format=tar --prefix=baseline/ "$BASELINE_COMMIT" \
  SpaceSaving_CountSketch_Integrated/src SpaceSaving_CountSketch_Integrated/include \
  SpaceSaving_CountSketch_Integrated/tests SpaceSaving_CountSketch_Integrated/Makefile \
  > "$run_dir/.inputs/baseline_src.tar"
sha256sum "$run_dir/.inputs/baseline_src.tar" > "$run_dir/host/baseline_src.sha256"

# ---- image -----------------------------------------------------------------
echo "== building image $IMAGE (network used only for this build step)"
docker build --target bench --build-arg UID="$(id -u)" --build-arg GID="$(id -g)" \
  -t "$IMAGE" -f "$here/Dockerfile" "$here" > "$run_dir/logs/docker_build.log" 2>&1
docker image inspect "$IMAGE" --format 'image_id={{.Id}}
repo_digests={{json .RepoDigests}}
created={{.Created}}
architecture={{.Architecture}}' > "$run_dir/host/image.txt"
grep -o 'FROM [^ ]*' "$here/Dockerfile" | head -1 >> "$run_dir/host/image.txt"

uidgid="$(id -u):$(id -g)"
common=(--rm --network none --user "$uidgid" --cap-drop ALL --security-opt no-new-privileges
        --read-only --tmpfs /tmp:rw,exec,size=2g,mode=1777 --tmpfs /work:rw,exec,size=6g,mode=1777
        -e HOME=/tmp -v "$proj:/source:ro" -v "$run_dir:/results:rw"
        --label sdnfv-run="$run_id")
acc_limits=(--cpuset-cpus "$ACC_CPUS" --cpus "$(( $(echo "$ACC_CPUS" | tr ',' '\n' | awk -F- '{n+=($2==""?1:$2-$1+1)} END{print n}') ))"
            --memory 10g --memory-swap 10g --pids-limit 512)
bench_limits=(--cpuset-cpus "$BENCH_CPUS" --memory 4g --memory-swap 4g --pids-limit 128)

stage() { echo "== [$(date -u +%T)] stage $1"; }

if has_stage verify; then
  stage verify
  docker run "${common[@]}" "${acc_limits[@]}" "$IMAGE" \
    bash /source/container/inside/verify_env.sh accuracy "$ACC_CPUS" 10g 512
  docker run "${common[@]}" "${bench_limits[@]}" "$IMAGE" \
    bash /source/container/inside/verify_env.sh benchmark "$BENCH_CPUS" 4g 128
  # Enforcement probes with deliberately tiny limits: memory must be OOM-killed,
  # pids must be refused. Only these throw-away containers are affected.
  set +e
  docker run "${common[@]}" --cpuset-cpus "$ACC_CPUS" --memory 256m --memory-swap 256m --pids-limit 64 \
    "$IMAGE" python3 -c "b=bytearray(768*1024*1024); print('ALLOCATED', len(b))" \
    > "$run_dir/env/probe_memory.log" 2>&1
  echo "exit_code=$?" >> "$run_dir/env/probe_memory.log"
  docker run "${common[@]}" --cpuset-cpus "$ACC_CPUS" --memory 256m --pids-limit 64 "$IMAGE" \
    python3 /source/container/inside/probe_pids.py \
    > "$run_dir/env/probe_pids.log" 2>&1
  echo "exit_code=$?" >> "$run_dir/env/probe_pids.log"
  set -e
  docker run "${common[@]}" "${acc_limits[@]}" "$IMAGE" \
    python3 /source/container/inside/check_probes.py /results/env
fi

if has_stage accuracy; then
  stage "accuracy (build, tests, regression, validation, sensitivity, challenging, sweeps)"
  docker run "${common[@]}" "${acc_limits[@]}" -e JOBS="$JOBS" "$IMAGE" \
    bash /source/container/inside/pipeline_accuracy.sh "$MODE"
fi

if has_stage benchmark; then
  stage "benchmark (serial, pinned to CPU $BENCH_PIN)"
  docker run "${common[@]}" "${bench_limits[@]}" -e BENCH_PIN="$BENCH_PIN" "$IMAGE" \
    bash /source/container/inside/pipeline_benchmark.sh "$MODE"
fi

if has_stage supplementary; then
  stage "supplementary (A3 shift-interval sweep, A4 block-boundary analysis, fixed classification)"
  docker run "${common[@]}" "${acc_limits[@]}" -e JOBS="$JOBS" "${official_env[@]}" "$IMAGE" \
    bash /source/container/inside/pipeline_supplementary.sh "$MODE"
fi

if has_stage phase; then
  stage "phase (A6: one invocation per B with Q = W/B, consistency checks, phase tables)"
  docker run "${common[@]}" "${acc_limits[@]}" -e JOBS="$JOBS" "${official_env[@]}" "$IMAGE" \
    bash /source/container/inside/pipeline_phase.sh "$MODE"
fi

if has_stage trace; then
  stage "trace (A5: MAWI trace -> flow-ID streams in /work, 2 keys x segments x 6 M, analysis)"
  docker run "${common[@]}" "${acc_limits[@]}" -e JOBS="$JOBS" "$IMAGE" \
    bash /source/container/inside/pipeline_trace.sh "$MODE"
fi

if has_stage analysis; then
  stage analysis
  docker run "${common[@]}" "${acc_limits[@]}" "$IMAGE" \
    bash /source/container/inside/pipeline_analysis.sh "$MODE"
fi

echo "finished_utc=$(date -u +%FT%TZ)" >> "$run_dir/run_info.txt"
echo "== done: $run_dir"
# logs/host_launcher.log is excluded: it is filled asynchronously by `tee`, so
# its last lines can land after the manifest is computed.
( cd "$run_dir" && find . -path ./.inputs -prune -o -type f ! -name MANIFEST.sha256 \
    ! -path ./logs/host_launcher.log -print0 \
    | sort -z | xargs -0 sha256sum ) > "$run_dir/MANIFEST.sha256"
