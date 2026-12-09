"""Hash regular site files or the uploaded Pages tar without extracting or executing it."""
import argparse
import hashlib
from pathlib import Path
import tarfile


def site_manifest(source, archive=False):
    files = {}

    def add(name, stream):
        if name in files or any(p in ("", ".", "..") for p in name.split("/")):
            raise ValueError(f"invalid or repeated site path: {name!r}")
        files[name] = hashlib.file_digest(stream, "sha256").hexdigest()

    if archive:
        with tarfile.open(source, "r:") as tar:
            for member in tar:
                if member.isdir():
                    continue
                if not member.isfile():
                    raise ValueError(f"unsupported Pages tar entry: {member.name!r}")
                with tar.extractfile(member) as stream:
                    add(member.name.removeprefix("./"), stream)
    else:
        for path in Path(source).rglob("*"):
            if path.is_symlink():
                raise ValueError(f"unsupported site symlink: {path}")
            if path.is_file():
                with path.open("rb") as stream:
                    add(path.relative_to(source).as_posix(), stream)

    if "index.html" not in files or "data/items.json" not in files:
        raise ValueError("incomplete site")
    digest = hashlib.sha256()
    for name in sorted(files, key=lambda n: n.encode()):
        digest.update(f"{files[name]}  web/{name}\n".encode())
    return digest.hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("--archive", action="store_true")
    args = parser.parse_args()
    print(site_manifest(args.source, args.archive))
