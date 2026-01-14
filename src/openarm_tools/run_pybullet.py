import pybullet as p
import pybullet_data
import time
import os
import sys

def main():
    print("启动 PyBullet 仿真环境...")
    
    # 连接物理引擎 (GUI模式)
    try:
        physicsClient = p.connect(p.GUI)
    except Exception as e:
        print(f"连接 PyBullet GUI 失败: {e}")
        return

    p.setAdditionalSearchPath(pybullet_data.getDataPath())
    p.setGravity(0, 0, -9.8)

    # 加载地面
    planeId = p.loadURDF("plane.urdf")

    # 寻找 URDF 文件
    # 默认路径
    model_path = "mujoco_assets/openarm_mujoco.urdf"
    
    # 1. 优先使用命令行参数
    if len(sys.argv) > 1:
        model_path = sys.argv[1]
    
    # 2. 检查默认路径是否存在
    if not os.path.exists(model_path):
        # 3. 尝试相对于脚本位置查找
        script_dir = os.path.dirname(os.path.abspath(__file__))
        # 假设脚本在 src/openarm_tools/, urdf 在 mujoco_assets/ (工作空间根目录下)
        # ../../mujoco_assets/
        potential_path = os.path.join(script_dir, "../../mujoco_assets/openarm_mujoco.urdf")
        if os.path.exists(potential_path):
            model_path = os.path.abspath(potential_path)
        else:
            print(f"错误: 找不到 URDF 文件: {model_path}")
            print("请在工作空间根目录运行脚本，或先运行 convert_to_urdf.py 生成文件。")
            return

    print(f"正在加载机器人模型: {model_path}")
    
    try:
        # 加载机器人
        # useFixedBase=1 固定基座
        # flags=p.URDF_USE_SELF_COLLISION 开启自碰撞检测 (可选)
        robotId = p.loadURDF(model_path, [0, 0, 0], useFixedBase=1)
    except Exception as e:
        print(f"加载 URDF 失败: {e}")
        print("提示: 确保 URDF 中的 mesh 路径是绝对路径 (convert_to_urdf.py 已处理此问题)")
        return

    # 获取关节数量
    num_joints = p.getNumJoints(robotId)
    print(f"加载成功! 机器人共有 {num_joints} 个关节/连杆")

    # === 手动加载场景物体 (对应 add_scene_objects.py) ===
    # PyBullet 中物体原点通常是几何中心
    
    # 1. 桌子 [0.6, 0.6, 0.4] at [0.4, 0.0, 0.2]
    # createVisualShape 和 createCollisionShape 使用半长 (halfExtents)
    table_half_extents = [0.6/2, 0.6/2, 0.4/2]
    table_pos = [0.4, 0.0, 0.2]
    
    table_col_id = p.createCollisionShape(p.GEOM_BOX, halfExtents=table_half_extents)
    table_vis_id = p.createVisualShape(p.GEOM_BOX, halfExtents=table_half_extents, rgbaColor=[0.6, 0.4, 0.2, 1])
    p.createMultiBody(baseMass=0, baseCollisionShapeIndex=table_col_id, baseVisualShapeIndex=table_vis_id, basePosition=table_pos)

    # 2. 物体1 [0.05, 0.05, 0.15] at [0.35, -0.15, 0.475]
    # baseMass=0.5 赋予质量，使其可以被推倒或抓取
    obj1_half = [0.05/2, 0.05/2, 0.15/2]
    obj1_pos = [0.35, -0.15, 0.4 + 0.15/2]
    obj1_col = p.createCollisionShape(p.GEOM_BOX, halfExtents=obj1_half)
    obj1_vis = p.createVisualShape(p.GEOM_BOX, halfExtents=obj1_half, rgbaColor=[1, 0, 0, 1])
    p.createMultiBody(baseMass=0.5, baseCollisionShapeIndex=obj1_col, baseVisualShapeIndex=obj1_vis, basePosition=obj1_pos)

    # 3. 物体2 [0.06, 0.06, 0.10] at [0.45, 0.10, 0.45]
    obj2_half = [0.06/2, 0.06/2, 0.10/2]
    obj2_pos = [0.45, 0.10, 0.4 + 0.10/2]
    obj2_col = p.createCollisionShape(p.GEOM_BOX, halfExtents=obj2_half)
    obj2_vis = p.createVisualShape(p.GEOM_BOX, halfExtents=obj2_half, rgbaColor=[0, 1, 0, 1])
    p.createMultiBody(baseMass=0.5, baseCollisionShapeIndex=obj2_col, baseVisualShapeIndex=obj2_vis, basePosition=obj2_pos)

    # 4. 物体3 [0.04, 0.08, 0.12] at [0.40, -0.20, 0.46]
    obj3_half = [0.04/2, 0.08/2, 0.12/2]
    obj3_pos = [0.40, -0.20, 0.4 + 0.12/2]
    obj3_col = p.createCollisionShape(p.GEOM_BOX, halfExtents=obj3_half)
    obj3_vis = p.createVisualShape(p.GEOM_BOX, halfExtents=obj3_half, rgbaColor=[0, 0, 1, 1])
    p.createMultiBody(baseMass=0.5, baseCollisionShapeIndex=obj3_col, baseVisualShapeIndex=obj3_vis, basePosition=obj3_pos)

    print("场景物体加载完成。")
    # ==================================================

    # 为可动关节添加调试滑块
    sliders = []
    joint_indices = []
    
    for i in range(num_joints):
        info = p.getJointInfo(robotId, i)
        joint_name = info[1].decode('utf-8')
        joint_type = info[2]
        
        # 过滤掉固定关节 (JOINT_FIXED = 4)
        if joint_type != p.JOINT_FIXED:
            lower_limit = info[8]
            upper_limit = info[9]
            
            # 如果没有限制 (通常是连续关节)，给一个默认范围
            if lower_limit >= upper_limit:
                lower_limit = -3.14
                upper_limit = 3.14
            
            # 添加滑块
            slider = p.addUserDebugParameter(joint_name, lower_limit, upper_limit, 0)
            sliders.append(slider)
            joint_indices.append(i)

    print("\n仿真运行中...")
    print("提示: 使用鼠标左键旋转视角，中键平移，右键缩放。")
    print("      拖动右侧的滑块可以控制机械臂关节。")

    while True:
        p.stepSimulation()
        
        # 读取滑块值并应用到关节
        for slider, joint_idx in zip(sliders, joint_indices):
            target_pos = p.readUserDebugParameter(slider)
            p.setJointMotorControl2(robotId, joint_idx, p.POSITION_CONTROL, targetPosition=target_pos)
            
        time.sleep(1./240.)

if __name__ == "__main__":
    main()
