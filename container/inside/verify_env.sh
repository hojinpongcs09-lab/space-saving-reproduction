#!/usr/bin/env bash
# Runs inside a container: records the environment and verifies that the
# isolation settings and cgroup limits are actually in effect (not just
# passed on the command line). Usage: verify_env.sh LABEL CPUSET MEMORY PIDS
set -uo pipefail
label="$1"; want_cpus="$2"; want_mem="$3"; want_pids="$4"
out="/results/env/$label"; mkdir -p "$out"
check() { # name, ok(0/1), detail
  if [[ "$2" == 1 ]]; then echo "PASS $1: $3"; else echo "FAIL $1: $3"; fi
}
to_bytes() { python3 -c "import sys;s=sys.argv[1].lower();m={'k':1<<10,'m':1<<20,'g':1<<30};print(int(s[:-1])*m[s[-1]] if s[-1] in m else int(s))" "$1"; }
expand() { python3 -c "
import sys;r=set()
for p in sys.argv[1].split(','):
    a,_,b=p.partition('-');r.update(range(int(a),int(b or a)+1))
print(','.join(map(str,sorted(r))))" "$1"; }
{
  echo "label=$label date_utc=$(date -u +%FT%TZ)"
  id; uname -a; cat /etc/os-release
  g++ --version | head -1; make --version | head -1; python3 --version
  python3 -c "import numpy,pandas,matplotlib;print('numpy',numpy.__version__,'pandas',pandas.__version__,'matplotlib',matplotlib.__version__)"
  echo; lscpu; echo; grep -E 'Cpus_allowed_list|NoNewPrivs|CapEff|CapBnd|Seccomp' /proc/self/status
  echo; for f in cpuset.cpus.effective cpu.max memory.max memory.swap.max pids.max cgroup.controllers; do
    echo "$f: $(cat /sys/fs/cgroup/$f 2>/dev/null || echo n/a)"; done
  echo; cat /proc/meminfo | head -3; echo "net: $(ls /sys/class/net)"
  echo; mount | grep -E ' /source | /results | / | /tmp | /work ' || true
} > "$out/environment.txt" 2>&1
dpkg-query -W > "$out/packages.txt" 2>&1

{
  eff="$(cat /sys/fs/cgroup/cpuset.cpus.effective 2>/dev/null)"
  check cpuset "$([[ "$(expand "$eff")" == "$(expand "$want_cpus")" ]] && echo 1 || echo 0)" "effective=$eff wanted=$want_cpus"
  aff="$(awk '/Cpus_allowed_list/{print $2}' /proc/self/status)"
  check affinity "$([[ "$(expand "$aff")" == "$(expand "$want_cpus")" ]] && echo 1 || echo 0)" "Cpus_allowed_list=$aff"
  mem="$(cat /sys/fs/cgroup/memory.max)"; wantb="$(to_bytes "$want_mem")"
  check memory.max "$([[ "$mem" == "$wantb" ]] && echo 1 || echo 0)" "memory.max=$mem wanted=$wantb"
  swp="$(cat /sys/fs/cgroup/memory.swap.max 2>/dev/null || echo n/a)"
  check memory.swap.max "$([[ "$swp" == 0 ]] && echo 1 || echo 0)" "memory.swap.max=$swp (0 = no extra swap)"
  pids="$(cat /sys/fs/cgroup/pids.max)"
  check pids.max "$([[ "$pids" == "$want_pids" ]] && echo 1 || echo 0)" "pids.max=$pids"
  check non-root "$([[ "$(id -u)" != 0 ]] && echo 1 || echo 0)" "uid=$(id -u)"
  capeff="$(awk '/CapEff/{print $2}' /proc/self/status)"
  check no-capabilities "$([[ "$capeff" == 0000000000000000 ]] && echo 1 || echo 0)" "CapEff=$capeff"
  nnp="$(awk '/NoNewPrivs/{print $2}' /proc/self/status)"
  check no-new-privileges "$([[ "$nnp" == 1 ]] && echo 1 || echo 0)" "NoNewPrivs=$nnp"
  nets="$(ls /sys/class/net | tr '\n' ' ')"
  check network-none "$([[ "$nets" == "lo " ]] && echo 1 || echo 0)" "interfaces=$nets"
  check source-read-only "$(touch /source/.write_probe 2>/dev/null && echo 0 || echo 1)" "write to /source refused"
  check rootfs-read-only "$(touch /usr/.write_probe 2>/dev/null && echo 0 || echo 1)" "write to /usr refused"
  check results-writable "$(touch /results/env/.write_probe 2>/dev/null && rm -f /results/env/.write_probe && echo 1 || echo 0)" "/results writable"
  check no-docker-socket "$([[ ! -e /var/run/docker.sock && ! -e /run/docker.sock ]] && echo 1 || echo 0)" "no docker.sock"
} > "$out/checks.txt"
cat "$out/checks.txt"
! grep -q '^FAIL' "$out/checks.txt"
