from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class Intrinsic:
    fx: float
    fy: float
    cx: float
    cy: float


@dataclass
class Detection:
    label: str
    confidence: float
    bbox_xyxy: List[float]
    source_camera: Optional[str] = None
    target_id: Optional[str] = None

    @property
    def center(self) -> List[float]:
        x1, y1, x2, y2 = self.bbox_xyxy
        return [(x1 + x2) * 0.5, (y1 + y2) * 0.5]

    @property
    def height(self) -> float:
        return float(max(1e-6, self.bbox_xyxy[3] - self.bbox_xyxy[1]))


@dataclass
class Camera:
    camera_id: str
    position: List[float]
    rotation_wc: List[List[float]]
    intrinsic: Intrinsic
    detections: Optional[List[Detection]] = None


@dataclass
class Target3D:
    label: str
    confidence: float
    position_world: List[float]
    used_cameras: List[str]
    target_id: Optional[str] = None
    bboxes_by_camera: Optional[Dict[str, List[float]]] = None


@dataclass
class GimbalCommand:
    label: str
    direction_vector: List[float]
    yaw_deg: float
    pitch_deg: float
    distance: float
    target_id: Optional[str] = None


DEFAULT_TARGET_PRIOR_HEIGHT_M: Dict[str, float] = {
    "person": 1.70,
    "car": 1.45,
    "bicycle": 1.05,
    "drone": 0.30,
}
