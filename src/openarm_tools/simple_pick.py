#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from geometry_msgs.msg import PoseStamped
from moveit_msgs.srv import GetPositionIK
from moveit_msgs.msg import PositionIKRequest
from control_msgs.action import FollowJointTrajectory, GripperCommand
from trajectory_msgs.msg import JointTrajectoryPoint
from builtin_interfaces.msg import Duration
import sys
import json

class SimplePick(Node):
    def __init__(self):
        super().__init__('simple_pick')

        # Service Client for IK
        self.ik_client = self.create_client(GetPositionIK, 'compute_ik')
        self.get_logger().info('Waiting for compute_ik service...')
        self.ik_client.wait_for_service()
        self.get_logger().info('compute_ik service available.')

        # Action Client for Arm Trajectory
        self.arm_client = ActionClient(
            self, FollowJointTrajectory, '/right_joint_trajectory_controller/follow_joint_trajectory')
        self.get_logger().info('Waiting for arm controller...')
        self.arm_client.wait_for_server()
        
        # Action Client for Gripper
        self.gripper_client = ActionClient(
            self, GripperCommand, '/right_gripper_controller/gripper_cmd')
        self.get_logger().info('Waiting for gripper controller...')
        self.gripper_client.wait_for_server()

        self.get_logger().info('All systems ready.')

    def get_ik(self, pose_stamped, group_name="right_arm"):
        req = GetPositionIK.Request()
        req.ik_request.group_name = group_name
        req.ik_request.pose_stamped = pose_stamped
        req.ik_request.ik_link_name = "openarm_right_hand_tcp"
        req.ik_request.timeout = Duration(sec=2, nanosec=0)
        req.ik_request.avoid_collisions = False
        
        # Call service synchronously
        future = self.ik_client.call_async(req)
        rclpy.spin_until_future_complete(self, future)
        response = future.result()
        
        if response.error_code.val == response.error_code.SUCCESS:
            return response.solution.joint_state
        else:
            self.get_logger().error(f"IK Failed with error code: {response.error_code.val}")
            return None

    def move_arm(self, joint_state, duration=3.0):
        goal = FollowJointTrajectory.Goal()
        # Filter joints for the right arm only
        right_arm_joints = [
            "openarm_right_joint1", "openarm_right_joint2", "openarm_right_joint3",
            "openarm_right_joint4", "openarm_right_joint5", "openarm_right_joint6",
            "openarm_right_joint7"
        ]
        
        goal.trajectory.joint_names = right_arm_joints
        
        point = JointTrajectoryPoint()
        point.positions = []
        
        # Map joint_state positions to the correct order
        current_map = dict(zip(joint_state.name, joint_state.position))
        for name in right_arm_joints:
            if name in current_map:
                point.positions.append(current_map[name])
            else:
                self.get_logger().error(f"Joint {name} not found in IK solution")
                return False

        point.time_from_start = Duration(sec=int(duration), nanosec=int((duration % 1) * 1e9))
        goal.trajectory.points = [point]
        
        self.get_logger().info(f"Sending arm goal...")
        future = self.arm_client.send_goal_async(goal)
        rclpy.spin_until_future_complete(self, future)
        goal_handle = future.result()
        
        if not goal_handle.accepted:
            self.get_logger().error('Arm goal rejected')
            return False
            
        res_future = goal_handle.get_result_async()
        rclpy.spin_until_future_complete(self, res_future)
        return True

    def control_gripper(self, position, max_effort=100.0):
        goal = GripperCommand.Goal()
        goal.command.position = position
        goal.command.max_effort = max_effort
        
        self.get_logger().info(f"Sending gripper goal: {position}")
        future = self.gripper_client.send_goal_async(goal)
        rclpy.spin_until_future_complete(self, future)
        goal_handle = future.result()
        
        if not goal_handle.accepted:
            self.get_logger().error('Gripper goal rejected')
            return False
            
        res_future = goal_handle.get_result_async()
        rclpy.spin_until_future_complete(self, res_future)
        return True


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


