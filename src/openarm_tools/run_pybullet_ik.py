import pybullet as p
import pybullet_data
import time
import os
import sys
import math

def main():
    # 1. 初始化仿真
    p.connect(p.GUI)
    p.setAdditionalSearchPath(pybullet_data.getDataPath())
    p.setGravity(0, 0, -9.8)
    p.loadURDF("plane.urdf")

    # 2. 加载机器人
    model_path = "mujoco_assets/openarm_mujoco.urdf"
    if len(sys.argv) > 1: model_path = sys.argv[1]
    
    if not os.path.exists(model_path):
        # 尝试自动查找
        script_dir = os.path.dirname(os.path.abspath(__file__))
        potential_path = os.path.join(script_dir, "../../mujoco_assets/openarm_mujoco.urdf")
        if os.path.exists(potential_path):
            model_path = os.path.abspath(potential_path)
    
    print(f"Loading: {model_path}")
    robotId = p.loadURDF(model_path, [0, 0, 0], useFixedBase=1)

    # 3. 加载场景物体 (桌子和方块)
    print("Creating table and objects...")
    # 桌子 - 使用黄色以便观察
    table_visual = p.createVisualShape(p.GEOM_BOX, halfExtents=[0.3, 0.3, 0.2], rgbaColor=[1, 1, 0, 1])
    table_collision = p.createCollisionShape(p.GEOM_BOX, halfExtents=[0.3, 0.3, 0.2])
    table_id = p.createMultiBody(baseMass=0, 
                      baseCollisionShapeIndex=table_collision,
                      baseVisualShapeIndex=table_visual,
                      basePosition=[0.5, 0.0, 0.2]) #稍微推远一点点
    print(f"Table created: {table_id}")
    
    # 物体 (红绿蓝)
    objects = []
    colors = [[1,0,0,1], [0,1,0,1], [0,0,1,1]]
    positions = [[0.45, -0.15, 0.45], [0.55, 0.10, 0.45], [0.50, -0.20, 0.45]] # 调整物体位置以匹配新桌子位置
    for i in range(3):
        uid = p.createMultiBody(baseMass=0.5,
                          baseCollisionShapeIndex=p.createCollisionShape(p.GEOM_BOX, halfExtents=[0.025, 0.025, 0.025]),
                          baseVisualShapeIndex=p.createVisualShape(p.GEOM_BOX, halfExtents=[0.025, 0.025, 0.025], rgbaColor=colors[i]),
                          basePosition=positions[i])
        objects.append(uid)

    # 4. 寻找末端执行器索引
    left_tcp_idx = -1
    right_tcp_idx = -1
    left_base_idx = -1
    right_base_idx = -1
    
    num_joints = p.getNumJoints(robotId)
    
    print(f"\nLinks:")
    for i in range(num_joints):
        info = p.getJointInfo(robotId, i)
        link_name = info[12].decode('utf-8')
        
        # 打印名称以帮助调试
        if i < 10 or i > num_joints - 10: 
            print(f"{i}: {link_name}")
            
        if 'left_hand_tcp' in link_name or 'left_gripper_base' in link_name:
             if left_tcp_idx == -1: left_tcp_idx = i
        if 'right_hand_tcp' in link_name or 'right_gripper_base' in link_name:
             if right_tcp_idx == -1: right_tcp_idx = i
             
        if 'left_link0' in link_name: left_base_idx = i
        if 'right_link0' in link_name: right_base_idx = i
        
        # 尝试给右臂上色 (Red) 和 左臂上色 (Green) 以区分
        if 'right' in link_name:
            p.changeVisualShape(robotId, i, rgbaColor=[1, 0, 0, 1])
        if 'left' in link_name:
            p.changeVisualShape(robotId, i, rgbaColor=[0, 1, 0, 1])

    # 如果找不到 tcp，尝试使用最后几个 link
    if left_tcp_idx == -1: left_tcp_idx = num_joints - 2
    if right_tcp_idx == -1: right_tcp_idx = num_joints - 1
    
    print(f"\nEnd Effectors found: Left={left_tcp_idx}, Right={right_tcp_idx}")
    
    # 添加调试文本
    if left_base_idx != -1:
        ls = p.getLinkState(robotId, left_base_idx)
        p.addUserDebugText("LEFT ARM", ls[0], [0, 1, 0], textSize=2)
    else:
        print("Warning: Left base link not found!")

    if right_base_idx != -1:
        ls = p.getLinkState(robotId, right_base_idx)
        p.addUserDebugText("RIGHT ARM", ls[0], [1, 0, 0], textSize=2)
    else:
        print("Warning: Right base link not found!")
        
    # 重置相机以确保看到全局
    p.resetDebugVisualizerCamera(cameraDistance=1.5, cameraYaw=0, cameraPitch=-20, cameraTargetPosition=[0.0, 0.0, 0.4])

    # 5. 添加 IK 控制滑块
    # 左臂目标 XYZ
    lx_slider = p.addUserDebugParameter("Left X", 0.0, 0.8, 0.4)
    ly_slider = p.addUserDebugParameter("Left Y", -0.5, 0.5, 0.2)
    lz_slider = p.addUserDebugParameter("Left Z", 0.0, 0.8, 0.5)
    
    # 右臂目标 XYZ
    rx_slider = p.addUserDebugParameter("Right X", 0.0, 0.8, 0.4)
    ry_slider = p.addUserDebugParameter("Right Y", -0.5, 0.5, -0.2)
    rz_slider = p.addUserDebugParameter("Right Z", 0.0, 0.8, 0.5)

    # 夹爪控制
    gripper_slider = p.addUserDebugParameter("Gripper Open/Close", 0.0, 1.0, 0.0)

    print("\nControls:")
    print("  - Use Sliders to move Hands (Inverse Kinematics)")
    print("  - Hold CTRL + Mouse Left to drag objects")
    print("  - Scroll/Alt+Drag to move camera")

    while True:
        # 读取滑块目标位置
        lx = p.readUserDebugParameter(lx_slider)
        ly = p.readUserDebugParameter(ly_slider)
        lz = p.readUserDebugParameter(lz_slider)
        
        rx = p.readUserDebugParameter(rx_slider)
        ry = p.readUserDebugParameter(ry_slider)
        rz = p.readUserDebugParameter(rz_slider)
        
        gripper_pos = p.readUserDebugParameter(gripper_slider)

        # 计算逆运动学 (IK)
        # 简单的方向：手掌向下 (Euler: 0, pi/2, 0) -> Quaternion
        target_orn = p.getQuaternionFromEuler([0, 1.57, 0])
        
        # PyBullet 的 calculateInverseKinematics 默认返回所有活动关节的解
        # 我们分别计算左右臂，但需要注意关节索引映射
        
        # 1. 计算左臂目标
        # 使用 ranges 和 restPoses 可以提高 IK 稳定性，这里使用默认
        joint_poses = p.calculateInverseKinematics(robotId, left_tcp_idx, [lx, ly, lz], target_orn)
        
        # 将 IK 结果应用到机器人 (注意：joint_poses 包含了所有 movable joints)
        movable_joints = []
        for i in range(num_joints):
            info = p.getJointInfo(robotId, i)
            if info[2] != p.JOINT_FIXED:
                movable_joints.append(i)
                
        for i, joint_idx in enumerate(movable_joints):
            if i < len(joint_poses):
                p.setJointMotorControl2(robotId, joint_idx, p.POSITION_CONTROL, joint_poses[i], force=500)
                
        # 2. 计算右臂目标 (覆盖右臂相关的关节)
        joint_poses_right = p.calculateInverseKinematics(robotId, right_tcp_idx, [rx, ry, rz], target_orn)
        
        for i, joint_idx in enumerate(movable_joints):
            info = p.getJointInfo(robotId, joint_idx)
            link_name = info[12].decode('utf-8')
            if 'right' in link_name and i < len(joint_poses_right):
                 p.setJointMotorControl2(robotId, joint_idx, p.POSITION_CONTROL, joint_poses_right[i], force=500)

        # 简单的夹爪控制 (假设夹爪关节名字包含 finger)
        for i in range(num_joints):
            info = p.getJointInfo(robotId, i)
            joint_name = info[1].decode('utf-8')
            if 'finger' in joint_name and info[2] != p.JOINT_FIXED:
                 # 简单的开合逻辑
                 limit = info[9] # upper limit
                 p.setJointMotorControl2(robotId, i, p.POSITION_CONTROL, gripper_pos * limit, force=100)
        
        p.stepSimulation()
        time.sleep(1./240.)

if __name__ == "__main__":
    main()
