#!/usr/bin/env python
import rospy
from gazebo_msgs.srv import SetModelState, SetModelStateRequest
from geometry_msgs.msg import Pose, Point, Quaternion, Twist, Vector3
from tf.transformations import quaternion_from_euler
import math

class MultiEntityMover:
    def __init__(self):
        # 初始化 ROS 节点
        rospy.init_node('multi_entity_mover', anonymous=True)
        # 创建服务客户端
        self.state_srv = rospy.ServiceProxy('/gazebo/set_model_state', SetModelState)
        # 等待服务
        try:
            rospy.wait_for_service('/gazebo/set_model_state', timeout=5.0)
            rospy.loginfo("服务 /gazebo/set_model_state 已连接")
        except rospy.ROSException as e:
            rospy.logerr(f"服务连接失败: {e}")
            exit(1)
        # 模型参数字典：{model_name: {mode, ...其他参数}}
        self.models = {}
        # 创建定时器，每 0.1 秒更新模型位置
        self.timer = rospy.Timer(rospy.Duration(0.1), self.update_models)

    def add_model(self, model_name, mode, params):
        """
        添加模型到控制列表。
        - mode: 'x_line', 'y_line', 'circle', 'rectangle'
        - params: 字典，根据mode不同包含不同键值
          - 对于 'x_line': {'start_x': float, 'end_x': float, 'y': float, 'z': float, 'step_size': float, 'direction': 1}
          - 对于 'y_line': {'start_y': float, 'end_y': float, 'x': float, 'z': float, 'step_size': float, 'direction': 1}
          - 对于 'circle': {'center_x': float, 'center_y': float, 'z': float, 'radius': float, 'angular_step': float, 'theta': 0.0}
          - 对于 'rectangle': {'start_x': float, 'start_y': float, 'width': float, 'height': float, 'z': float, 'step_size': float, 'segment': 0, 't': 0.0, 'direction': 1}
        """
        if mode not in ['x_line', 'y_line', 'circle', 'rectangle']:
            rospy.logerr(f"无效的运动模式: {mode}")
            return
        # 假设 start < end，如果不是，交换以标准化
        if mode == 'x_line' and params['start_x'] > params['end_x']:
            params['start_x'], params['end_x'] = params['end_x'], params['start_x']
            params['direction'] = -params['direction'] if params['direction'] < 0 else params['direction']
        if mode == 'y_line' and params['start_y'] > params['end_y']:
            params['start_y'], params['end_y'] = params['end_y'], params['start_y']
            params['direction'] = -params['direction'] if params['direction'] < 0 else params['direction']
        self.models[model_name] = {'mode': mode, 'params': params}
        rospy.loginfo(f"已添加模型 {model_name} 到运动控制，模式: {mode}")

    def update_models(self, event):
        for model_name, data in self.models.items():
            mode = data['mode']
            params = data['params']
            req = SetModelStateRequest()
            req.model_state.model_name = model_name
            req.model_state.reference_frame = "world"
            # 默认姿态（无旋转）
            req.model_state.pose.orientation = Quaternion(x=0.0, y=0.0, z=0.0, w=1.0)

            if mode == 'x_line':
                # 沿x轴直线运动，来回
                current_x = params.get('current_x', params['start_x'])
                step = params['step_size'] * params['direction']
                new_x = current_x + step
                # 只在朝着当前方向越过边界时反转
                if params['direction'] > 0 and new_x > params['end_x']:
                    params['direction'] *= -1
                    new_x = params['end_x']  # 夹紧到边界
                elif params['direction'] < 0 and new_x < params['start_x']:
                    params['direction'] *= -1
                    new_x = params['start_x']
                params['current_x'] = new_x
                req.model_state.pose.position = Point(
                    x=params['current_x'],
                    y=params['y'],
                    z=params['z']
                )

            elif mode == 'y_line':
                # 沿y轴直线运动，来回
                current_y = params.get('current_y', params['start_y'])
                step = params['step_size'] * params['direction']
                new_y = current_y + step
                # 只在朝着当前方向越过边界时反转
                if params['direction'] > 0 and new_y > params['end_y']:
                    params['direction'] *= -1
                    new_y = params['end_y']
                elif params['direction'] < 0 and new_y < params['start_y']:
                    params['direction'] *= -1
                    new_y = params['start_y']
                params['current_y'] = new_y
                req.model_state.pose.position = Point(
                    x=params['x'],
                    y=params['current_y'],
                    z=params['z']
                )

            elif mode == 'circle':
                # 圆形运动
                params['theta'] += params['angular_step']
                if params['theta'] > 2 * math.pi:
                    params['theta'] -= 2 * math.pi
                req.model_state.pose.position = Point(
                    x=params['center_x'] + params['radius'] * math.cos(params['theta']),
                    y=params['center_y'] + params['radius'] * math.sin(params['theta']),
                    z=params['z']
                )

            elif mode == 'rectangle':
                # 矩形运动：分四段（右、上、左、下），使用t参数线性插值
                width = params['width']
                height = params['height']
                start_x = params['start_x']
                start_y = params['start_y']
                segment_length = [width, height, width, height]  # 每段长度
                segment = params['segment']
                delta_t = params['step_size'] / segment_length[segment] * params['direction']
                new_t = params['t'] + delta_t
                
                switch = False
                if params['direction'] > 0 and new_t > 1.0:
                    switch = True
                    new_t = new_t - 1.0  # 超出部分携带到下一段，但这里简单设为0
                    new_t = 0.0
                elif params['direction'] < 0 and new_t < 0.0:
                    switch = True
                    new_t = new_t + 1.0  # 超出部分携带到上一段，但这里简单设为1
                    new_t = 1.0
                
                if switch:
                    # 切换段落
                    params['segment'] = (segment + params['direction']) % 4
                    if params['segment'] < 0:
                        params['segment'] += 4
                
                params['t'] = new_t
                
                # 计算位置
                t = params['t']
                seg = params['segment']
                if seg == 0:  # 右：x增加，y固定start_y
                    x = start_x + t * width
                    y = start_y
                elif seg == 1:  # 上：y增加，x固定start_x + width
                    x = start_x + width
                    y = start_y + t * height
                elif seg == 2:  # 左：x减少，y固定start_y + height
                    x = start_x + width - t * width
                    y = start_y + height
                elif seg == 3:  # 下：y减少，x固定start_x
                    x = start_x
                    y = start_y + height - t * height
                req.model_state.pose.position = Point(x=x, y=y, z=params['z'])

            try:
                response = self.state_srv(req)
                if response.success:
                    rospy.loginfo(f"更新模型 {model_name} 位置: {req.model_state.pose.position}")
                else:
                    rospy.logerr(f"更新模型 {model_name} 失败: {response.status_message}")
            except rospy.ServiceException as e:
                rospy.logerr(f"服务调用失败: {e}")

    def shutdown(self):
        # 停止定时器
        self.timer.shutdown()
        rospy.loginfo("节点关闭")

