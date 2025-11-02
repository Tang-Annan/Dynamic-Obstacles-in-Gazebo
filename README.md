# Dynamic Obstacles in Gazebo

用于 ROS Noetic Gazebo11 的简单动态障碍物仿真

原仓库地址：[dynamic_obstacles_in_gazebo](https://github.com/akshayhiregoudar/dynamic_obstacles_in_gazebo.git)

参考文章：[Gazebo 运动模型](https://www.freesion.com/article/26621356239/)

# 1. 编写生成插件的源文件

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

# 2. 编写 CMakeLists.txt

参考 [CMakeLists.txt](CMakeLists.txt)

```
// 使用animated_box_*.cc源文件生成插件，libanimated_box_*.so库文件
add_library(animated_box_1 SHARED src/animated_box_1.cc)
target_link_libraries(animated_box_1 ${GAZEBO_LIBRARIES} ${Boost_LIBRARIES})
// ... 类似的其他插件
```

# 3. 编译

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

# 4. 使用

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

# 5. 测试

```bash
gazebo worlds/test.world
```
