"""Isaac SimのROS2ブリッジと連携してUR5用MoveIt2を起動するLaunchファイル。

既存の ur_moveit_config のlaunchファイルを利用し、以下の設定を追加します：
- コンテナ間DDS通信（Docker環境等）のためのFastRTPSプロファイル設定
- isaac_ros2_control プラグインを通じたROS2の標準コントローラーマネージャ
- シミュレーション時間(use_sim_time)の設定

使い方:
    # 最初にFastRTPSプロファイルを設定します（環境変数）:
    export FASTRTPS_DEFAULT_PROFILES_FILE=$(ros2 pkg prefix ur5_isaac_moveit)/share/ur5_isaac_moveit/config/fastrtps_profile.xml
    export RMW_IMPLEMENTATION=rmw_fastrtps_cpp

    # その後、このLaunchファイルを実行します:
    ros2 launch ur5_isaac_moveit ur5_moveit_isaac.launch.py
"""

import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, SetEnvironmentVariable
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution, Command
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    # 各種パッケージの共有ディレクトリのパスを取得
    # これにより、パッケージ内のリソース(設定ファイルや他のlaunchファイル)へのフルパスを動的に解決できます
    ur5_isaac_share = get_package_share_directory("ur5_isaac_moveit")
    ur_moveit_config_share = get_package_share_directory("ur_moveit_config")

    # Isaac SimがDocker等のコンテナ環境で動いている場合、確実にROS2ネットワークで通信できるように
    # UDPトランスポートのみを許可する（または特定の通信設定を強制する）FastRTPSプロファイルへのパスを定義
    fastrtps_profile = os.path.join(ur5_isaac_share, "config", "fastrtps_profile.xml")

    # URロボットの公式MoveIt設定パッケージ（ur_moveit_config）の標準launchファイルを読み込む設定
    # ロボットアームのURDFのロード、モーションプランニングの中枢、RVizの立ち上げなどを行います
    ur_moveit_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(ur_moveit_config_share, "launch", "ur_moveit.launch.py")
        ),
        launch_arguments={
            "ur_type": "ur5",           # ロボットの種類をUR5に指定
            "use_sim_time": "false",     # シミュレーション時間を使用する (Isaac Sim側のクロックと同期)
            "launch_rviz": "true",      # モーションプランニング用のGUIツール(RViz2)を起動
            "launch_servo": "false",    # リアルタイムサーボ制御機能は無効にする
        }.items(),
    )

    # Isaac Sim 用のカスタムURDF (ros2_control 用プラグイン設定入り)
    ur5_isaac_urdf = os.path.join(ur5_isaac_share, "urdf", "ur5_isaac.urdf.xacro")
    robot_description_content = Command(['xacro ', ur5_isaac_urdf])

    # ros2_control の設定ファイルパス
    ros2_controllers_path = os.path.join(ur5_isaac_share, "config", "ur5_controllers.yaml")

    # Instead of controller_manager spawners, we launch our custom Python bridge
    trajectory_bridge_node = Node(
        package="ur5_isaac_moveit",
        executable="trajectory_bridge.py",
        name="isaac_trajectory_bridge",
        output="screen"
    )

    # Return the explicit LaunchDescription
    return LaunchDescription(
        [
            # ROS 2 のDDS実装をFastRTPSに変更し、専用のプロファイル（UDP通信用）を環境変数としてセットする
            # この設定がないと、ホストOSとDockerコンテナ間のIsaac Sim通信が確立しないことが多い
            SetEnvironmentVariable("FASTRTPS_DEFAULT_PROFILES_FILE", fastrtps_profile),
            SetEnvironmentVariable("RMW_IMPLEMENTATION", "rmw_fastrtps_cpp"),
            
            # Start RViz/MoveIt nodes
            ur_moveit_launch,
            
            # Start the custom bridge
            trajectory_bridge_node,
        ]
    )
