#!/usr/bin/env python3
import sys
import platform
import os

def check_avx():
    print("Checking CPU instructions...")
    try:
        with open('/proc/cpuinfo', 'r') as f:
            cpuinfo = f.read()
            if 'avx' in cpuinfo.lower():
                print("PASS: AVX instructions detected.")
                return True
            else:
                print("FAIL: AVX instructions NOT detected.")
                print("  -> MuJoCo requires AVX instructions.")
                print("  -> If you are using a Virtual Machine (VMware/VirtualBox):")
                print("     Please enable 'Pass-through host CPU' or 'Copy host CPU configuration'.")
                return False
    except Exception as e:
        print(f"Could not read /proc/cpuinfo: {e}")
        return False

def check_mujoco_import():
    print("\nChecking MuJoCo installation...")
    try:
        import mujoco
        print(f"PASS: mujoco module found (Version: {mujoco.__version__})")
    except ImportError:
        print("FAIL: mujoco module NOT found.")
    except Exception as e:
        print(f"FAIL: mujoco module found but crashed on import: {e}")

    try:
        import mujoco_py
        print(f"PASS: mujoco_py module found")
    except ImportError:
        print("FAIL: mujoco_py module NOT found.")
    except Exception as e:
        print(f"FAIL: mujoco_py module found but crashed on import: {e}")

if __name__ == "__main__":
    print(f"Python: {sys.version.split()[0]}")
    print(f"OS: {platform.system()} {platform.release()}")
    
    has_avx = check_avx()
    check_mujoco_import()
