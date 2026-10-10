"""Task containers through the Docker API (Colima or Docker Desktop), with CPU and memory caps."""

from __future__ import annotations

import io
import math
import os
import shlex
import tarfile
import threading
import time
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath

import docker
import docker.errors

LABEL = "llm-second-opinion"
# The pid of the process that started the container: a run killed with SIGTERM skips its
# cleanup, and the next run removes what such a dead owner left (`remove_orphans`).
OWNER = "llm-second-opinion.owner"
# The largest file any process in a task container may write (RLIMIT_FSIZE): a runaway command
# output log once filled the host disk (109 GB). The writer gets SIGXFSZ past it.
MAX_FILE_BYTES = 4 * 2**30
# The offline gate (`Gate`): a Node image already used for the pi bundle, so nothing is pulled.
GATE_IMAGE = "node:24-bookworm-slim"
# Listens on one port and forwards each connection to the same port on the host.
_FORWARD = (
    'const net=require("net"),p=+process.argv[1];'
    'net.createServer(c=>{const u=net.connect(p,"host.docker.internal");'
    'c.pipe(u);u.pipe(c);c.on("error",()=>u.destroy());u.on("error",()=>c.destroy());})'
    '.listen(p,"0.0.0.0");'
)
# Exits 0 once something listens on the port (the forwarder above), 1 after ~10 s.
_LISTENING = (
    'const net=require("net"),p=+process.argv[1];let n=0;'
    'const t=()=>{const s=net.connect(p,"127.0.0.1",()=>{s.end();process.exit(0)});'
    's.on("error",()=>{if(++n>100)process.exit(1);setTimeout(t,100)})};t();'
)
# `timeout` exits 124 in coreutils and 143 (SIGTERM) in BusyBox; 137 if it had to SIGKILL.
_TIMEOUT_EXITS = {124, 137, 143}


@dataclass
class ExecResult:
    exit_code: int
    output: str
    timed_out: bool = False


class Container:
    """A running container that idles until commands are exec'd into it."""

    def __init__(self, handle: docker.models.containers.Container, gate: Gate | None = None):
        self._handle = handle
        self._gate = gate

    def allow_host_port(self, port: int) -> None:
        """Let an offline container reach this port on the host (no-op when online)."""
        if self._gate:
            self._gate.allow(port)

    def exec(
        self,
        command: str,
        workdir: str | None = None,
        timeout_s: float | None = None,
        env: dict[str, str] | None = None,
    ) -> ExecResult:
        """Run a shell command. Env is passed per exec, so secrets never enter the image config."""
        argv = ["sh", "-c", command]
        if timeout_s is not None:
            argv = ["timeout", str(max(1, math.ceil(timeout_s))), *argv]
        start = time.monotonic()
        code, output = self._handle.exec_run(argv, workdir=workdir, environment=env, demux=False)
        # The exit codes alone are ambiguous; a timeout also has to have used the full time.
        timed_out = (
            timeout_s is not None
            and code in _TIMEOUT_EXITS
            and time.monotonic() - start >= timeout_s
        )
        return ExecResult(code, (output or b"").decode(errors="replace"), timed_out)

    def write(self, path: str, data: str | bytes) -> None:
        data = data.encode() if isinstance(data, str) else data
        target = PurePosixPath(path)
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w") as tar:
            info = tarfile.TarInfo(target.name)
            info.size = len(data)
            info.mode = 0o644
            tar.addfile(info, io.BytesIO(data))
        self.exec(f"mkdir -p {shlex.quote(str(target.parent))}")
        self._handle.put_archive(str(target.parent), buf.getvalue())

    def read(self, path: str) -> str | None:
        """File contents, or None if it does not exist."""
        try:
            stream, _ = self._handle.get_archive(path)
        except docker.errors.NotFound:
            return None
        with tarfile.open(fileobj=io.BytesIO(b"".join(stream))) as tar:
            member = tar.extractfile(tar.getmembers()[0])
            return member.read().decode(errors="replace") if member else None

    def remove(self) -> None:
        try:
            self._handle.remove(force=True)
        except docker.errors.NotFound:
            pass


