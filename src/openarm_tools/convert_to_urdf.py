import os
import subprocess
import sys
import shutil

# 尝试导入 ROS 2 相关库，如果失败则提供回退方案
try:
    from ament_index_python.packages import get_package_share_directory
except ImportError:
    get_package_share_directory = None

def generate_urdf():
    # 定义输出路径
    output_dir = os.path.join(os.getcwd(), 'mujoco_assets')
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    output_file = os.path.join(output_dir, 'openarm_mujoco.urdf')
    
    # 获取 xacro 文件路径
    # 注意：这里假设 openarm_description 已安装在 source 空间或 install 空间
    try:
        pkg_share = get_package_share_directory('openarm_description')
        xacro_file = os.path.join(pkg_share, 'urdf', 'robot', 'v10.urdf.xacro')
    except Exception as e:
        print(f"Error finding package: {e}")
        # 回退到源码路径猜测 (仅供开发调试)
        xacro_file = '/home/xm/final_ws/src/openarm_description/urdf/robot/v10.urdf.xacro'
        
    print(f"Compiling Xacro: {xacro_file}")
    
    # 组装 xacro 命令 (模拟 demo_full_V2.launch.py 中的参数)
    cmd = [
        'xacro',
        xacro_file,
        'bimanual:=true',
        'hand:=true',
        'ros2_control:=true',
        'use_fake_hardware:=true', # MuJoCo 也是一种仿真硬件，暂时保留此参数结构，后续可能替换为 mujoco_control
        'fake_sensor_commands:=true'
    ]

    # 设置环境变量，确保 xacro 能找到 openarm_description
    env = os.environ.copy()
    install_path = os.path.join(os.getcwd(), 'install', 'openarm_description')
    if os.path.exists(install_path):
        # 如果已经编译过，优先使用 install 目录
        prefix_path = os.path.join(os.getcwd(), 'install', 'openarm_description')
        if 'AMENT_PREFIX_PATH' in env:
            env['AMENT_PREFIX_PATH'] = prefix_path + os.pathsep + env['AMENT_PREFIX_PATH']
        else:
            env['AMENT_PREFIX_PATH'] = prefix_path
    else:
        # 如果没有编译，尝试直接添加 src 路径 (通常 xacro 需要 install 结构，但我们可以尝试骗过它)
        # 或者提示用户 source install/setup.bash
        print("Warning: 'install/openarm_description' not found. Ensure you have built the workspace and sourced install/setup.bash")
        # 尝试将当前工作空间 install 目录加入
        ws_install = os.path.join(os.getcwd(), 'install')
        if 'AMENT_PREFIX_PATH' in env:
            env['AMENT_PREFIX_PATH'] = ws_install + os.pathsep + env['AMENT_PREFIX_PATH']
        else:
            env['AMENT_PREFIX_PATH'] = ws_install
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True, env=env)
        urdf_content = result.stdout
        
        # === 调试信息：检查是否包含双臂关键词 ===
        if "left_" in urdf_content and "right_" in urdf_content:
            print("\n[SUCCESS] Generated URDF contains both 'left_' and 'right_' keywords.")
        else:
            print("\n[WARNING] Generated URDF might be missing arms!")
            if "left_" not in urdf_content: print("  - Missing 'left_'")
            if "right_" not in urdf_content: print("  - Missing 'right_'")
        # ========================================
        
        # 替换 package:// 路径为绝对路径，帮助 MuJoCo 找到资源
        pkg_share = locals().get('pkg_share')
        if pkg_share and os.path.exists(pkg_share):
            urdf_content = urdf_content.replace('package://openarm_description', pkg_share)
            print(f"Replaced 'package://openarm_description' with '{pkg_share}'")
        else:
            print("Warning: Could not resolve 'openarm_description' path. Mesh loading might fail in MuJoCo.")
            # 尝试最后一种回退：源码路径
            src_share = os.path.join(os.getcwd(), 'src', 'openarm_description')
            if os.path.exists(src_share):
                urdf_content = urdf_content.replace('package://openarm_description', src_share)
                print(f"Replaced 'package://openarm_description' with source path '{src_share}'")

        # 简单的后处理：MuJoCo 有时对某些 ROS 特有的 tag 不兼容，可以在这里过滤
        # 目前先直接保存
        with open(output_file, 'w') as f:
            f.write(urdf_content)
            
        print(f"Successfully generated URDF at: {output_file}")
        print("\nTo view in MuJoCo (if installed):")
        print(f"python3 -m mujoco.viewer --mjcf={output_file}")
        
    except subprocess.CalledProcessError as e:
        print("Failed to generate URDF!")
        print(e.stderr)

if __name__ == '__main__':
    generate_urdf()
