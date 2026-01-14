#!/usr/bin/env python3
import json
import os
import sys


def main():
    workspace_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    default_path = os.path.join(workspace_root, "src", "openarm_tools", "visual_input_demo.json")

    output_path = default_path
    if len(sys.argv) > 1:
        output_path = sys.argv[1]

    data = {
        "camera_target": [0.35, -0.15, 0.425],
        "handeye_rotation": [
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
            [0.0, 0.0, 1.0]
        ],
        "handeye_translation": [0.0, 0.0, 0.0]
    }

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(data, f, indent=2)

    print("Visual config written to:", output_path)


if __name__ == "__main__":
    main()

