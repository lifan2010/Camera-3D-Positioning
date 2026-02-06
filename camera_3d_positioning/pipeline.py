from __future__ import annotations

from collections import defaultdict
from typing import Dict, List, Optional, Tuple

from .detector import DemoCenterBoxDetector, Detector
from .geometry import (
    estimate_depth_from_height,
    pixel_to_world_ray,
    triangulate_rays,
    yaw_pitch_from_vector,
)
from .math3d import normalize, vec_add, vec_scale, vec_sub
from .models import Camera, DEFAULT_TARGET_PRIOR_HEIGHT_M, Detection, GimbalCommand, Target3D


class PositioningPipeline:
    def __init__(self, detector: Optional[Detector] = None):
        self.detector = detector or DemoCenterBoxDetector()

    def _group_key(self, det: Detection) -> str:
        return f"{det.label}:{det.target_id}" if det.target_id else det.label

    def _collect_detections(
        self,
        cameras: List[Camera],
        camera_images: Optional[Dict[str, object]] = None,
    ) -> Dict[str, List[Tuple[Camera, Detection]]]:
        grouped: Dict[str, List[Tuple[Camera, Detection]]] = defaultdict(list)
        for cam in cameras:
            image = (camera_images or {}).get(cam.camera_id)
            detections = cam.detections if cam.detections is not None else self.detector.detect(cam.camera_id, image=image)
            for det in detections:
                det.source_camera = cam.camera_id
                grouped[self._group_key(det)].append((cam, det))
        return grouped

    def estimate_targets_3d(
        self,
        cameras: List[Camera],
        camera_images: Optional[Dict[str, object]] = None,
    ) -> List[Target3D]:
        grouped = self._collect_detections(cameras, camera_images=camera_images)
        targets: List[Target3D] = []

        for _, obs in grouped.items():
            first_det = obs[0][1]
            label = first_det.label
            target_id = first_det.target_id
            bboxes_by_camera = {cam.camera_id: det.bbox_xyxy for cam, det in obs}

            if len(obs) >= 2:
                origins, dirs, confs, cam_ids = [], [], [], []
                for cam, det in obs:
                    o, d = pixel_to_world_ray(cam, det.center)
                    origins.append(o)
                    dirs.append(d)
                    confs.append(det.confidence)
                    cam_ids.append(cam.camera_id)
                pos = triangulate_rays(origins, dirs)
                targets.append(
                    Target3D(
                        label=label,
                        confidence=sum(confs) / len(confs),
                        position_world=pos,
                        used_cameras=cam_ids,
                        target_id=target_id,
                        bboxes_by_camera=bboxes_by_camera,
                    )
                )
            else:
                cam, det = obs[0]
                real_h = DEFAULT_TARGET_PRIOR_HEIGHT_M.get(label, 1.0)
                depth = estimate_depth_from_height(det.height, cam.intrinsic.fy, real_h)
                origin, direction = pixel_to_world_ray(cam, det.center)
                pos = vec_add(origin, vec_scale(direction, depth))
                targets.append(
                    Target3D(
                        label=label,
                        confidence=det.confidence,
                        position_world=pos,
                        used_cameras=[cam.camera_id],
                        target_id=target_id,
                        bboxes_by_camera=bboxes_by_camera,
                    )
                )

        return targets

    def compute_gimbal_commands(self, targets: List[Target3D], gimbal_position: List[float]) -> List[GimbalCommand]:
        commands: List[GimbalCommand] = []
        for t in targets:
            vec = vec_sub(t.position_world, gimbal_position)
            yaw, pitch, dist = yaw_pitch_from_vector(vec)
            direction = normalize(vec)
            commands.append(
                GimbalCommand(
                    label=t.label,
                    direction_vector=direction,
                    yaw_deg=yaw,
                    pitch_deg=pitch,
                    distance=dist,
                    target_id=t.target_id,
                )
            )
        return commands

    def run(
        self,
        cameras: List[Camera],
        gimbal_position: List[float],
        camera_images: Optional[Dict[str, object]] = None,
    ) -> dict:
        targets = self.estimate_targets_3d(cameras, camera_images=camera_images)
        commands = self.compute_gimbal_commands(targets, gimbal_position)
        return {
            "recognized_targets": [
                {
                    "label": t.label,
                    "target_id": t.target_id,
                    "confidence": t.confidence,
                    "used_cameras": t.used_cameras,
                    "bboxes_by_camera": t.bboxes_by_camera,
                }
                for t in targets
            ],
            "targets_3d": [
                {
                    "label": t.label,
                    "target_id": t.target_id,
                    "position_world": t.position_world,
                }
                for t in targets
            ],
            "gimbal_commands": [
                {
                    "label": c.label,
                    "target_id": c.target_id,
                    "direction_vector": c.direction_vector,
                    "yaw_deg": c.yaw_deg,
                    "pitch_deg": c.pitch_deg,
                    "distance": c.distance,
                }
                for c in commands
            ],
        }
