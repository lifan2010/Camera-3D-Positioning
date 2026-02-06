from __future__ import annotations

import math
from typing import List


def vec_add(a: List[float], b: List[float]) -> List[float]:
    return [a[i] + b[i] for i in range(3)]


def vec_sub(a: List[float], b: List[float]) -> List[float]:
    return [a[i] - b[i] for i in range(3)]


def vec_scale(a: List[float], s: float) -> List[float]:
    return [a[i] * s for i in range(3)]


def dot(a: List[float], b: List[float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def norm(a: List[float]) -> float:
    return math.sqrt(max(0.0, dot(a, a)))


def normalize(a: List[float]) -> List[float]:
    n = norm(a)
    if n < 1e-9:
        return [0.0, 0.0, 0.0]
    return [a[0] / n, a[1] / n, a[2] / n]


def mat3_mul_vec3(m: List[List[float]], v: List[float]) -> List[float]:
    return [
        m[0][0] * v[0] + m[0][1] * v[1] + m[0][2] * v[2],
        m[1][0] * v[0] + m[1][1] * v[1] + m[1][2] * v[2],
        m[2][0] * v[0] + m[2][1] * v[1] + m[2][2] * v[2],
    ]


def solve_3x3(a: List[List[float]], b: List[float]) -> List[float]:
    m = [row[:] + [b[i]] for i, row in enumerate(a)]

    for col in range(3):
        pivot = max(range(col, 3), key=lambda r: abs(m[r][col]))
        if abs(m[pivot][col]) < 1e-12:
            raise ValueError("Singular matrix in 3D triangulation")
        m[col], m[pivot] = m[pivot], m[col]

        div = m[col][col]
        for k in range(col, 4):
            m[col][k] /= div

        for r in range(3):
            if r == col:
                continue
            factor = m[r][col]
            for k in range(col, 4):
                m[r][k] -= factor * m[col][k]

    return [m[0][3], m[1][3], m[2][3]]
