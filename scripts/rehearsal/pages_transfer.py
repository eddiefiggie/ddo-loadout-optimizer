"""Offline rehearsal only. Inputs must be independently authenticated by the caller.

Run: python -m scripts.rehearsal.pages_transfer expected.json observed.json package.zip out.tar
Only a successful invocation in a fresh output directory admits the tar.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tarfile
import tempfile
import zipfile

from scripts.pages_site_manifest import site_manifest


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def safe_members(path):
    # Read plain tar headers without allowing extension headers to expand or rewrite names.
    names, files = set(), set()
    with path.open("rb") as stream:
        while True:
            header = stream.read(512)
            if header == bytes(512):
                tail = stream.read()
                if len(tail) < 512 or len(tail) % 512 or any(tail):
                    raise ValueError("invalid tar terminator")
                break
            member = tarfile.TarInfo.frombuf(header, "utf-8", "strict")
            if member.type not in (tarfile.REGTYPE, tarfile.AREGTYPE, tarfile.DIRTYPE):
                raise ValueError("unsupported tar entry")
            name = member.name.removeprefix("./")
            if member.isdir() and member.name in (".", "./"):
                name = "."
            elif (any(p in ("", ".", "..") for p in name.split("/"))
                  or "\\" in name or any(ord(c) < 32 for c in name)):
                raise ValueError("unsafe tar path")
            if name in names or len(names) >= 20000 or member.size < 0 or (member.isdir() and member.size):
                raise ValueError("invalid tar member")
            names.add(name)
            if member.isfile():
                files.add(name)
            stream.seek(((member.size + 511) // 512) * 512, os.SEEK_CUR)
    if any(str(parent) in files for name in names for parent in Path(name).parents):
        raise ValueError("tar file used as directory")


def verify(expected, observed, package, output):
    for key in ("repo", "path", "tree", "tested_sha", "run", "attempt", "artifact",
                "outer", "inner", "manifest"):
        value = expected.get(key)
        if key in ("run", "attempt", "artifact"):
            valid = type(value) is int and value > 0
        elif key in ("repo", "path"):
            valid = isinstance(value, str) and bool(value.strip())
        else:
            width = 40 if key in ("tree", "tested_sha") else 64
            valid = isinstance(value, str) and re.fullmatch(r"[0-9a-f]{%d}" % width, value)
        if not valid or type(observed.get(key)) is not type(value) or observed[key] != value:
            raise ValueError(f"invalid binding: {key}")
    if observed.get("expired") is not False:
        raise ValueError("artifact expired or unknown")
    verify_package(package, output, expected["outer"], expected["inner"], expected["manifest"])


def verify_package(package, output, outer_digest, inner_digest, manifest):
    limit = 256 * 1024 * 1024
    if package.stat().st_size > limit or sha(package) != outer_digest:
        raise ValueError("outer digest or size mismatch")
    with tempfile.TemporaryDirectory(dir=output.parent) as directory:
        inner = Path(directory) / "artifact.tar"
        with zipfile.ZipFile(package) as archive:
            if archive.namelist() != ["artifact.tar"] or archive.getinfo("artifact.tar").file_size > limit:
                raise ValueError("invalid outer archive")
            with archive.open("artifact.tar") as source, inner.open("xb") as dest:
                shutil.copyfileobj(source, dest)
        if sha(inner) != inner_digest:
            raise ValueError("inner digest mismatch")
        safe_members(inner)
        if site_manifest(inner, archive=True) != manifest:
            raise ValueError("site manifest mismatch")
        os.link(inner, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("expected", "observed", "package", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    try:
        verify(json.loads(args.expected.read_text()), json.loads(args.observed.read_text()),
               args.package, args.output)
    except (ValueError, OSError, TypeError, AttributeError, RuntimeError, tarfile.TarError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"FALLBACK: {exc}\n")
    print("Verified rehearsal tar")
