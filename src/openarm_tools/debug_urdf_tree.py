import os
import xml.etree.ElementTree as ET

def print_tree(root, parent_name, level=0):
    # Find all joints where parent is parent_name
    joints = root.findall('joint')
    children = []
    for joint in joints:
        parent = joint.find('parent').get('link')
        if parent == parent_name:
            child = joint.find('child').get('link')
            xyz = joint.find('origin').get('xyz') if joint.find('origin') is not None else "0 0 0"
            children.append((child, xyz, joint.get('name')))
    
    for child, xyz, joint_name in children:
        print("  " * level + f"|-- {joint_name} -> {child} (xyz: {xyz})")
        print_tree(root, child, level + 1)

urdf_path = os.path.join(os.getcwd(), 'mujoco_assets', 'openarm_mujoco.urdf')
if os.path.exists(urdf_path):
    print(f"Parsing {urdf_path}")
    tree = ET.parse(urdf_path)
    root = tree.getroot()
    
    # Find root link (link that is never a child)
    all_links = set([l.get('name') for l in root.findall('link')])
    child_links = set([j.find('child').get('link') for j in root.findall('joint')])
    root_links = list(all_links - child_links)
    
    print(f"Root links: {root_links}")
    
    for r in root_links:
        print(f"Root: {r}")
        print_tree(root, r)
else:
    print("URDF not found")