def main():
    mover = MultiEntityMover()
    # 示例：添加模型并设置运动模式
    # 运动速度：
    # 直线：线速度 v = step_size / 0.1（m/s），因为定时器周期 0.1 秒
    # 圆形： 角速度 w = angular_step / 0.1（rad/s），线速度 v = angular_step / 0.1 * radius（m/s）

    # 控制 'model1' 沿x轴直线
    mover.add_model('box4', 'x_line', {
        'start_x': -5, 'end_x': -10.0, 'y': 0.0, 'z': 0.0,
        'step_size': 0.1, 'direction': 1
    })
    # 控制 'model2' 圆形
    mover.add_model('box5', 'circle', {
        'center_x': 0.0, 'center_y': 0.0, 'z': 0.0,
        'radius': 5.0, 'angular_step': 0.1, 'theta': 0.0
    })
    # # 可以添加更多，如 'rectangle' 或 'y_line'
    # mover.add_model('box5', 'rectangle', {
    #     'start_x': 0.0, 'start_y': 0.0, 'width': 10.0, 'height': 5.0, 'z': 0.5,
    #     'step_size': 0.1, 'segment': 0, 't': 0.0, 'direction': 1
    # })
    # mover.add_model('box4', 'y_line', {
    #     'start_y': -5, 'end_y': -10.0, 'x': 0.0, 'z': 0.0,
    #     'step_size': 0.1, 'direction': 1
    # })
    # 保持节点运行
    try:
        rospy.spin()
    except rospy.ROSInterruptException:
        pass
    finally:
        mover.shutdown()

if __name__ == '__main__':
    main()