"""Install the pinned official Node distribution without npm lifecycle scripts."""

from hashlib import sha256
import io
from pathlib import Path
import platform
import tarfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
VERSION = "26.15.0"
BUILDS = {
    ("Darwin", "arm64"): (
        "darwin-arm64.tar.gz",
        "6de622de10ad1bd66a25d6d5d9cef09aafc9b9985a79e83dfa0d52f0c93be406",
    ),
    ("Darwin", "x86_64"): (
        "darwin-x64.tar.gz",
        "4cb7bb2d4757f21159359588d340a77df31c6055af4948e0891de910474f7f06",
    ),
    ("Linux", "x86_64"): (
        "linux-x64.tar.xz",
        "8cca2e7a67e8e7d21ba7929638b18c5ad1c77a3229c1105b687dd1522b7c3fc6",
    ),
    ("Linux", "aarch64"): (
        "linux-arm64.tar.xz",
        "9e5b85bcf94d014fa1790a3215f9d72974ad5832fa9f9b9459fa01d415fd30af",
    ),
}


def runtime_directory() -> Path:
    build, _ = BUILDS[(platform.system(), platform.machine())]
    name = build.removesuffix(".tar.gz").removesuffix(".tar.xz")
    return ROOT / ".tools-ci/runtime" / f"node-v{VERSION}-{name}"


def install() -> Path:
    if (ROOT / ".node-version").read_text().strip() != VERSION:
        raise RuntimeError(
            "Update the official Node archive checksums with .node-version"
        )
    target = runtime_directory()
    if (target / "bin/node").is_file():
        return target
    build, expected = BUILDS[(platform.system(), platform.machine())]
    url = f"https://nodejs.org/dist/v{VERSION}/node-v{VERSION}-{build}"
    with urlopen(url, timeout=60) as response:
        archive = response.read()
    if sha256(archive).hexdigest() != expected:
        raise RuntimeError("Official Node archive checksum does not match")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:*") as source:
        source.extractall(target.parent, filter="data")
    return target
