#!/usr/bin/env python3
"""Replace same-content regular files with hard links (within one filesystem)."""
import argparse
import hashlib
import os
from pathlib import Path


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path, help="directory to scan recursively")
    p.add_argument("--apply", action="store_true", help="replace duplicates; default is dry-run")
    args = p.parse_args()
    root = args.root.resolve(strict=True)
    if not root.is_dir():
        p.error("root must be a directory")

    # Size bucket avoids hashing files that cannot be duplicates.
    buckets: dict[int, list[Path]] = {}
    for current, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = [d for d in dirs if not (Path(current) / d).is_symlink()]
        for name in files:
            path = Path(current) / name
            try:
                if path.is_symlink() or not path.is_file():
                    continue
                buckets.setdefault(path.stat().st_size, []).append(path)
            except OSError as e:
                print(f"SKIP {path}: {e}")

    seen: dict[tuple[int, str], Path] = {}
    saved = 0
    for size, paths in buckets.items():
        if len(paths) < 2:
            continue
        for path in sorted(paths):
            try:
                key = (size, digest(path))
                first = seen.get(key)
                if first is None:
                    seen[key] = path
                    continue
                # Already hard-linked files need no action and no extra savings.
                if os.path.samefile(first, path):
                    continue
                print(f"DUPLICATE {path} -> {first}")
                if args.apply:
                    # os.replace is atomic; temp link is created in target's directory.
                    temp = path.with_name(path.name + f".dedup-{os.getpid()}")
                    try:
                        os.link(first, temp)
                        os.replace(temp, path)
                    finally:
                        if temp.exists() or temp.is_symlink():
                            temp.unlink()
                    saved += size
            except OSError as e:
                print(f"SKIP {path}: {e}")
    print(f"Potential/actual space saved: {saved} bytes" + (" (dry-run; use --apply to change files)" if not args.apply else ""))


if __name__ == "__main__":
    main()
