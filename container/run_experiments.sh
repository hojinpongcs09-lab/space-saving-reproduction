#!/usr/bin/env bash
# Usage: container/run_experiments.sh [--quick] [--profile portable|original]
#   --stages verify,accuracy,benchmark,supplementary,phase,trace,analysis
#     Default: verify,accuracy,benchmark,analysis. Trace requires local MAWI.
#   --official DIR   reference for supplementary/phase without accuracy
#   --accuracy-cpus LIST   --bench-cpus LIST   --bench-pin CPU
#   --memory-gib N         --jobs N
#   --allow-dirty    snapshot tracked changes and record a binary patch
#   --check          validate inputs and print the plan without running Docker
#   --reuse-image    use the existing local benchmark image and record its ID
set -euo pipefail

BASELINE_COMMIT=cabdc85
IMAGE=sdnfv-ss-bench:latest
MODE=full; ALLOW_DIRTY=0; STAGES="verify,accuracy,benchmark,analysis"
ACC_CPUS=""; BENCH_CPUS=""; BENCH_PIN=""; JOBS=""; OFFICIAL_ARG=""
PROFILE=portable; MEMORY=""; CHECK=0; REUSE=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --quick) MODE=quick ;;
    --profile) PROFILE="${2:?missing profile}"; shift ;;
    --memory-gib) MEMORY="${2:?missing memory limit}"; shift ;;
    --check) CHECK=1 ;;
    --reuse-image) REUSE=1 ;;
    --allow-dirty) ALLOW_DIRTY=1 ;;
    --stages) STAGES="$2"; shift ;;
    --accuracy-cpus) ACC_CPUS="$2"; shift ;;
    --bench-cpus) BENCH_CPUS="$2"; shift ;;
    --bench-pin) BENCH_PIN="$2"; shift ;;
    --jobs) JOBS="$2"; shift ;;
    --official) OFFICIAL_ARG="$2"; shift ;;
    -h|--help) sed -n '2,10p' "$0"; exit 0 ;;
    *) echo "unknown option $1" >&2; exit 2 ;;
  esac
  shift
done
has_stage() { [[ ",$STAGES," == *",$1,"* ]]; }
# Reject typos instead of silently skipping a stage. Split on commas only (no
# word splitting or globbing): "verify trace" or an empty list would otherwise
# pass this check while has_stage matches nothing.
[[ "$STAGES" != *, ]] || { echo "empty stage" >&2; exit 2; }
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

