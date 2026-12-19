"""Select Linux CPUs within the launcher's affinity and bound container resources."""
import argparse
import os
from pathlib import Path
import re


def expand(spec):
    result = set()
    for token in spec.split(","):
        if not re.fullmatch(r"[0-9]+(-[0-9]+)?", token):
            raise ValueError(f"invalid CPU list: {spec}")
        lo, _, hi = token.partition("-")
        first, last = int(lo), int(hi or lo)
        if first > last or last > 1048575:
            raise ValueError(f"invalid CPU range: {token}")
        result.update(range(first, last + 1))
    return result


def siblings(cpu):
    path = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
    return expand(path.read_text().strip()) if path.is_file() else {cpu}


def choose(profile, mode, accuracy, bench, pin, jobs, memory):
    allowed = os.sched_getaffinity(0)
    cores = sorted({min(siblings(c) & allowed) for c in allowed})
    if profile == "original":
        accuracy = accuracy or "0-7"
        bench = bench or "10,11"
        pin = pin or "10"
        jobs = jobs or "6"
    acc = expand(accuracy) if accuracy else set(cores[:4])
    pool = expand(bench) if bench else allowed
    if not (acc | pool) <= allowed:
        raise ValueError(f"requested CPUs outside affinity {sorted(allowed)}")
    cpu = int(pin) if pin else min(pool)
    if cpu not in pool:
        raise ValueError("benchmark pin must be in the benchmark cpuset")
    if not bench:
        pool &= siblings(cpu)
    if profile == "original" and pool != siblings(cpu):
        raise ValueError("original profile requires a complete SMT sibling group")
    workers = int(jobs) if jobs else min(len(acc), 2 if mode == "quick" else 4)
    if not 1 <= workers <= len(acc):
        raise ValueError("jobs must be between 1 and the accuracy cpuset size")
    ram = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    limit = Path("/sys/fs/cgroup/memory.max")
    if limit.is_file() and limit.read_text().strip().isdigit():
        ram = min(ram, int(limit.read_text()))
    if profile == "original":
        am, bm = 10, 4
    else:
        am, bm = (2, 2) if mode == "quick" else (4, 2)
    if memory:
        am = bm = int(memory)
    if min(am, bm) < 1 or max(am, bm) * 2**30 >= ram:
        raise ValueError("memory limit must be positive and below available RAM (GiB)")
    return (",".join(map(str, sorted(acc))), ",".join(map(str, sorted(pool))), cpu, workers,
            f"{am}g", f"{bm}g", len(acc))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("profile", choices=["portable", "original"])
    parser.add_argument("mode", choices=["quick", "full"])
    for arg in ("accuracy", "bench", "pin", "jobs", "memory"):
        parser.add_argument(arg)
    try:
        print(*choose(**vars(parser.parse_args())))
    except ValueError as error:
        parser.error(str(error))
