from __future__ import annotations


def estimate_domestic_requirement(population: float, lpcd: float) -> float:
    if population is None or population <= 0:
        raise ValueError("Population must be positive.")
    if lpcd is None or lpcd <= 0:
        raise ValueError("LPCD must be positive.")
    return float(population) * float(lpcd)
