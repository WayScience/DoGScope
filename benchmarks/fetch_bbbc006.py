"""Pre-fetch the BBBC006 fields used by the benchmark (idempotent, parallel by plane)."""

from __future__ import annotations

import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, "benchmarks")
import datasets

N_FIELDS = 32


def sample_fields() -> list[tuple[str, int, int]]:
    """Every 24th of the 768 fields: spread over the plate and all count levels."""
    return datasets.bbbc006_fields()[:: 768 // N_FIELDS][:N_FIELDS]


if __name__ == "__main__":
    fields = sample_fields()

    def fetch(z: int) -> int:
        datasets.bbbc006_planes(z, fields)
        sys.stdout.write(f"plane {z:02d} done\n")
        sys.stdout.flush()
        return z

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(fetch, range(34)))
    sys.stdout.write("ALL DONE\n")
