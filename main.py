from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List

from camera_3d_positioning.detector import ColorBlobDetector, DemoCenterBoxDetector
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


def parse_vec3(text: str) -> List[float]:
    values = [float(v.strip()) for v in text.split(",")]
    if len(values) != 3:
        raise ValueError("gimbal-position 需要 x,y,z 三个数")
    return values


def build_detector(name: str):
    if name == "demo":
        return DemoCenterBoxDetector()
    if name == "color_blob":
        return ColorBlobDetector()
    raise ValueError(f"不支持 detector: {name}")


def run_from_json_input(input_path: str) -> dict:
    payload = json.loads(Path(input_path).read_text(encoding="utf-8"))
    cameras = [load_camera(c) for c in payload["cameras"]]
    gimbal_position = [float(v) for v in payload["gimbal_position"]]
    return PositioningPipeline().run(cameras, gimbal_position)


def run_from_media(media_path: str, camera_path: str, gimbal_position: List[float], detector_name: str, is_video: bool) -> dict:
    try:
        import cv2
    except ImportError as exc:
        raise RuntimeError("媒体输入模式需要安装 opencv-python") from exc

    camera_payload = json.loads(Path(camera_path).read_text(encoding="utf-8"))
    cam = load_camera(camera_payload)
    cam.detections = None

    detector = build_detector(detector_name)
    pipe = PositioningPipeline(detector=detector)

    if is_video:
        cap = cv2.VideoCapture(media_path)
        if not cap.isOpened():
            raise RuntimeError(f"无法打开视频: {media_path}")

        frames = []
        frame_idx = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            frame_idx += 1
            out = pipe.run([cam], gimbal_position, camera_images={cam.camera_id: frame})
            out["frame_index"] = frame_idx
            frames.append(out)
        cap.release()
        return {"mode": "video", "camera_id": cam.camera_id, "results": frames}

    frame = cv2.imread(media_path)
    if frame is None:
        raise RuntimeError(f"无法读取图片: {media_path}")
    out = pipe.run([cam], gimbal_position, camera_images={cam.camera_id: frame})
    return {"mode": "image", "camera_id": cam.camera_id, "result": out}


def main() -> None:
    parser = argparse.ArgumentParser(description="目标识别 + 3D 定位 + 云台角度输出")
    parser.add_argument("--input", help="输入 JSON 路径（包含相机和可选 detections）")
    parser.add_argument("--image", help="图片路径（需搭配 --camera-config）")
    parser.add_argument("--video", help="视频路径（需搭配 --camera-config）")
    parser.add_argument("--camera-config", help="单机位相机配置 JSON")
    parser.add_argument("--gimbal-position", default="0,0,0", help="云台坐标 x,y,z")
    parser.add_argument("--detector", choices=["demo", "color_blob"], default="demo", help="媒体模式下检测器")
    args = parser.parse_args()

    selected = [bool(args.input), bool(args.image), bool(args.video)]
    if sum(selected) != 1:
        raise ValueError("必须且仅能选择一种输入：--input / --image / --video")

    if args.input:
        result = run_from_json_input(args.input)
    else:
        if not args.camera_config:
            raise ValueError("媒体模式需要 --camera-config")
        gimbal = parse_vec3(args.gimbal_position)
        result = run_from_media(
            media_path=args.image or args.video,
            camera_path=args.camera_config,
            gimbal_position=gimbal,
            detector_name=args.detector,
            is_video=bool(args.video),
        )

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
