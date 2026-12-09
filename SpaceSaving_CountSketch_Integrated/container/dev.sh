#!/usr/bin/env bash
# Start the restricted DEVELOPMENT container (run on the host by the user).
#
#   SpaceSaving_CountSketch_Integrated/container/dev.sh            # build image if needed, start shell
#   SpaceSaving_CountSketch_Integrated/container/dev.sh --rebuild  # force image rebuild
#   SpaceSaving_CountSketch_Integrated/container/dev.sh claude     # start Claude Code directly
#
# What it does / does not do:
#  * mounts ONLY this git repository (read-write) at /workspace/space-saving-reproduction;
#    no home directory, no SSH keys, no Docker socket, no host credentials files
#  * runs as your uid:gid, all capabilities dropped, no-new-privileges, read-only root fs
#  * CPU set 0-7 (4 physical P-cores incl. SMT siblings), 12 GiB RAM (no extra swap), 1024 PIDs
#  * keeps normal outbound network (Claude Code needs the API); experiments that
#    are reported use container/run_experiments.sh with --network none instead
#  * Claude Code login state lives in the named volume "sdnfv-dev-home"
#    (remove with: docker volume rm sdnfv-dev-home). If ANTHROPIC_API_KEY is set in
#    your host shell it is passed through as an environment variable, never stored.
#  * refuses to start unless the repository is on the research branch
set -euo pipefail

BRANCH="research/bare-metal-container-experiments"
IMAGE="sdnfv-ss-dev:latest"
VOLUME="sdnfv-dev-home"
NAME="sdnfv-dev"
CPUS="${SDNFV_DEV_CPUS:-0-7}"
MEMORY="${SDNFV_DEV_MEMORY:-12g}"

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo="$(git -C "$here" rev-parse --show-toplevel)"

current="$(git -C "$repo" branch --show-current)"
if [[ "$current" != "$BRANCH" ]]; then
  echo "Refusing: repository is on '$current', expected '$BRANCH'." >&2
  echo "Run: git -C '$repo' switch $BRANCH" >&2
  exit 1
fi

rebuild=0
if [[ "${1:-}" == "--rebuild" ]]; then rebuild=1; shift; fi
if [[ $rebuild == 1 ]] || ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
  docker build --target dev --build-arg UID="$(id -u)" --build-arg GID="$(id -g)" \
    -t "$IMAGE" -f "$here/Dockerfile" "$here"
fi

if docker ps -a --format '{{.Names}}' | grep -qx "$NAME"; then
  echo "A container named $NAME already exists. Attach with: docker exec -it $NAME bash" >&2
  echo "or remove it with: docker rm -f $NAME" >&2
  exit 1
fi

env_args=(
  -e "GIT_AUTHOR_NAME=$(git -C "$repo" config user.name || true)"
  -e "GIT_AUTHOR_EMAIL=$(git -C "$repo" config user.email || true)"
  -e "GIT_COMMITTER_NAME=$(git -C "$repo" config user.name || true)"
  -e "GIT_COMMITTER_EMAIL=$(git -C "$repo" config user.email || true)"
  -e "SDNFV_EXPECTED_BRANCH=$BRANCH"
)
[[ -n "${ANTHROPIC_API_KEY:-}" ]] && env_args+=(-e ANTHROPIC_API_KEY)

exec docker run --rm -it --name "$NAME" --hostname sdnfv-dev \
  --user "$(id -u):$(id -g)" \
  --cap-drop ALL --security-opt no-new-privileges \
  --read-only --tmpfs /tmp:rw,exec,size=4g,mode=1777 \
  --cpuset-cpus "$CPUS" --memory "$MEMORY" --memory-swap "$MEMORY" --pids-limit 1024 \
  -v "$VOLUME:/home/dev" -e HOME=/home/dev \
  -v "$repo:/workspace/space-saving-reproduction:rw" \
  -w /workspace/space-saving-reproduction \
  "${env_args[@]}" \
  "$IMAGE" "${@:-bash}"
