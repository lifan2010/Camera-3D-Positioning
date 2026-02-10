from __future__ import annotations

import math
from typing import Iterable, List, Tuple

from .math3d import dot, mat3_mul_vec3, normalize, solve_3x3
from .models import Camera


def pixel_to_world_ray(camera: Camera, uv: List[float]) -> Tuple[List[float], List[float]]:
    x = (uv[0] - camera.intrinsic.cx) / camera.intrinsic.fx
    y = (uv[1] - camera.intrinsic.cy) / camera.intrinsic.fy
    ray_cam = normalize([x, y, 1.0])
    ray_world = normalize(mat3_mul_vec3(camera.rotation_wc, ray_cam))
    return list(camera.position), ray_world


def triangulate_rays(origins: Iterable[List[float]], directions: Iterable[List[float]]) -> List[float]:
    origins = [list(o) for o in origins]
    directions = [normalize(list(d)) for d in directions]

    a = [[0.0, 0.0, 0.0] for _ in range(3)]
    b = [0.0, 0.0, 0.0]

    for o, d in zip(origins, directions):
        proj = [
            [1.0 - d[0] * d[0], -d[0] * d[1], -d[0] * d[2]],
            [-d[1] * d[0], 1.0 - d[1] * d[1], -d[1] * d[2]],
            [-d[2] * d[0], -d[2] * d[1], 1.0 - d[2] * d[2]],
        ]
        for i in range(3):
            for j in range(3):
                a[i][j] += proj[i][j]
            b[i] += dot(proj[i], o)

    return solve_3x3(a, b)


def estimate_depth_from_height(pixel_height: float, fy: float, real_height_m: float) -> float:
    return (fy * real_height_m) / max(pixel_height, 1e-6)


def yaw_pitch_from_vector(vec: List[float]) -> Tuple[float, float, float]:
    dist = math.sqrt(vec[0] * vec[0] + vec[1] * vec[1] + vec[2] * vec[2])
    if dist < 1e-9:
        return 0.0, 0.0, 0.0
    v = [vec[0] / dist, vec[1] / dist, vec[2] / dist]
    yaw = math.degrees(math.atan2(v[1], v[0]))
    pitch = math.degrees(math.atan2(v[2], math.hypot(v[0], v[1])))
    return yaw, pitch, dist
