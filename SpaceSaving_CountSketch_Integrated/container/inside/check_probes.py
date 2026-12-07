"""Interpret the enforcement probes written by run_experiments.sh (verify stage)."""
import pathlib
import re
import sys

env = pathlib.Path(sys.argv[1])
mem = (env / "probe_memory.log").read_text()
pids = (env / "probe_pids.log").read_text()
results = []
mem_exit = re.search(r"exit_code=(\d+)", mem)
results.append(("memory limit enforced (768 MiB alloc under 256 MiB limit killed)",
                "ALLOCATED" not in mem and mem_exit is not None and mem_exit.group(1) == "137"))
m = re.search(r"forked=(\d+)", pids)
results.append(("pids limit enforced (fork refused before 200 children under limit 64)",
                m is not None and int(m.group(1)) < 64))
lines = [f"{'PASS' if ok else 'FAIL'} {name}" for name, ok in results]
(env / "probe_checks.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
sys.exit(0 if all(ok for _, ok in results) else 1)
