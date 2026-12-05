#!/usr/bin/env python3
"""Replace equal non-empty files with hard links, preserving metadata constraints."""
import hashlib
import os
import sys
from pathlib import Path


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main(root_arg: str) -> None:
    root = Path(root_arg).resolve(strict=True)
    if not root.is_dir():
        raise ValueError(f"not a directory: {root}")

    candidates: dict[tuple[int, int, int, int, str], Path] = {}
    saved = 0
    for directory, dirnames, filenames in os.walk(root, followlinks=False):
        current = Path(directory)
        dirnames[:] = [name for name in dirnames if not (current / name).is_symlink()]
        for name in filenames:
            path = current / name
            try:
                if path.is_symlink() or not path.is_file():
                    continue
                before = path.stat(follow_symlinks=False)
                if before.st_size == 0:
                    continue
                digest = file_hash(path)
                after = path.stat(follow_symlinks=False)
                if (before.st_size, before.st_mtime_ns, before.st_ino) != (
                    after.st_size,
                    after.st_mtime_ns,
                    after.st_ino,
                ):
                    print(f"SKIP {path}: file changed during hashing")
                    continue
                key = (after.st_size, after.st_mode & 0o7777, after.st_uid, after.st_gid, digest)
                first = candidates.get(key)
                if first is None:
                    candidates[key] = path
                    continue
                if os.path.samefile(first, path):
                    continue

                # Create the link beside the duplicate and atomically replace its name.
                temp = path.with_name(f".{path.name}.dedup-{os.getpid()}")
                try:
                    if temp.exists() or temp.is_symlink():
                        temp.unlink()
                    os.link(first, temp)
                    os.replace(temp, path)
                finally:
                    if temp.exists() or temp.is_symlink():
                        temp.unlink()
                # Only count blocks that became unreferenced after replacement.
                if after.st_nlink == 1:
                    saved += after.st_size
                print(f"LINK {path} -> {first}")
            except OSError as error:
                print(f"SKIP {path}: {error}", file=sys.stderr)
    print(f"Saved: {saved} bytes")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: python3 dedup.py DIRECTORY", file=sys.stderr)
        sys.exit(1)
    try:
        main(sys.argv[1])
    except (OSError, ValueError) as error:
        print(f"dedup.py: {error}", file=sys.stderr)
        sys.exit(1)
