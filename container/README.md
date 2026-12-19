# Container environment

Two uses, one `Dockerfile` (targets `bench` and `dev`), both on the existing
rootful Docker of the host. The scripts never use `sudo`, never mount the
Docker socket, never use `--privileged`, `--network host` or `--pid host`,
and never prune or modify other images, containers or volumes.

CPU topology of this host (read with `lscpu -e`, recorded per run):
P-cores = logical CPUs 0–15 (8 cores × 2 SMT threads; CPUs 8–11 are the two
5.0 GHz favoured cores), E-cores = 16–19. Defaults: development / accuracy
containers use CPUs 0–7 (4 P-cores); the benchmark uses one whole P-core
(CPUs 10,11) and pins the measured process to CPU 10. Override with the
options shown by `--help` if the host differs.

## 1. Development container (Claude Code inside)

```sh
cd ~/Desktop/space-saving-reproduction
SpaceSaving_CountSketch_Integrated/container/dev.sh            # shell
SpaceSaving_CountSketch_Integrated/container/dev.sh claude     # Claude Code directly
```

* mounts only this repository read-write at `/workspace/space-saving-reproduction`
  (no home directory, SSH keys or Docker socket → it cannot push and cannot
  control Docker); refuses to start unless the branch is
  `research/bare-metal-container-experiments`;
* non-root (your uid), `--cap-drop ALL`, `no-new-privileges`, read-only root
  filesystem, `/tmp` tmpfs; CPUs 0–7, 12 GiB RAM without extra swap,
  1024 PIDs;
* normal outbound network (needed for the Claude API). Login state is kept in
  the named volume `sdnfv-dev-home`; `ANTHROPIC_API_KEY`, if set in your shell,
  is passed as an environment variable only.

## 2. Official experiments (run on the host by you)

```sh
cd ~/Desktop/space-saving-reproduction
SpaceSaving_CountSketch_Integrated/container/run_experiments.sh --quick   # minutes: checks the pipeline
SpaceSaving_CountSketch_Integrated/container/run_experiments.sh           # full run (hours)
```

Each call creates a new
`SpaceSaving_CountSketch_Integrated/results/native-container/<UTC date>/<run-id>/`
and refuses to overwrite. It requires a clean working tree on the research
branch (`--allow-dirty` permits changes to tracked files and records them as
`host/git_diff.patch`; untracked files are always refused and listed). The
host writes a source snapshot to the run's `.inputs/source.tar` (gitignored,
sha256 in `host/source_snapshot.sha256`): `git archive HEAD` of this project
without `results/`, or with `--allow-dirty` the tracked files of the working
tree. The stages build from that snapshot unpacked in `/work/src`, so ignored
and untracked files never reach a build. Stages, each a fresh `--rm --network
none` container with the project mounted read-only at `/source`, results at
`/results`, builds in a tmpfs:

1. `verify` – records environment and checks cpuset, `memory.max`,
   `memory.swap.max`, `pids.max`, non-root, `CapEff=0`, `NoNewPrivs=1`, no
   network interfaces except `lo`, read-only source/root. Then two
   throw-away probes prove enforcement (768 MiB allocation under a 256 MiB
   limit must be OOM-killed; forking 200 processes under `--pids-limit 64`
   must fail).
2. `accuracy` – build, `make test` (all unit/regression/property tests),
   regression of the pre-change binary (`cabdc85`) vs. this branch,
   small validation of all nine workloads, Periodic-Reset counter
   sensitivity (6 M), challenging main grid (6 M), factor sweeps.
3. `benchmark` – serial and pinned: batch benchmark, memory probe,
   3 rounds of the original instrumented timing.
4. `analysis` – statistics, completeness checks, plots.

Finally `MANIFEST.sha256` lists every result file. During the benchmark
stage keep the development container idle.

## Resources and rollback

Created on the host: images `sdnfv-ss-bench:latest`, `sdnfv-ss-dev:latest`
(+ the pinned Debian base layer), the volume `sdnfv-dev-home`, and result
directories under `results/native-container/`. Remove with:

```sh
docker rmi sdnfv-ss-bench:latest sdnfv-ss-dev:latest
docker volume rm sdnfv-dev-home
```

## Limits of this isolation

Rootful Docker: a container escape would yield root on the host. The
mitigations above (non-root user, no capabilities, no-new-privileges,
default seccomp and AppArmor profiles, no socket) reduce but do not remove
that risk. The development container has outbound network access. The
cgroup limits bound CPU set, memory and PIDs; disk I/O and L3/memory
bandwidth are shared with the host.