class Gate:
    """No internet for task containers. They join an internal network (no route out of it),
    where `host.docker.internal` names this gate container instead of the host. The gate is
    also on the default bridge and forwards only the ports `allow` opens to the same ports on
    the host: the metering proxy, a replay server. One per process, created on first use."""

    def __init__(self, client: docker.DockerClient):
        owner = str(os.getpid())
        name = f"{LABEL}-offline-{owner}"
        labels = {LABEL: name, OWNER: owner}
        self.network = client.networks.create(name, driver="bridge", internal=True, labels=labels)
        try:
            self._handle = client.containers.run(
                GATE_IMAGE, command=["sleep", "infinity"], entrypoint=[], detach=True, init=True,
                name=name, labels=labels, extra_hosts={"host.docker.internal": "host-gateway"},
            )  # fmt: skip
            self.network.connect(self._handle)
            self._handle.reload()
            self.ip = self._handle.attrs["NetworkSettings"]["Networks"][name]["IPAddress"]
        except BaseException:
            self.close()
            raise
        self._ports: set[int] = set()
        self._lock = threading.Lock()

    def allow(self, port: int) -> None:
        with self._lock:
            if port in self._ports:
                return
            self._handle.exec_run(["node", "-e", _FORWARD, str(port)], detach=True)
            code, out = self._handle.exec_run(["node", "-e", _LISTENING, str(port)])
            if code != 0:
                raise RuntimeError(f"offline gate: no forwarder on port {port}: {out[-300:]!r}")
            self._ports.add(port)

    def close(self) -> None:
        handle = getattr(self, "_handle", None)
        if handle is not None:
            try:
                handle.remove(force=True)
            except docker.errors.NotFound:
                pass
        try:
            self.network.remove()
        except docker.errors.NotFound:
            pass


class Runtime:
    def __init__(self, client: docker.DockerClient | None = None):
        self.client = client or docker.from_env()
        self._gate: Gate | None = None
        self._gate_lock = threading.Lock()

    def gate(self) -> Gate:
        """The process's offline gate, created on first use."""
        with self._gate_lock:
            if self._gate is None:
                self._ensure_image(GATE_IMAGE)
                self._gate = Gate(self.client)
            return self._gate

    def close(self) -> None:
        """Remove the offline gate and its network, if any."""
        with self._gate_lock:
            if self._gate is not None:
                self._gate.close()
                self._gate = None

    def start(
        self,
        image: str,
        cpus: float,
        memory_gb: float,
        name: str,
        volumes: Mapping[str, str] | None = None,
        offline: bool = False,
    ) -> Container:
        """A capped container idling on `sleep`; `volumes` maps volume names to read-only
        mount points. Offline, it reaches only the host ports the gate opens."""
        self._ensure_image(image)
        mounts = {v: {"bind": path, "mode": "ro"} for v, path in (volumes or {}).items()}
        gate = self.gate() if offline else None
        network = {"network": gate.network.name} if gate else {}
        handle = self.client.containers.run(
            image,
            command=["sleep", "infinity"],
            entrypoint=[],
            detach=True,
            init=True,
            nano_cpus=int(cpus * 1e9),
            mem_limit=int(memory_gb * 2**30),
            ulimits=[docker.types.Ulimit(name="fsize", soft=MAX_FILE_BYTES, hard=MAX_FILE_BYTES)],
            labels={LABEL: name, OWNER: str(os.getpid())},
            extra_hosts={"host.docker.internal": gate.ip if gate else "host-gateway"},
            volumes=mounts,
            **network,
        )
        return Container(handle, gate)

    def remove_orphans(self) -> list[str]:
        """Remove the containers and offline networks whose owner process is gone; their
        names (the LABEL)."""
        removed = []
        for c in self.client.containers.list(all=True, filters={"label": OWNER}):
            if not _alive(int(c.labels.get(OWNER) or 0)):
                c.remove(force=True)
                removed.append(c.labels.get(LABEL) or c.name)
        for n in self.client.networks.list(filters={"label": OWNER}):
            if not _alive(int((n.attrs.get("Labels") or {}).get(OWNER) or 0)):
                try:
                    n.remove()
                except docker.errors.APIError:
                    continue  # still in use
                removed.append(n.name)
        return removed

    def _ensure_image(self, image: str) -> None:
        try:
            self.client.images.get(image)
        except docker.errors.ImageNotFound:
            if image.startswith("sha256:"):
                raise RuntimeError(
                    f"image {image} not found: task images are local; a rebuilt image has a new "
                    "ID, so rebuild and validate again (`bench tasks build`, `bench tasks validate`)"
                ) from None
            self.client.images.pull(image)


def _alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:  # someone else's process
        return True
    return True
