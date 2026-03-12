# ur5_isaac_moveit

ROS2 Humble 用 UR5 MoveIt2 パッケージ。
Isaac Sim 上の UR5 シミュレーションと連携し、RViz2 からモーションプランニング・実行を行います。

## アーキテクチャ更新: ros2_control への移行

これまでは独自の `trajectory_bridge.py` インターフェースを利用していましたが、現在は公式の **`ros2_control`** アーキテクチャ (`isaac_ros2_control` プラグイン) に完全に移行しています。

```
┌──────────────────────────────────────┐
│ MoveIt2 (move_group / OMPL)          │
│ ・RViz2 で Plan & Execute            │
└────────────┬─────────────────────────┘
             │ FollowJointTrajectory action
┌────────────┴─────────────────────────┐
│ ros2_control (controller_manager)    │
│ ・scaled_joint_trajectory_controller │
│ ・joint_state_broadcaster            │
└────────────┬─────────────────────────┘
             │ isaac_ros2_control Plugin (ハードウェアインターフェース)
┌────────────┴─────────────────────────┐
│ Isaac Sim (Omnigraph)                │
│ ・ROS2 ControlComponent              │
└──────────────────────────────────────┘
```

## 前提条件

- **ROS2 Humble** (`/opt/ros/humble/`)
- **MoveIt2**: `sudo apt install ros-humble-moveit`
- **UR パッケージ**: `sudo apt install ros-humble-ur-moveit-config ros-humble-ur-description`
- **Isaac Sim** と `omni.isaac.ros2_bridge` 拡張機能が有効であること

## ビルド

依存関係にあるパッケージ（`ur_client_library` など）と共にビルドします。

```bash
# ワークスペースに移動
cd ~/repos/src/isaac_sim/ros2_ws

# 依存リポジトリのクローン
cd src
git clone -b master https://github.com/UniversalRobots/Universal_Robots_Client_Library.git
cd ..

# ビルド
source /opt/ros/humble/setup.bash
colcon build --packages-select ur_client_library ur5_isaac_moveit
```

## 起動手順

起動は **1. ROS 2側の起動** と **2. Isaac Sim側のセットアップ** の両方が必要です。

### 1. ROS 2 側 (MoveIt 2 & RViz & コントローラー) の起動

ターミナルを開き、以下のコマンドを実行します。

```bash
cd ~/repos/src/isaac_sim/ros2_ws
source /opt/ros/humble/setup.bash
source install/setup.bash

# 【重要】ホスト-コンテナ間でROS 2 UDP通信を安定させるための環境変数設定
export ROS_DOMAIN_ID=0
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export FASTRTPS_DEFAULT_PROFILES_FILE=/home/user/repos/src/isaac_sim/fastrtps_profiles.xml

# Launchファイルの実行
ros2 launch ur5_isaac_moveit ur5_moveit_isaac.launch.py
```

※ 起動後、ターミナル上に `waiting for service /controller_manager/list_controllers to become available...` と表示されれば正常です。これは Isaac Sim 側からの接続を待っている状態です。

### 2. Isaac Sim 側の起動・連携

Isaac Sim を開き、Action Graph から `ros2_control` と連携するノードを構築します。

1. **Window > Visual Scripting > Action Graph** を開く。
2. 以下のノードを追加・接続します。
   - **On Playback Tick**: 実行タイミング（`Execution Input` へ接続）
   - **isaac_read_simulation_time**: （オプション）シミュレーション時間の同期用
   - **ROS2 Context**
   - **ROS2 ControlComponent**: Target Prim に制御対象のロボット（例: `/World/ur5`）を指定。
3. **Play（再生）** ボタンを押します。
4. Isaac Sim が再生されると、1で待機していた ROS 2 側のコントローラーが認識され、「You can start planning now!」というログが出力されます。

## 動作確認 (Plan & Execute)

1. RViz2 画面内で、UR5 の手先（エンドエフェクタ）のインタラクティブマーカーをドラッグして目標姿勢を設定します。
2. 左下の **MoveIt 2 制御パネル** の「Planning」タブの中にある **「Plan & Execute」** ボタンをクリックします。
3. 軌道生成が成功すると、RViz 上でロボットの残像が動き、同時に Isaac Sim 上の物理ロボットも連動して動きます。

## License

MIT