def apply_handeye_transform(point_cam, rotation, translation):
    x = point_cam[0]
    y = point_cam[1]
    z = point_cam[2]
    rx0 = rotation[0][0] * x + rotation[0][1] * y + rotation[0][2] * z + translation[0]
    ry0 = rotation[1][0] * x + rotation[1][1] * y + rotation[1][2] * z + translation[1]
    rz0 = rotation[2][0] * x + rotation[2][1] * y + rotation[2][2] * z + translation[2]
    return rx0, ry0, rz0


def main():
    rclpy.init()
    node = SimplePick()

    table_height = 0.4
    table_center_z = 0.15
    table_top_z = table_center_z + table_height / 2.0

    handeye_rotation = [
        [1.0, 0.0, 0.0],
        [0.0, 1.0, 0.0],
        [0.0, 0.0, 1.0],
    ]
    handeye_translation = [0.0, 0.0, 0.0]

    obj_cam_x = 0.35
    obj_cam_y = -0.15
    obj_cam_z = table_top_z + 0.15 / 2.0

    if len(sys.argv) > 1:
        try:
            with open(sys.argv[1], "r") as f:
                config = json.load(f)
            cam = config.get("camera_target", None)
            if cam is not None and len(cam) == 3:
                obj_cam_x = float(cam[0])
                obj_cam_y = float(cam[1])
                obj_cam_z = float(cam[2])
            rot = config.get("handeye_rotation", None)
            if rot is not None and len(rot) == 3 and len(rot[0]) == 3:
                handeye_rotation = rot
            trans = config.get("handeye_translation", None)
            if trans is not None and len(trans) == 3:
                handeye_translation = trans
            node.get_logger().info("Loaded visual config from JSON.")
        except Exception as e:
            node.get_logger().error(f"Failed to load visual config: {e}")

    obj1_center_x, obj1_center_y, obj1_center_z = apply_handeye_transform(
        (obj_cam_x, obj_cam_y, obj_cam_z), handeye_rotation, handeye_translation
    )

    pre_grasp = PoseStamped()
    pre_grasp.header.frame_id = "world"
    pre_grasp.pose.position.x = obj1_center_x
    pre_grasp.pose.position.y = obj1_center_y
    pre_grasp.pose.position.z = obj1_center_z + 0.15
    pre_grasp.pose.orientation.x = 0.878
    pre_grasp.pose.orientation.y = 0.0
    pre_grasp.pose.orientation.z = 0.479
    pre_grasp.pose.orientation.w = 0.0

    grasp = PoseStamped()
    grasp.header.frame_id = "world"
    grasp.pose.position.x = obj1_center_x
    grasp.pose.position.y = obj1_center_y
    grasp.pose.position.z = obj1_center_z + 0.03
    grasp.pose.orientation.x = 0.878
    grasp.pose.orientation.y = 0.0
    grasp.pose.orientation.z = 0.479
    grasp.pose.orientation.w = 0.0

    try:
        # 1. Open Gripper
        node.control_gripper(0.04) # Open (max 0.044)

        # 2. Go to Pre-Grasp
        node.get_logger().info("Planning to Pre-Grasp...")
        sol = node.get_ik(pre_grasp)
        if sol:
            node.move_arm(sol, duration=4.0)
        else:
            raise Exception("Could not plan to pre-grasp")

        # 3. Go to Grasp
        node.get_logger().info("Planning to Grasp...")
        sol = node.get_ik(grasp)
        if sol:
            node.move_arm(sol, duration=2.0)
        else:
            raise Exception("Could not plan to grasp")

        # 4. Close Gripper
        node.control_gripper(0.0) # Close

        # 5. Lift (Back to Pre-Grasp)
        node.get_logger().info("Lifting...")
        sol = node.get_ik(pre_grasp)
        if sol:
            node.move_arm(sol, duration=2.0)
            
    except Exception as e:
        node.get_logger().error(f"Task failed: {e}")

    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
