from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List

from .models import Detection


class Detector(ABC):
    @abstractmethod
    def detect(self, camera_id: str) -> List[Detection]:
        raise NotImplementedError


class DemoCenterBoxDetector(Detector):
    """演示检测器：返回固定中心框，便于打通流程。"""

    def detect(self, camera_id: str) -> List[Detection]:
        return [
            Detection(
                label="person",
                confidence=0.6,
                bbox_xyxy=[540.0, 220.0, 740.0, 860.0],
                source_camera=camera_id,
            )
        ]
