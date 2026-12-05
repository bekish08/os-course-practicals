#!/usr/bin/env python3
"""Toy block disk comparing contiguous, linked and indexed file allocation."""
from dataclasses import dataclass

BLOCK_COUNT = 32


@dataclass
class Disk:
    blocks: list[str | None]

    @classmethod
    def empty(cls) -> "Disk":
        return cls([None] * BLOCK_COUNT)

    def free_blocks(self) -> list[int]:
        return [i for i, owner in enumerate(self.blocks) if owner is None]


def allocate_contiguous(disk: Disk, name: str, count: int) -> list[int] | None:
    run = 0
    for i, owner in enumerate(disk.blocks):
        run = run + 1 if owner is None else 0
        if run == count:
            result = list(range(i - count + 1, i + 1))
            for block in result:
                disk.blocks[block] = name
            return result
    return None


def allocate_linked(disk: Disk, name: str, count: int) -> list[int] | None:
    free = disk.free_blocks()
    if len(free) < count:
        return None
    result = free[:count]  # order is the chain of next-block pointers
    for block in result:
        disk.blocks[block] = name
    return result


def allocate_indexed(disk: Disk, name: str, count: int) -> tuple[int, list[int]] | None:
    free = disk.free_blocks()
    if len(free) < count + 1:  # one block stores the data-block numbers
        return None
    index, *data = free[: count + 1]
    disk.blocks[index] = f"{name}:index"
    for block in data:
        disk.blocks[block] = name
    return index, data


def main() -> None:
    disk = Disk.empty()
    # Fragment free space into single-block extents.
    for block in range(0, BLOCK_COUNT, 2):
        disk.blocks[block] = "existing"
    free = disk.free_blocks()
    print(f"Disk: {BLOCK_COUNT} blocks; free: {len(free)}; free extents: {len(free)}")
    print("Allocate a four-block file:")
    print("  contiguous:", allocate_contiguous(disk, "contiguous", 4) or "failed (no four-block extent)")
    print("  linked:    ", allocate_linked(disk, "linked", 4))
    print("  indexed:   ", allocate_indexed(disk, "indexed", 4))
    print("\nComparison:")
    print("  k-th block access: contiguous O(1), linked O(k), indexed O(1) via index[k].")
    print("  Append: contiguous may need relocation; linked adds a block and pointer; indexed adds a block and updates the index.")
    print("  Fragmentation: contiguous requires one free extent; linked/indexed accept scattered free blocks.")


if __name__ == "__main__":
    main()
