#!/usr/bin/env python3
"""Build and publish the Dwengo ESP32 Boards Manager package.

  release.py build   upstream arduino-esp32 + the esp32/ overlay
                     -> dist/dwengo-esp32-<version>.tar.bz2
  release.py index   add that archive and its tools to
                     package_dwengo_esp32_index.json

Versions and the tool list come from release.json.
"""

import argparse
import hashlib
import json
import shutil
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OVERLAY = ROOT / "esp32"
BUILD = ROOT / "build"
DIST = ROOT / "dist"
INDEX = ROOT / "package_dwengo_esp32_index.json"

PACKAGER = "dwengo"
ARCHITECTURE = "esp32"
PLATFORM_NAME = "Dwengo ESP32 Boards"


def load_release():
    return json.loads((ROOT / "release.json").read_text())


def fetch(url):
    with urllib.request.urlopen(url) as response:
        return response.read()


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def upstream_package(release):
    index = json.loads(fetch(release["upstream"]["index"]))
    package = next(p for p in index["packages"] if p["name"] == "esp32")
    version = release["upstream"]["version"]
    for platform in package["platforms"]:
        if platform["architecture"] == "esp32" and platform["version"] == version:
            return package, platform
    sys.exit(f"arduino-esp32 {version} is not in {release['upstream']['index']}")


def board_names():
    names = []
    for line in (OVERLAY / "boards.txt").read_text().splitlines():
        key, _, value = line.partition("=")
        if key.count(".") == 1 and key.endswith(".name"):
            names.append(value.strip())
    return names


def extract_zip(archive, dest):
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            path = z.extract(info, dest)
            mode = info.external_attr >> 16
            if mode and not info.is_dir():
                Path(path).chmod(mode & 0o777)


def build(args):
    release = load_release()
    version = release["version"]
    _, upstream = upstream_package(release)

    # Upstream archive, cached and checked against the upstream index
    cached = BUILD / "cache" / upstream["archiveFileName"]
    expected = upstream["checksum"].split(":", 1)[1].lower()
    if not cached.exists() or sha256(cached) != expected:
        print(f"downloading {upstream['url']}")
        cached.parent.mkdir(parents=True, exist_ok=True)
        cached.write_bytes(fetch(upstream["url"]))
        if sha256(cached) != expected:
            sys.exit(f"{cached.name}: checksum does not match the upstream index")

    name = f"dwengo-esp32-{version}"
    stage = BUILD / name
    unpack = BUILD / "unpack"
    for path in (stage, unpack):
        shutil.rmtree(path, ignore_errors=True)
    extract_zip(cached, unpack)
    (top,) = unpack.iterdir()
    top.rename(stage)
    unpack.rmdir()

    # Overlay: our boards and variants only, extra libraries
    shutil.copy2(OVERLAY / "boards.txt", stage / "boards.txt")
    shutil.rmtree(stage / "variants")
    shutil.copytree(OVERLAY / "variants", stage / "variants")
    for library in sorted((OVERLAY / "libraries").iterdir()):
        target = stage / "libraries" / library.name
        if target.exists():
            sys.exit(f"library {library.name} already exists upstream")
        shutil.copytree(library, target)

    platform_txt = stage / "platform.txt"
    lines = platform_txt.read_text().splitlines(keepends=True)
    for i, line in enumerate(lines):
        if line.startswith("name="):
            lines[i] = f"name={PLATFORM_NAME}\n"
        elif line.startswith("version="):
            lines[i] = f"version={version}\n"
    platform_txt.write_text("".join(lines))

    license_url = release["upstream"]["license"].format(version=release["upstream"]["version"])
    (stage / "LICENSE.md").write_bytes(fetch(license_url))

    DIST.mkdir(exist_ok=True)
    archive = DIST / f"{name}.tar.bz2"
    with tarfile.open(archive, "w:bz2") as tar:
        tar.add(stage, arcname=name)

    meta = {
        "version": version,
        "archiveFileName": archive.name,
        "checksum": f"SHA-256:{sha256(archive)}",
        "size": str(archive.stat().st_size),
    }
    (DIST / f"{name}.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(json.dumps(meta, indent=2))


def index(args):
    release = load_release()
    version = release["version"]
    meta_path = DIST / f"dwengo-esp32-{version}.json"
    if not meta_path.exists():
        sys.exit(f"{meta_path} not found, run 'release.py build' first")
    meta = json.loads(meta_path.read_text())

    org, repo = release["github"]["org"], release["github"]["repo"]
    website = f"https://github.com/{org}/{repo}"
    url_base = args.url_base or f"{website}/releases/download/{version}"

    upstream_pkg, upstream = upstream_package(release)
    wanted = {d["name"]: d["version"] for d in upstream["toolsDependencies"] if d["name"] in release["tools"]}
    missing = set(release["tools"]) - set(wanted)
    if missing:
        sys.exit(f"not tool dependencies of arduino-esp32 {upstream['version']}: {', '.join(sorted(missing))}")
    tools = [t for t in upstream_pkg["tools"] if wanted.get(t["name"]) == t["version"]]

    output = Path(args.output) if args.output else INDEX
    if output.exists():
        data = json.loads(output.read_text())
    else:
        data = {"packages": [{
            "name": PACKAGER,
            "maintainer": "Dwengo",
            "websiteURL": website,
            "email": "opensource@dwengo.org",
            "help": {"online": website},
            "platforms": [],
            "tools": [],
        }]}
    package = next(p for p in data["packages"] if p["name"] == PACKAGER)

    platform = {
        "name": PLATFORM_NAME,
        "architecture": ARCHITECTURE,
        "version": version,
        "category": "Contributed",
        "help": {"online": website},
        "url": f"{url_base.rstrip('/')}/{meta['archiveFileName']}",
        "archiveFileName": meta["archiveFileName"],
        "checksum": meta["checksum"],
        "size": meta["size"],
        "boards": [{"name": n} for n in board_names()],
        "toolsDependencies": [{"packager": PACKAGER, "name": t["name"], "version": t["version"]} for t in tools],
    }
    package["platforms"] = [p for p in package["platforms"]
                            if not (p["architecture"] == ARCHITECTURE and p["version"] == version)]
    package["platforms"].insert(0, platform)

    known = {(t["name"], t["version"]) for t in package["tools"]}
    package["tools"].extend(t for t in tools if (t["name"], t["version"]) not in known)

    output.write_text(json.dumps(data, indent=2) + "\n")
    print(f"{output}: {PLATFORM_NAME} {version} -> {platform['url']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("build", help="build the platform archive").set_defaults(func=build)
    p = sub.add_parser("index", help="add the archive to the package index")
    p.add_argument("--url-base", help="where the archive is downloaded from (default: the GitHub release)")
    p.add_argument("--output", help=f"index file to write (default: {INDEX.name})")
    p.set_defaults(func=index)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
