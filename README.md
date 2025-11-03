# Dynamic Obstacles in Gazebo

用于 ROS Noetic Gazebo11 的简单动态障碍物仿真

方法一：使用脚本加载和控制模型，灵活性高  
方法二：编写 gazebo 插件，修改起来比较麻烦

原仓库地址：[dynamic_obstacles_in_gazebo](https://github.com/akshayhiregoudar/dynamic_obstacles_in_gazebo.git)

参考文章：[Gazebo 运动模型](https://www.freesion.com/article/26621356239/)  
[给 gazebo 发布动态物体（ros2）](https://blog.csdn.net/weixin_42899627/article/details/146409022?ops_request_misc=%257B%2522request%255Fid%2522%253A%2522bd3ae6dc0cbaf5889ac30c13e4cb3b43%2522%252C%2522scm%2522%253A%252220140713.130102334.pc%255Fblog.%2522%257D&request_id=bd3ae6dc0cbaf5889ac30c13e4cb3b43&biz_id=0&utm_medium=distribute.pc_search_result.none-task-blog-2~blog~first_rank_ecpm_v1~rank_v31_ecpm-8-146409022-null-null.nonecase&utm_term=gazebo%E5%8A%A8%E6%80%81%E9%9A%9C%E7%A2%8D%E7%89%A9&spm=1018.2226.3001.4450)

# 方法一：脚本动态生成 + 运动控制

- 生成脚本：`src/spawn_model.py`
- 运动脚本：`src/move_model.py`

## 1.构建 sdf 模型

参考[box1.sdf](worlds/box1.sdf)

## 2.修改 world 文件

在 world 文件里面加入 `libgazebo_ros_state.so` 插件

```xml
	  <plugin name="gazebo_ros_state" filename="libgazebo_ros_state.so">
      <ros>
        <namespace>/gazebo</namespace>
      </ros>

      <update_rate>1.0</update_rate>
    </plugin>
```

## 3.使用

1. 启动你的 world 文件：  
   注意：需要使用`roslaunch`命令启动，不能使用 `gazebo `命令打开

```bash
roslaunch your_package your_world.launch
```

2. 生成模型（脚本内含示例，需按实际路径修改 SDF 路径）：  
    注意：目前模型路径使用的是绝对路径  
   也可以直接在 world 文件中直接加入模型

```bash
python3 spawn_model.py
```

3. 控制运动（脚本内含示例，已包含矩形、直线、圆形等模式，具体参数看`main`函数注释内容）：

```bash
python3 move_model.py
```

# 方法二：编写 gazebo 插件

## 1. 编写生成插件的源文件

参考 [src/animated_box_1.cc](src/animated_box_1.cc)，该插件的运动模式为在 12 秒的运动周期内，在`(-1, 1, 0)` 到 `(-1, 4, 0)`的位置循环平移运动，可以自行修改运动模式

其他插件的运动模式：

- [src/animated_box_2.cc](src/animated_box_2.cc): 在 x=-4, y 从 4 到 1 循环
- [src/animated_box_3.cc](src/animated_box_3.cc): 在 x=-0.5, y 从-2 到-10 循环
- [src/animated_box_4.cc](src/animated_box_4.cc): 复杂的二维路径运动

```C++
// 使用PoseAnimation类实例化一个对象，然后通过三个参数可设置运动模型名称，运动持续时间以及是否循环执行
gazebo::common::PoseAnimationPtr anim(new gazebo::common::PoseAnimation("test", 12.0, true));
// ……
// 后续设置模型到达某个位姿的时刻
key = anim->CreateKeyFrame(0);
key->Translation(ignition::math::Vector3d(-1, 1, 0));
key->Rotation(ignition::math::Quaterniond(0, 0, 0));
// ……
```

## 2. 编写 CMakeLists.txt

参考 [CMakeLists.txt](CMakeLists.txt)

```
// 使用animated_box_*.cc源文件生成插件，libanimated_box_*.so库文件
add_library(animated_box_1 SHARED src/animated_box_1.cc)
target_link_libraries(animated_box_1 ${GAZEBO_LIBRARIES} ${Boost_LIBRARIES})
// ... 类似的其他插件
```

## 3. 编译

按照以下命令编译，完成后根据`CMakeLists.txt`生成对应的`libxxx.so`库文件

```bash
mkdir build & cd build
cmake ..
make
```

将库文件放入 gazebo 默认的库目录（`/usr/lib/x86_64-linux-gnu/gazebo-11/plugins`）

```bash
sudo cp build/libanimated_box_1.so /usr/lib/x86_64-linux-gnu/gazebo-11/plugins/libanimated_box_1.so
```

## 4. 使用

在 world 文件中使用插件，在原来的 world 文件中添加以下代码，可以自行调整`model`属性

```xml
    <model name="box1">
      <pose>-1 1 0 0 0 0</pose>
      <link name="link">
        <collision name="collision">
          <geometry>
            <box>
              <size>0.4 0.4 0.4</size>
            </box>
          </geometry>
        </collision>

        <visual name="visual">
          <geometry>
            <box>
              <size>0.4 0.4 0.4</size>
            </box>
          </geometry>
        </visual>
      </link>

      <plugin name="push_animate_1" filename="libanimated_box_1.so"/>
    </model>
```

## 5. 测试

```bash
gazebo worlds/test.world
```
