import rclpy
from rclpy.node import Node
from moveit_msgs.msg import PlanningScene, CollisionObject
from shape_msgs.msg import SolidPrimitive
from geometry_msgs.msg import Pose

def make_box(id_, frame, size, xyz):
    box = SolidPrimitive()
    box.type = SolidPrimitive.BOX
    box.dimensions = list(size)  # [x, y, z]
    pose = Pose()
    pose.position.x, pose.position.y, pose.position.z = xyz
    pose.orientation.w = 1.0
    co = CollisionObject()
    co.id = id_
    co.header.frame_id = frame
    co.primitives = [box]
    co.primitive_poses = [pose]
    co.operation = CollisionObject.ADD
    return co

def main():
    rclpy.init()
    node = Node('scene_objects_loader')
    pub = node.create_publisher(PlanningScene, 'planning_scene', 10)

    # 框架坐标系：与 RViz 世界一致
    frame = 'world'

    table_height = 0.4
    table_center_z = 0.15
    table_top_z = table_center_z + table_height / 2.0
    table = make_box('table', frame, [0.6, 0.6, table_height], [0.4, 0.0, table_center_z])

    obj1 = make_box('obj_box_1', frame, [0.05, 0.05, 0.15], [0.35, -0.15, table_top_z + 0.15/2])
    obj2 = make_box('obj_box_2', frame, [0.06, 0.06, 0.10], [0.45,  0.10, table_top_z + 0.10/2])
    obj3 = make_box('obj_box_3', frame, [0.04, 0.08, 0.12], [0.40, -0.20, table_top_z + 0.12/2])

    ps = PlanningScene()
    ps.is_diff = True
    ps.world.collision_objects = [table, obj1, obj2, obj3]

    # 发布 3 次确保被接收
    for _ in range(3):
        pub.publish(ps)
        rclpy.spin_once(node, timeout_sec=0.2)

    node.get_logger().info('Scene objects published.')
    rclpy.shutdown()

if __name__ == '__main__':
    main()
