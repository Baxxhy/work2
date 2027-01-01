"""One frozen Lite certificate and one code state, received as JSON on stdin.

Run each mode with a fresh testbed in a separate container. Only the image and
the checksum-verified V11 build archives are reused. No benchmark data loader,
model client, score writer, image pull, host bind mount or shared test fixture.
"""
from contextlib import contextmanager, redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import signal
import sys
import tarfile
import time
import traceback
from types import SimpleNamespace


HOME = Path.home()
BENCH = HOME / "Baxxhy/work2/benchmarks/SpecGuardBench"
QMX = HOME == Path("/home/qmx")
SOCKET = "unix:///run/user/1006/docker.sock" if QMX else "unix:///run/mutate-docker.sock"
ROOT = "/home/qmx/.local/share/docker" if QMX else "/root/lby-docker"
BUILDS = {
    "sha256:6f6d3d0b0d4e14808f16063410116070010b0c455761f6aa6dce53c890748fb5":
        "a6a0f1711cbaa25dd0e2d16f8670c0a7e11310094e108be48edae12395502c8a",
    "sha256:46f458b35d574ffa7be03c237b86c62903acec5e966ded7c064c1c5bda0d051f":
        "8ea701b7047b06e93e82f7286c21e88da500e2924d189565648d26934f5cfca2",
}
ACTIVATE = "source /opt/miniconda3/etc/profile.d/conda.sh && conda activate testbed && cd /testbed && "
DOTFILES = (
    "set -o pipefail; cd /testbed; test $(stat -c '%a:%u:%g' .) = 755:0:0; "
    "find . -maxdepth 1 -name '.*' ! -name . ! -name .git -print0 | "
    "LC_ALL=C sort -z | tar --sort=name -cf - --null -T -"
)


def sha(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode()).hexdigest()


def check(container, cmd):
    rc, data = container.exec_run(["/bin/bash", "-euc", cmd], workdir="/testbed")
    if rc != 0:
        raise RuntimeError((cmd[:80], rc, data[-1000:]))
    return data


@contextmanager
def isolated(client, job, mode):
    image_id = job["image"][1]
    opts = {} if QMX else dict(cpu_shares=48, nano_cpus=2 * 10**9, mem_limit="4g", memswap_limit="4g")
    if mode == "dotfiles":
        opts["read_only"] = True
    else:
        opts["tmpfs"] = {"/testbed": "size=2g,mode=0755,exec,nodev,nosuid"}
    if mode=="synthetic":opts["tmpfs"]["/root/my_repo"]="size=1m,mode=0755,nodev,nosuid"
    # create() by immutable ID cannot implicitly pull an image. The finite
    # lifetime also bounds a lost SSH worker's container if it is killed.
    c = client.containers.create(
        image_id, command=["sleep", "5400"], network_mode="none",
        user="root", working_dir="/testbed", detach=True,
        labels={"specduel.ohmain": "-".join([job["slot"], job["side"], mode])}, **opts,
    )
    try:
        c.start()
        c.reload()
        if c.attrs["Image"] != image_id or c.attrs["HostConfig"]["NetworkMode"] != "none":
            raise RuntimeError("unexpected container image or network")
        yield c
    finally:
        c.remove(force=True, v=True)


def put_files(container, files):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as archive:
        for name, value in files.items():
            data = value if isinstance(value, bytes) else value.encode()
            member = tarfile.TarInfo(name)
            member.size = len(data)
            archive.addfile(member, io.BytesIO(data))
    if not container.put_archive("/tmp", buf.getvalue()):
        raise RuntimeError("container upload failed")


def load_build(image_id):
    if image_id not in BUILDS:
        return None
    directory = Path(os.environ["RIPR_CACHE"]) / "build" / image_id.split(":")[1]
    meta = json.loads((directory / "ready.json").read_bytes())
    data = (directory / "build.tar").read_bytes()
    if meta["image"] != image_id or meta["sha256"] != BUILDS[image_id] or sha(data) != BUILDS[image_id]:
        raise ValueError("V11 build archive mismatch")
    return data


def restore(container, hidden, build, execute):
    # As in V11 ram.py and prebuilt.py, restore the original hidden files,
    # then copy the pristine source and stage any offline Meson build.
    put_files(container, {"hidden.tar": hidden})
    restored = check(container, "test $(stat -fc %T .) = tmpfs; "
                     "tar xf /tmp/hidden.tar; unlink /tmp/hidden.tar; " + DOTFILES)
    if restored != hidden:
        raise RuntimeError("hidden testbed files differ")
    copy = "cp -rp" if build is not None else "cp -r"
    rc, data = execute(container, ACTIVATE + copy + " /root/my_repo/* /testbed/", timeout=1500)
    if rc != 0:
        raise RuntimeError(("source restore", rc, data[-1000:]))
    if build is not None:
        put_files(container, {"native-build.tar": build})
        check(container, 'tar xf /tmp/native-build.tar; unlink /tmp/native-build.tar; '
              'export PATH=/opt/miniconda3/envs/testbed/bin:$PATH; set -- build/*/build.ninja; '
              'ninja -C "$(dirname "$1")" -j 2 >/tmp/ready.log 2>&1 || { tail /tmp/ready.log; exit 1; }')


