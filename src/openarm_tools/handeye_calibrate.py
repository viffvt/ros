#!/usr/bin/env python3
import json
import os
import sys


def compute_rigid_transform(camera_points, robot_points):
    import numpy as np
    p = np.asarray(camera_points, dtype=float)
    q = np.asarray(robot_points, dtype=float)
    if p.shape != q.shape or p.ndim != 2 or p.shape[1] != 3:
        raise ValueError("camera_points and robot_points must be Nx3 arrays with the same shape")
    centroid_p = p.mean(axis=0)
    centroid_q = q.mean(axis=0)
    p_centered = p - centroid_p
    q_centered = q - centroid_q
    H = p_centered.T @ q_centered
    U, S, Vt = np.linalg.svd(H)
    R = Vt.T @ U.T
    if np.linalg.det(R) < 0:
        Vt[-1, :] *= -1
        R = Vt.T @ U.T
    t = centroid_q - R @ centroid_p
    return R, t


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    default_dataset = os.path.join(script_dir, "handeye_dataset.json")
    default_output = os.path.join(script_dir, "handeye_result.json")

    dataset_path = default_dataset
    output_path = default_output
    if len(sys.argv) > 1:
        dataset_path = sys.argv[1]
    if len(sys.argv) > 2:
        output_path = sys.argv[2]

    with open(dataset_path, "r") as f:
        data = json.load(f)
    camera_points = data["camera_points"]
    robot_points = data["robot_points"]

    R, t = compute_rigid_transform(camera_points, robot_points)

    import numpy as np
    p = np.asarray(camera_points, dtype=float)
    q = np.asarray(robot_points, dtype=float)
    q_pred = (R @ p.T).T + t
    residual = q - q_pred
    res_norm = np.linalg.norm(residual, axis=1)
    res_mm = res_norm * 1000.0

    result = {
        "handeye_rotation": R.tolist(),
        "handeye_translation": t.tolist(),
        "residual_mm_mean": float(np.mean(res_mm)),
        "residual_mm_std": float(np.std(res_mm)),
        "residual_mm_rms": float(np.sqrt(np.mean(res_mm ** 2)))
    }

    with open(output_path, "w") as f:
        json.dump(result, f, indent=2)

    print("Hand-eye calibration written to:", output_path)
    print("Mean residual mm:", result["residual_mm_mean"])
    print("Std residual mm:", result["residual_mm_std"])
    print("RMS residual mm:", result["residual_mm_rms"])


if __name__ == "__main__":
    main()

