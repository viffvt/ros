#!/usr/bin/env python3
import json
import os
import sys
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import PoseStamped
from moveit_msgs.srv import GetPositionIK
from builtin_interfaces.msg import Duration


def apply_handeye_transform(point_cam, rotation, translation):
    x, y, z = point_cam
    rx0 = rotation[0][0] * x + rotation[0][1] * y + rotation[0][2] * z + translation[0]
    ry0 = rotation[1][0] * x + rotation[1][1] * y + rotation[1][2] * z + translation[1]
    rz0 = rotation[2][0] * x + rotation[2][1] * y + rotation[2][2] * z + translation[2]
    return rx0, ry0, rz0


class IKTester(Node):
    def __init__(self):
        super().__init__('ik_tester')
        self.ik_client = self.create_client(GetPositionIK, 'compute_ik')
        self.ik_client.wait_for_service()

    def test_target(self, target_world_pose):
        req = GetPositionIK.Request()
        req.ik_request.group_name = "right_arm"
        req.ik_request.pose_stamped = target_world_pose
        req.ik_request.ik_link_name = "openarm_right_hand_tcp"
        req.ik_request.timeout = Duration(sec=2, nanosec=0)
        req.ik_request.avoid_collisions = False
        future = self.ik_client.call_async(req)
        rclpy.spin_until_future_complete(self, future)
        response = future.result()
        return response and response.error_code.val == response.error_code.SUCCESS


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    default_config = os.path.join(script_dir, "visual_input_demo.json")
    config_path = default_config
    if len(sys.argv) > 1:
        config_path = sys.argv[1]

    with open(config_path, "r") as f:
        cfg = json.load(f)

    rotation = cfg["handeye_rotation"]
    translation = cfg["handeye_translation"]
    targets_cam = []
    if "camera_targets" in cfg:
        targets_cam = cfg["camera_targets"]
    elif "camera_target" in cfg:
        targets_cam = [cfg["camera_target"]]

    gt_world = cfg.get("world_ground_truth", [])

    rclpy.init()
    node = IKTester()

    success = 0
    total = len(targets_cam)
    distances_mm = []

    for i, tcam in enumerate(targets_cam):
        wx, wy, wz = apply_handeye_transform(tcam, rotation, translation)
        pose = PoseStamped()
        pose.header.frame_id = "world"
        pose.pose.position.x = wx
        pose.pose.position.y = wy
        pose.pose.position.z = wz
        pose.pose.orientation.x = 0.878
        pose.pose.orientation.y = 0.0
        pose.pose.orientation.z = 0.479
        pose.pose.orientation.w = 0.0

        ok = node.test_target(pose)
        if ok:
            success += 1

        if i < len(gt_world):
            gx, gy, gz = gt_world[i]
            dx = (wx - gx) * 1000.0
            dy = (wy - gy) * 1000.0
            dz = (wz - gz) * 1000.0
            d = (dx ** 2 + dy ** 2 + dz ** 2) ** 0.5
            distances_mm.append(d)

    node.destroy_node()
    rclpy.shutdown()

    print("Total targets:", total)
    print("IK success:", success)
    if total > 0:
        print("Success rate %:", round(100.0 * success / total, 2))
    if distances_mm:
        import numpy as np
        print("Mean position error mm:", float(np.mean(distances_mm)))
        print("Std position error mm:", float(np.std(distances_mm)))
        print("RMS position error mm:", float(np.sqrt(np.mean(np.asarray(distances_mm) ** 2))))


if __name__ == "__main__":
    main()

