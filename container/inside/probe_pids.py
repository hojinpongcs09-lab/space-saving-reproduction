"""Fork up to 200 sleeping children; under --pids-limit 64 forking must fail."""
import os
import signal
import time

children, error = [], None
for _ in range(200):
    try:
        pid = os.fork()
    except OSError as exc:  # EAGAIN when the pids cgroup limit is reached
        error = exc
        break
    if pid == 0:
        time.sleep(30)
        os._exit(0)
    children.append(pid)
print(f"forked={len(children)} error={error!r}")
for pid in children:
    os.kill(pid, signal.SIGKILL)
for pid in children:
    os.waitpid(pid, 0)
