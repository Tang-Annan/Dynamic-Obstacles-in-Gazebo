#!/usr/bin/env python
import rospy
from gazebo_msgs.srv import SpawnModel, SpawnModelRequest
from geometry_msgs.msg import Pose, Point, Quaternion

class MultiModelSpawner:
    def __init__(self):
        # 初始化 ROS 节点
        rospy.init_node('multi_model_spawner', anonymous=True)
        # 创建服务客户端
        self.spawn_srv = rospy.ServiceProxy('/gazebo/spawn_sdf_model', SpawnModel)
        # 等待服务
        try:
            rospy.wait_for_service('/gazebo/spawn_sdf_model', timeout=5.0)
            rospy.loginfo("服务 /gazebo/spawn_sdf_model 已连接")
        except rospy.ROSException as e:
            rospy.logerr(f"服务连接失败: {e}")
            exit(1)

    def spawn_model(self, model_name, sdf_path, initial_pose):
        # 读取 SDF 文件
        try:
            with open(sdf_path, 'r') as f:
                xml = f.read()
        except IOError as e:
            rospy.logerr(f"无法读取 SDF 文件 {sdf_path}: {e}")
            return False
        # 构造请求
        req = SpawnModelRequest()
        req.model_name = model_name
        req.model_xml = xml
        req.initial_pose = initial_pose
        req.reference_frame = "world"
        try:
            response = self.spawn_srv(req)
            if response.success:
                rospy.loginfo(f"模型 {model_name} 生成成功: {response.status_message}")
                return True
            else:
                rospy.logerr(f"生成模型 {model_name} 失败: {response.status_message}")
                return False
        except rospy.ServiceException as e:
            rospy.logerr(f"生成服务调用失败: {e}")
            return False

def main():
    spawner = MultiModelSpawner()
    # 定义多个模型的参数（可扩展）
    models_to_spawn = [
        {
            'name': 'box4',
            'sdf_path': '/home/tan/Documents/dynamic_obstacles_in_gazebo/worlds/box1.sdf',
            'initial_pose': Pose(
                position=Point(x=10.0, y=0.0, z=0.5),
                orientation=Quaternion(x=0.0, y=0.0, z=0.0, w=1.0)
            )
        },
        {
            'name': 'box5',
            'sdf_path': '/home/tan/Documents/dynamic_obstacles_in_gazebo/worlds/box2.sdf',
            'initial_pose': Pose(
                position=Point(x=5.0, y=0.0, z=0.5),
                orientation=Quaternion(x=0.0, y=0.0, z=0.0, w=1.0)
            )
        }
        # 可以添加更多模型，例如：
        # {
        #     'name': 'model3',
        #     'sdf_path': '/path/to/another_model.sdf',
        #     'initial_pose': Pose(position=Point(x=15.0, y=0.0, z=0.5), orientation=Quaternion(x=0.0, y=0.0, z=0.0, w=1.0))
        # }
    ]
    # 生成所有模型
    for model in models_to_spawn:
        spawner.spawn_model(model['name'], model['sdf_path'], model['initial_pose'])
    # 保持节点运行（可选，如果需要后续交互）
    rospy.spin()

if __name__ == '__main__':
    try:
        main()
    except rospy.ROSInterruptException:
        pass