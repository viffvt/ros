#!/usr/bin/env python3
import mujoco_py
import os
import sys

def main():
    # 默认模型路径 (相对于运行目录)
    model_path = "mujoco_assets/openarm_mujoco.urdf"
    
    # 如果提供了命令行参数，使用参数路径
    if len(sys.argv) > 1:
        model_path = sys.argv[1]

    # 检查文件是否存在
    if not os.path.exists(model_path):
        print(f"错误: 找不到模型文件: {model_path}")
        print("请在工作空间根目录 (例如 ~/final_ws) 运行此脚本，或提供完整的 URDF 路径。")
        print("用法: python3 src/openarm_tools/run_mujoco_v2.py [path_to_urdf]")
        return

    print(f"正在加载模型: {model_path}")
    print("提示: 如果加载失败，可能是 URDF 中包含 MuJoCo 不支持的标签。")

    try:
        # 读取模型文件内容
        with open(model_path, 'r') as f:
            model_xml = f.read()

        # 加载模型 (使用 load_model_from_xml 可以绕过文件扩展名检查，并自动处理 URDF/MJCF)
        model = mujoco_py.load_model_from_xml(model_xml)
        
        # 创建仿真器
        sim = mujoco_py.MjSim(model)
        
        # 创建可视化窗口
        viewer = mujoco_py.MjViewer(sim)
        
        print("仿真已启动！按 Esc 退出，按 H 查看帮助。")
        
        while True:
            sim.step()
            viewer.render()

    except Exception as e:
        print(f"\n加载或运行时发生错误: {e}")
        print("\n如果错误是关于 'Mesh file not found'，请确保 mesh 路径是绝对路径或相对于运行目录正确。")
        print("如果错误是关于 'XML Error'，可能是 URDF 中有不支持的标签。")

if __name__ == "__main__":
    main()
