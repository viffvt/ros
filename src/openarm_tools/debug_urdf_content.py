import os
import xml.etree.ElementTree as ET

urdf_path = os.path.join(os.getcwd(), 'mujoco_assets', 'openarm_mujoco.urdf')
if not os.path.exists(urdf_path):
    print(f"File not found: {urdf_path}")
    # try ../mujoco_assets
    urdf_path = os.path.join(os.getcwd(), '../mujoco_assets', 'openarm_mujoco.urdf')

if os.path.exists(urdf_path):
    print(f"Reading {urdf_path}")
    try:
        tree = ET.parse(urdf_path)
        root = tree.getroot()
        
        links = root.findall('link')
        print(f"Total links: {len(links)}")
        
        left_links = [l for l in links if 'left' in l.get('name', '')]
        right_links = [l for l in links if 'right' in l.get('name', '')]
        
        print(f"Left links: {len(left_links)}")
        print(f"Right links: {len(right_links)}")
        
        # Check visuals
        for link in right_links:
            visual = link.find('visual')
            if visual is not None:
                geom = visual.find('geometry')
                mesh = geom.find('mesh') if geom is not None else None
                if mesh is not None:
                    print(f"Right link {link.get('name')} mesh: {mesh.get('filename')} scale: {mesh.get('scale')}")
                else:
                    print(f"Right link {link.get('name')} has visual but NO mesh")
            else:
                print(f"Right link {link.get('name')} has NO visual")
                
    except Exception as e:
        print(f"Error parsing XML: {e}")
        # Print first 200 lines to check
        with open(urdf_path, 'r') as f:
            for i in range(200):
                print(f.readline().strip())
else:
    print("Could not find URDF file.")
