# Camera 3D Positioning

支持普通相机（单机位/多机位）的目标识别与 3D 定位，并根据 3D 云台坐标计算云台转向和角度（偏航/俯仰）。

## 设计说明

### 已覆盖能力
- 单机位：基于目标先验尺寸 + 成像几何估算目标深度并回投到世界坐标。
- 多机位：基于多相机观测射线最小二乘求交（triangulation）得到目标 3D 坐标。
- 云台控制：根据云台坐标与目标 3D 坐标输出方向向量、偏航角、俯仰角、距离。
- 目标识别：提供可插拔检测器接口（`Detector`），内置一个演示检测器（中心框模拟），便于后续接 YOLO / OpenCV DNN / TensorRT。

### 未明确需求的工程决策
- 坐标系采用右手系：`x` 向前，`y` 向右，`z` 向上。
- 角度单位默认输出为度（可改弧度）。
- 若只有单相机，需为目标类别提供“真实高度先验”（例如人 1.7m），否则无法仅凭单帧恢复绝对深度。
- 多相机要求提供每个相机外参（旋转矩阵 `R_wc` 与位置 `t_wc`）和内参（`fx, fy, cx, cy`）。
- 多目标场景建议为每个检测提供 `target_id`，用于跨机位正确关联同一目标。

## 快速开始

```bash
python main.py --input examples/sample_multi_camera.json
```

## 输入 JSON 样例

见 `examples/sample_single_camera.json` 和 `examples/sample_multi_camera.json`。

核心字段：
- `cameras`: 相机列表，每个相机至少包含
  - `id`
  - `position`: `[x,y,z]`
  - `rotation_wc`: 3x3，表示相机坐标到世界坐标旋转
  - `intrinsic`: `{fx, fy, cx, cy}`
  - `detections`（可选，若不提供则使用内置检测器）
    - `label` / `confidence` / `bbox_xyxy`
    - `target_id`（可选，建议多目标时提供）
- `gimbal_position`: `[x,y,z]`

## 输出

输出 JSON 包含：
- `recognized_targets`: 识别到的目标（类别、置信度、可用相机、各机位 bbox）
- `targets_3d`: 每个目标的世界坐标
- `gimbal_commands`: 每个目标对应的云台方向向量、偏航角、俯仰角、距离

## 测试

```bash
python -m unittest discover -s tests -v
```
