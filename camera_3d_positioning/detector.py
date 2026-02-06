from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

from .models import Detection


class Detector(ABC):
    @abstractmethod
    def detect(self, camera_id: str, image=None) -> List[Detection]:
        raise NotImplementedError


class DemoCenterBoxDetector(Detector):
    """演示检测器：返回固定中心框，便于打通流程。"""

    def detect(self, camera_id: str, image=None) -> List[Detection]:
        if image is not None:
            h, w = image.shape[:2]
            bw, bh = max(40, int(w * 0.18)), max(40, int(h * 0.45))
            cx, cy = w // 2, h // 2
            x1, y1 = max(0, cx - bw // 2), max(0, cy - bh // 2)
            x2, y2 = min(w, cx + bw // 2), min(h, cy + bh // 2)
            box = [float(x1), float(y1), float(x2), float(y2)]
        else:
            box = [540.0, 220.0, 740.0, 860.0]

        return [
            Detection(
                label="person",
                confidence=0.6,
                bbox_xyxy=box,
                source_camera=camera_id,
            )
        ]


class ColorBlobDetector(Detector):
    """通过 HSV 颜色阈值提取目标框，适合快速联调（如红色标记球）。"""

    def __init__(
        self,
        label: str = "target",
        lower_hsv: Optional[List[int]] = None,
        upper_hsv: Optional[List[int]] = None,
        min_area: int = 100,
    ):
        self.label = label
        self.lower_hsv = lower_hsv or [0, 120, 70]
        self.upper_hsv = upper_hsv or [10, 255, 255]
        self.min_area = min_area

    def detect(self, camera_id: str, image=None) -> List[Detection]:
        if image is None:
            return []

        try:
            import cv2
            import numpy as np
        except ImportError as exc:
            raise RuntimeError("ColorBlobDetector 需要安装 opencv-python 与 numpy") from exc

        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(
            hsv,
            np.array(self.lower_hsv, dtype=np.uint8),
            np.array(self.upper_hsv, dtype=np.uint8),
        )

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return []

        c = max(contours, key=cv2.contourArea)
        area = cv2.contourArea(c)
        if area < self.min_area:
            return []

        x, y, w, h = cv2.boundingRect(c)
        return [
            Detection(
                label=self.label,
                confidence=min(1.0, float(area / max(1.0, image.shape[0] * image.shape[1])) * 20.0),
                bbox_xyxy=[float(x), float(y), float(x + w), float(y + h)],
                source_camera=camera_id,
            )
        ]