# --official: resolve on the host, then mount only the chosen run under /reference.
official_env=(); official_in=""
if [[ -n "$OFFICIAL_ARG" ]]; then
  [[ "$OFFICIAL_ARG" == /* ]] || OFFICIAL_ARG="$proj/$OFFICIAL_ARG"
  [[ -d "$OFFICIAL_ARG" ]] || { echo "--official: not a directory: $OFFICIAL_ARG" >&2; exit 2; }
  official_abs="$(cd "$OFFICIAL_ARG" && pwd -P)"
  proj_abs="$(cd "$proj" && pwd -P)"
  [[ "$official_abs" == "$proj_abs"/* ]] || { echo "--official must be inside $proj_abs" >&2; exit 2; }
  [[ -d "$official_abs/challenging" && -d "$official_abs/sensitivity" ]] ||
    { echo "--official: $official_abs has no challenging/ and sensitivity/ (not an accuracy run)" >&2; exit 2; }
  official_in=/reference
  official_env=(-e "OFFICIAL=$official_in" -v "$official_abs:$official_in:ro")
fi
# Reference run of supplementary/phase: this run's accuracy stage, else --official.
reference="none (no supplementary/phase stage)"
if has_stage supplementary || has_stage phase; then
  if has_stage accuracy; then
    [[ -z "$official_in" ]] || { echo "--official cannot be combined with the accuracy stage: supplementary/phase use this run's accuracy results" >&2; exit 2; }
    reference="this run (accuracy stage, /results)"
  elif [[ -n "$official_in" ]]; then
    reference="--official ${official_abs#"$proj_abs"/}"
  else
    echo "supplementary/phase need a reference accuracy run: add the accuracy stage or --official DIR" >&2; exit 2
  fi
elif [[ -n "$official_in" ]]; then
  echo "--official is only used by the supplementary and phase stages" >&2; exit 2
fi

# ---- preconditions ---------------------------------------------------------
current="$(git -C "$repo" branch --show-current)"
current="${current:-detached}"
dirty="$(git -C "$repo" status --porcelain --untracked-files=all)"
if [[ -n "$dirty" && $ALLOW_DIRTY == 0 ]]; then
  echo "Refusing: uncommitted changes (commit first, or pass --allow-dirty):" >&2
  echo "$dirty" >&2; exit 1
fi
# --allow-dirty covers tracked files only: untracked files would not be in
# host/git_diff.patch (git diff HEAD), so the run could not be reproduced.
untracked="$(git -C "$repo" ls-files --others --exclude-standard)"
if [[ -n "$untracked" ]]; then
  echo "Refusing: untracked files (commit, remove or gitignore them):" >&2
  echo "$untracked" >&2; exit 1
fi
limits="$(python3 "$here/resources.py" "$PROFILE" "$MODE" "$ACC_CPUS" "$BENCH_CPUS" "$BENCH_PIN" "$JOBS" "$MEMORY")"
read -r ACC_CPUS BENCH_CPUS BENCH_PIN JOBS ACC_MEM BENCH_MEM CPU_COUNT <<<"$limits"
if has_stage accuracy && ! git -C "$repo" cat-file -e "$BASELINE_COMMIT^{commit}" 2>/dev/null; then
  echo "Accuracy regression needs $BASELINE_COMMIT. Use a full clone or git fetch --unshallow." >&2
  exit 1
fi
if has_stage trace && [[ ! -r "$proj/data/mawi/samplepoint-F/2026-12-06/202612061400.pcap.gz" ]]; then
  echo "Missing MAWI input (see docs/REAL_TRACE.md)" >&2; exit 1
fi
if has_stage analysis && ! has_stage accuracy && ! has_stage benchmark; then
  echo "analysis requires accuracy or benchmark in this run" >&2; exit 2
fi
sha="$(git -C "$repo" rev-parse HEAD)"
date_utc="$(date -u +%F)"
run_id="$(date -u +%Y%m%dT%H%M%SZ)-${sha:0:7}"
[[ $MODE == quick ]] && run_id="${run_id}-quick"
echo "HEAD=$sha ($current) mode=$MODE profile=$PROFILE stages=$STAGES"
echo "accuracy=$ACC_CPUS/$ACC_MEM jobs=$JOBS benchmark=$BENCH_CPUS/$BENCH_MEM pin=$BENCH_PIN"
if (( CHECK )); then exit 0; fi
run_dir="$proj/outputs/native-container/$date_utc/$run_id"
[[ ! -e "$run_dir" ]] || { echo "Refusing to overwrite $run_dir" >&2; exit 1; }
mkdir -p "$(dirname "$run_dir")"
mkdir "$run_dir"   # exclusive reservation, even for launches in the same second
mkdir "$run_dir"/{host,env,logs,.inputs}
echo "Run directory: $run_dir"
exec > >(tee -a "$run_dir/logs/host_launcher.log") 2>&1

# ---- host metadata (read-only) ---------------------------------------------
{
  echo "run_id=$run_id"; echo "mode=$MODE"; echo "stages=$STAGES"
  echo "git_sha=$sha"; echo "git_branch=$current"; echo "baseline_commit=$BASELINE_COMMIT"
  echo "dirty=$([[ -n "$dirty" ]] && echo yes || echo no)"
  echo "accuracy_cpuset=$ACC_CPUS"; echo "bench_cpuset=$BENCH_CPUS"; echo "bench_pin=$BENCH_PIN"
  echo "profile=$PROFILE"; echo "accuracy_memory=$ACC_MEM"; echo "benchmark_memory=$BENCH_MEM"
  echo "jobs=$JOBS"; echo "reference_run=$reference"
  echo "started_utc=$(date -u +%FT%TZ)"
} > "$run_dir/run_info.txt"
git -C "$repo" log -1 --format='%H %aI %s' > "$run_dir/host/git_log.txt"
[[ -n "$dirty" ]] && git -C "$repo" diff --binary HEAD > "$run_dir/host/git_diff.patch"

# Source snapshot for the containers (copy_source in container/inside/common.sh
# unpacks it into /work/src). Only files git knows about; results/ is left out.
inputs=(Makefile requirements.txt include src tests examples scripts container docs)
if [[ -z "$dirty" ]]; then
  git -C "$repo" archive --format=tar "$sha" -- "${inputs[@]}" \
    > "$run_dir/.inputs/source.tar"
  source_origin="git archive HEAD"
else   # tracked files as in the working tree = HEAD + host/git_diff.patch (no untracked, checked above)
  ( cd "$proj" && git ls-files -z -- "${inputs[@]}" |
      while IFS= read -r -d '' f; do [[ -e "$f" || -L "$f" ]] || continue; printf '%s\0' "$f"; done |
      tar --null -T - -cf - ) > "$run_dir/.inputs/source.tar"
  source_origin="tracked files of the working tree (HEAD + host/git_diff.patch)"
fi
snapshot="$run_dir/.inputs/source"
mkdir "$snapshot"
tar -xf "$run_dir/.inputs/source.tar" -C "$snapshot"
echo "source=$source_origin" >> "$run_dir/run_info.txt"
( cd "$run_dir" && sha256sum .inputs/source.tar ) > "$run_dir/host/source_snapshot.sha256"
{
  uname -srm; echo; cat /etc/os-release; echo
  echo "virt: $(systemd-detect-virt 2>/dev/null || echo unknown)"
  for f in sys_vendor product_name board_vendor board_name bios_version; do
    echo "dmi.$f: $(cat /sys/class/dmi/id/$f 2>/dev/null || echo n/a)"; done
  echo; lscpu; echo; lscpu -e=CPU,CORE,SOCKET,NODE
  echo; echo "cpu_core (P) cpus: $(cat /sys/devices/cpu_core/cpus 2>/dev/null || echo n/a)"
  echo "cpu_atom (E) cpus: $(cat /sys/devices/cpu_atom/cpus 2>/dev/null || echo n/a)"
  echo; for c in ${BENCH_PIN} 0; do
    echo "cpu$c governor: $(cat /sys/devices/system/cpu/cpu$c/cpufreq/scaling_governor 2>/dev/null || echo n/a)"
    echo "cpu$c epp: $(cat /sys/devices/system/cpu/cpu$c/cpufreq/energy_performance_preference 2>/dev/null || echo n/a)"; done
  echo "intel_pstate no_turbo: $(cat /sys/devices/system/cpu/intel_pstate/no_turbo 2>/dev/null || echo n/a)"
  echo; head -5 /proc/meminfo; echo; cat /proc/loadavg; uptime
} > "$run_dir/host/host_environment.txt" 2>&1
docker version > "$run_dir/host/docker_version.txt" 2>&1
# Rootless: the daemon lists "name=rootless" among its SecurityOptions.
docker_secopts="$(docker info --format '{{json .SecurityOptions}}' 2>/dev/null || true)"
docker_rootless=$([[ "$docker_secopts" == *'"name=rootless'* ]] && echo true || echo false)
{ docker info --format 'ServerVersion={{.ServerVersion}} CgroupDriver={{.CgroupDriver}} CgroupVersion={{.CgroupVersion}} SecurityOptions={{json .SecurityOptions}}' 2>&1
  echo "Rootless=$docker_rootless"; } > "$run_dir/host/docker_info.txt"

# Baseline sources (pre-change windowed_experiment) for the regression stage.
if has_stage accuracy; then
  git -C "$repo" archive --format=tar --prefix=baseline/ "$BASELINE_COMMIT" \
  SpaceSaving_CountSketch_Integrated/src SpaceSaving_CountSketch_Integrated/include \
  SpaceSaving_CountSketch_Integrated/tests SpaceSaving_CountSketch_Integrated/Makefile \
  > "$run_dir/.inputs/baseline_src.tar"
( cd "$run_dir" && sha256sum .inputs/baseline_src.tar ) > "$run_dir/host/baseline_src.sha256"
fi

# ---- image -----------------------------------------------------------------
if (( ! REUSE )); then
  echo "== building image $IMAGE (network used only for this build step)"
  docker build --target bench --build-arg UID="$(id -u)" --build-arg GID="$(id -g)" \
  -t "$IMAGE" -f "$snapshot/container/Dockerfile" "$snapshot/container" > "$run_dir/logs/docker_build.log" 2>&1
fi
IMAGE="$(docker image inspect "$IMAGE" --format '{{.Id}}')"
docker image inspect "$IMAGE" --format 'image_id={{.Id}}
repo_digests={{json .RepoDigests}}
created={{.Created}}
architecture={{.Architecture}}' > "$run_dir/host/image.txt"
grep -m1 -o 'FROM [^ ]*' "$snapshot/container/Dockerfile" >> "$run_dir/host/image.txt"

uidgid="$(id -u):$(id -g)"
common=(--rm --network none --user "$uidgid" --cap-drop ALL --security-opt no-new-privileges
        --read-only --tmpfs /tmp:rw,exec,size=2g,mode=1777 --tmpfs /work:rw,exec,size=6g,mode=1777
        -e HOME=/tmp -v "$snapshot:/source:ro" -v "$run_dir:/results:rw"
        --label sdnfv-run="$run_id")
acc_limits=(--cpuset-cpus "$ACC_CPUS" --cpus "$CPU_COUNT"
            --memory "$ACC_MEM" --memory-swap "$ACC_MEM" --pids-limit 512)
bench_limits=(--cpuset-cpus "$BENCH_CPUS" --memory "$BENCH_MEM" --memory-swap "$BENCH_MEM" --pids-limit 128)

stage() { echo "== [$(date -u +%T)] stage $1"; }

if has_stage verify; then
  stage verify
  docker run "${common[@]}" "${acc_limits[@]}" "$IMAGE" \
    bash /source/container/inside/verify_env.sh accuracy "$ACC_CPUS" "$ACC_MEM" 512
  docker run "${common[@]}" "${bench_limits[@]}" "$IMAGE" \
    bash /source/container/inside/verify_env.sh benchmark "$BENCH_CPUS" "$BENCH_MEM" 128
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
  trace_mount=(-v "$proj/data/mawi:/mawi:ro" -e TRACE=/mawi/samplepoint-F/2026-12-06/202612061400.pcap.gz)
  stage "trace (A5: MAWI trace -> flow-ID streams in /work, 2 keys x segments x 6 M, analysis)"
  docker run "${common[@]}" "${acc_limits[@]}" -e JOBS="$JOBS" "${trace_mount[@]}" "$IMAGE" \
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
