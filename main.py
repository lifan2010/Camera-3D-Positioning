from __future__ import annotations

import argparse
import json
from pathlib import Path

from camera_3d_positioning.models import Camera, Detection, Intrinsic
from camera_3d_positioning.pipeline import PositioningPipeline


def load_camera(item: dict) -> Camera:
    detections = None
    if "detections" in item and item["detections"] is not None:
        detections = [
            Detection(
                label=d["label"],
                confidence=float(d["confidence"]),
                bbox_xyxy=[float(v) for v in d["bbox_xyxy"]],
                target_id=d.get("target_id"),
            )
            for d in item["detections"]
        ]

    return Camera(
        camera_id=item["id"],
        position=[float(v) for v in item["position"]],
        rotation_wc=[[float(v) for v in row] for row in item["rotation_wc"]],
        intrinsic=Intrinsic(**item["intrinsic"]),
        detections=detections,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="目标识别 + 3D 定位 + 云台角度输出")
    parser.add_argument("--input", required=True, help="输入 JSON 路径")
    args = parser.parse_args()

    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
    cameras = [load_camera(c) for c in payload["cameras"]]
    gimbal_position = [float(v) for v in payload["gimbal_position"]]

    result = PositioningPipeline().run(cameras, gimbal_position)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
