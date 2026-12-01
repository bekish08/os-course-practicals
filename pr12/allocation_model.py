#!/usr/bin/env python3
"""Small block-disk demonstration of contiguous, linked and indexed allocation."""
from dataclasses import dataclass

BLOCKS = 32


@dataclass
class Disk:
    owner: list[str | None]

    @classmethod
    def empty(cls) -> "Disk":
        return cls([None] * BLOCKS)

    def free_count(self) -> int:
        return self.owner.count(None)


def contiguous(d: Disk, name: str, count: int) -> list[int] | None:
    run = 0
    for start, value in enumerate(d.owner):
        run = run + 1 if value is None else 0
        if run == count:
            blocks = list(range(start - count + 1, start + 1))
            for b in blocks:
                d.owner[b] = name
            return blocks
    return None


def linked(d: Disk, name: str, count: int) -> list[int] | None:
    free = [i for i, value in enumerate(d.owner) if value is None]
    if len(free) < count:
        return None
    blocks = free[:count]
    for b in blocks:
        d.owner[b] = name
    return blocks  # order represents next-block pointers


def indexed(d: Disk, name: str, count: int) -> tuple[int, list[int]] | None:
    # One block is reserved for the index of data-block numbers.
    free = [i for i, value in enumerate(d.owner) if value is None]
    if len(free) < count + 1:
        return None
    index, *data = free[: count + 1]
    d.owner[index] = name + ":index"
    for b in data:
        d.owner[b] = name
    return index, data


def fragmentation(d: Disk) -> int:
    """Count distinct free extents; larger means more scattered free space."""
    extents = 0
    was_used = True
    for value in d.owner:
        if value is None and was_used:
            extents += 1
        was_used = value is not None
    return extents


def main() -> None:
    # Create holes to expose the contiguous method's external fragmentation.
    d = Disk.empty()
    for i in range(0, BLOCKS, 2):
        d.owner[i] = f"occupied{i}"
    print(f"Disk blocks: {BLOCKS}; free blocks: {d.free_count()}; free extents: {fragmentation(d)}")
    print("Request for 4 blocks:")
    print(" contiguous:", contiguous(d, "A", 4) or "fails: no four adjacent free blocks")
    print(" linked:    ", linked(d, "B", 4))
    print(" indexed:   ", indexed(d, "C", 4))
    print("\nAccess comparison for logical block k (n blocks in file):")
    print(" contiguous: O(1), physical = start + k; external fragmentation can prevent allocation")
    print(" linked:     O(k), follow k next-pointers; no contiguous extent required")
    print(" indexed:    O(1) to read index[k], plus index-block overhead; scattered blocks possible")


if __name__ == "__main__":
    main()
