# ur5_isaac_moveit

ROS2 Humble 用 UR5 MoveIt2 パッケージ。
Kit App Template (Omniverse Kit SDK) 上の UR5 PhysX シミュレーションと連携し、RViz2 からモーションプランニング・実行を行います。

## アーキテクチャ

```
┌──────────────────────────────────────┐
│ MoveIt2 (move_group / OMPL)          │
│ ・RViz2 で Plan & Execute            │
└────────────┬─────────────────────────┘
             │ FollowJointTrajectory action
┌────────────┴─────────────────────────┐
│ trajectory_bridge.py                 │
│ ・action server → /joint_commands pub│
│ ・/joint_states sub (フィードバック)  │
└────────────┬─────────────────────────┘
             │ ROS2 topics (/joint_states, /joint_commands)
┌────────────┴─────────────────────────┐
│ ros2_kit_bridge.py (Kit側リポジトリ)  │
│ ・ROS2 topics ↔ UDP ↔ Kit extension  │
└──────────────────────────────────────┘
```

## 前提条件

- **ROS2 Humble** (`/opt/ros/humble/`)
- **MoveIt2**: `sudo apt install ros-humble-moveit`
- **UR パッケージ**: `sudo apt install ros-humble-ur-moveit-config ros-humble-ur-description`
- **Kit 側**: [ur5_isaac_temp](https://github.com/HayatoShimada/ur5_isaac_temp) がビルド・起動済み

## ビルド

```bash
# ワークスペース作成 (初回のみ)
mkdir -p ~/ros2_ws/src
cd ~/ros2_ws/src
git clone <this-repo-url> ur5_isaac_moveit

# ビルド
cd ~/ros2_ws
source /opt/ros/humble/setup.bash
colcon build --packages-select ur5_isaac_moveit
source install/setup.bash
```

## 起動

```bash
source /opt/ros/humble/setup.bash
source ~/ros2_ws/install/setup.bash

# MoveIt2 + RViz2 + trajectory_bridge を一括起動
ros2 launch ur5_isaac_moveit ur5_moveit_isaac.launch.py
```

launch ファイルが自動的に以下を設定します：
- `RMW_IMPLEMENTATION=rmw_fastrtps_cpp`
- `FASTRTPS_DEFAULT_PROFILES_FILE` (UDP-only プロファイル)

## ファイル構成

```
ur5_isaac_moveit/
├── CMakeLists.txt
├── package.xml
├── config/
│   ├── fastrtps_profile.xml       # FastRTPS DDS設定 (UDP only, 共有メモリ無効)
│   └── ur5_controllers.yaml       # MoveIt2 コントローラ設定
├── launch/
│   └── ur5_moveit_isaac.launch.py # 一括起動ファイル
└── scripts/
    ├── trajectory_bridge.py       # FollowJointTrajectory action → /joint_commands
    └── moveit_commander_demo.py   # MoveIt2 Python API デモ
```

## 主要コンポーネント

### trajectory_bridge.py

MoveIt2 の `FollowJointTrajectory` action を受け取り、トラジェクトリポイントを時間補間しながら `/joint_commands` トピックに publish します。

- **Action Server**: `/scaled_joint_trajectory_controller/follow_joint_trajectory`
- **Publisher**: `/joint_commands` (sensor_msgs/JointState)
- **Subscriber**: `/joint_states` (フィードバック用)

### fastrtps_profile.xml

DDS 通信を UDP のみに制限するプロファイル。共有メモリを無効化し、Docker コンテナや異なるプロセス間の通信を確実にします。

### ur5_controllers.yaml

MoveIt2 のコントローラマネージャ設定。`scaled_joint_trajectory_controller` を FollowJointTrajectory 型で定義しています。

## 関連リポジトリ

- **Kit App Template (UR5 可視化 + UDP ブリッジ)**: [HayatoShimada/ur5_isaac_temp](https://github.com/HayatoShimada/ur5_isaac_temp)

## License

MIT
