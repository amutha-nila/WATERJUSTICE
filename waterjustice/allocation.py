from __future__ import annotations

import math


def _gini(values):
    values = [float(v) for v in values]
    total = sum(values)
    if total <= 0:
        return 0.0
    values.sort()
    n = len(values)
    return sum((i + 1 - (n + 1) / 2) * v for i, v in enumerate(values)) / (n * sum(values))


def jains_index(values):
    values = [float(v) for v in values]
    if not values or sum(values) <= 0:
        return 0.0
    return (sum(values) ** 2) / (len(values) * sum(v * v for v in values))


def max_min_allocation(names, requirements, supply):
    if len(names) != len(requirements):
        raise ValueError("Names and requirements must have equal length.")
    if len(set(names)) != len(names):
        raise ValueError("Duplicate community names are not allowed.")
    if not names:
        raise ValueError("At least one community is required.")
    if any(r is None or r < 0 or not math.isfinite(r) for r in requirements):
        raise ValueError("Requirements must be finite and non-negative.")
    if supply is None or supply < 0 or not math.isfinite(supply):
        raise ValueError("Supply must be finite and non-negative.")
    remaining = float(supply)
    allocations = [0.0] * len(names)
    active = set(range(len(names)))
    requirements = [float(r) for r in requirements]
    if supply <= sum(requirements):
        # Water-filling: allocate equally by requirement-normalized capacity.
        while active and remaining > 1e-9:
            residual = [requirements[i] - allocations[i] for i in active]
            lowest = min(residual)
            candidates = [i for i in active if abs(residual[i] - lowest) < 1e-9]
            increment = remaining / len(candidates)
            for i in candidates:
                take = min(increment, residual[i])
                allocations[i] += take
                remaining -= take
                if residual[i] <= take + 1e-9:
                    active.remove(i)
    else:
        allocations = requirements[:]
        remaining = supply - sum(requirements)
    ratios = [allocations[i] / requirements[i] if requirements[i] else 0.0 for i in range(len(names))]
    unmet = [requirements[i] - allocations[i] for i in range(len(names))]
    rows = [{"community": names[i], "requirement_lpd": requirements[i], "allocation_lpd": allocations[i],
             "satisfaction_ratio": ratios[i], "unmet_requirement_lpd": unmet[i]} for i in range(len(names))]
    return {
        "rows": rows,
        "minimum_satisfaction": min(ratios) if ratios else 0.0,
        "jain_fairness": jains_index(ratios),
        "gini_inequality": _gini(ratios),
        "total_requirement_lpd": sum(requirements),
        "total_allocated_lpd": sum(allocations),
        "total_unmet_requirement_lpd": sum(unmet),
        "remaining_supply_lpd": remaining,
        "scenario_only": True,
        "warning": "HYPOTHETICAL SCENARIO — NOT VERIFIED AVAILABLE SUPPLY",
    }
