"""Private check helpers for PYPOWER DC workflows."""
import math


def close_list(a, b, atol):
    return (a is not None and b is not None and len(a) == len(b)
            and all(math.isfinite(x) and abs(x - y) <= atol for x, y in zip(a, b)))
