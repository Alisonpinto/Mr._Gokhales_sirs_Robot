"""Unified Gazebo Sim + ROS 2 launch file for robotic_arm_description."""

import os

from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    ExecuteProcess,
    GroupAction,
    IncludeLaunchDescription,
    RegisterEventHandler,
    SetEnvironmentVariable,
)
from launch.conditions import IfCondition
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import (
    Command,
    EnvironmentVariable,
    FindExecutable,
    LaunchConfiguration,
    PathJoinSubstitution,
)
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    pkg_share = FindPackageShare("robotic_arm_description")

    use_rviz_arg = DeclareLaunchArgument(
        "use_rviz",
        default_value="false",
        description="Whether to launch RViz2",
    )
    use_sim_time_arg = DeclareLaunchArgument(
        "use_sim_time",
        default_value="true",
        description="Use simulation clock",
    )
    use_moveit_arg = DeclareLaunchArgument(
        "use_moveit",
        default_value="true",
        description="Enable ros2_control trajectory controllers and MoveIt 2",
    )
    use_sim_time = LaunchConfiguration("use_sim_time")

    fastdds_transport = SetEnvironmentVariable(
        name="FASTDDS_BUILTIN_TRANSPORTS",
        value="UDPv4",
    )

    gz_resource_path = SetEnvironmentVariable(
        name="GZ_SIM_RESOURCE_PATH",
        value=[
            EnvironmentVariable("GZ_SIM_RESOURCE_PATH", default_value=""),
            os.pathsep,
            PathJoinSubstitution([pkg_share, ".."]),
        ],
    )

    robot_description = ParameterValue(
        Command(
            [
                FindExecutable(name="xacro"),
                " ",
                PathJoinSubstitution([pkg_share, "urdf", "robotic_arm.urdf.xacro"]),
            ]
        ),
        value_type=str,
    )

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution(
                [FindPackageShare("ros_gz_sim"), "launch", "gz_sim.launch.py"]
            )
        ),
        launch_arguments={
            "gz_args": [
                '"',
                PathJoinSubstitution([pkg_share, "worlds", "arm_world.sdf"]),
                '" -r',
            ],
            "on_exit_shutdown": "true",
        }.items(),
    )

    robot_state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        output="screen",
        parameters=[
            {
                "robot_description": robot_description,
                "use_sim_time": use_sim_time,
            }
        ],
    )

    spawn_robot = Node(
        package="ros_gz_sim",
        executable="create",
        output="screen",
        arguments=[
            "-world", "arm_world",
            "-topic", "/robot_description",
            "-name", "robotic_arm",
            "-x", "0.2",
            "-y", "0.0",
            "-z", "1.025",
        ],
    )

    gripper_bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        name="gripper_bridge",
        parameters=[
            {
                "config_file": PathJoinSubstitution(
                    [pkg_share, "config", "gripper_bridge.yaml"]
                ),
                "use_sim_time": use_sim_time,
            }
        ],
        output="screen",
    )

    gripper_mimic_bridge = ExecuteProcess(
        cmd=[
            "python3",
            PathJoinSubstitution([pkg_share, "scripts", "gripper_mimic_bridge.py"]),
        ],
        output="screen",
    )

    # RViz2 is a top-level node gated only by use_rviz.
    # It does NOT depend on the spawn process exiting.
    rviz2 = Node(
        package="rviz2",
        executable="rviz2",
        name="rviz2",
        arguments=[
            "-d",
            PathJoinSubstitution(
                [
                    FindPackageShare("robotic_arm_moveit_config"),
                    "config",
                    "moveit.rviz",
                ]
            ),
        ],
        parameters=[
            {
                "robot_description": robot_description,
                "robot_description_semantic": ParameterValue(
                    Command(
                        [
                            "cat ",
                            PathJoinSubstitution(
                                [
                                    FindPackageShare("robotic_arm_moveit_config"),
                                    "config",
                                    "robotic_arm.srdf",
                                ]
                            ),
                        ]
                    ),
                    value_type=str,
                ),
                "use_sim_time": use_sim_time,
            },
            PathJoinSubstitution(
                [
                    FindPackageShare("robotic_arm_moveit_config"),
                    "config",
                    "kinematics.yaml",
                ]
            ),
        ],
        condition=IfCondition(LaunchConfiguration("use_rviz")),
        output="screen",
    )

    clock_bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        name="clock_bridge",
        arguments=["/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock"],
        output="screen",
    )

    joint_state_broadcaster_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=[
            "joint_state_broadcaster",
            "--controller-manager",
            "/controller_manager",
            "--controller-manager-timeout",
            "120",
            "--param-file",
            PathJoinSubstitution(
                [pkg_share, "gazebo", "config", "robot_controllers.yaml"]
            ),
        ],
        condition=IfCondition(LaunchConfiguration("use_moveit")),
        output="screen",
    )

    arm_controller_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=[
            "arm_controller",
            "--controller-manager",
            "/controller_manager",
            "--controller-manager-timeout",
            "120",
            "--param-file",
            PathJoinSubstitution(
                [pkg_share, "gazebo", "config", "robot_controllers.yaml"]
            ),
        ],
        condition=IfCondition(LaunchConfiguration("use_moveit")),
        output="screen",
    )

    gripper_controller_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=[
            "gripper_controller",
            "--controller-manager",
            "/controller_manager",
            "--controller-manager-timeout",
            "120",
            "--param-file",
            PathJoinSubstitution(
                [pkg_share, "gazebo", "config", "robot_controllers.yaml"]
            ),
        ],
        condition=IfCondition(LaunchConfiguration("use_moveit")),
        output="screen",
    )

    move_group = GroupAction(
        actions=[
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(
                    PathJoinSubstitution(
                        [
                            FindPackageShare("robotic_arm_moveit_config"),
                            "launch",
                            "move_group.launch.py",
                        ]
                    )
                ),
                launch_arguments={
                    "use_sim_time": "true",
                    "use_rviz": "false",
                    "standalone": "false",
                }.items(),
            )
        ],
        condition=IfCondition(LaunchConfiguration("use_moveit")),
    )

    # Bridge, mimic, and joint_state_broadcaster wait for spawn_robot.
    start_after_spawn = RegisterEventHandler(
        OnProcessExit(
            target_action=spawn_robot,
            on_exit=[
                gripper_bridge,
                gripper_mimic_bridge,
                joint_state_broadcaster_spawner,
            ],
        )
    )
    start_arm_after_jsb = RegisterEventHandler(
        OnProcessExit(
            target_action=joint_state_broadcaster_spawner,
            on_exit=[arm_controller_spawner],
        )
    )
    start_gripper_after_arm = RegisterEventHandler(
        OnProcessExit(
            target_action=arm_controller_spawner,
            on_exit=[gripper_controller_spawner],
        )
    )

    return LaunchDescription(
        [
            use_rviz_arg,
            use_sim_time_arg,
            use_moveit_arg,
            fastdds_transport,
            gz_resource_path,
            gazebo,
            robot_state_publisher,
            clock_bridge,
            spawn_robot,
            start_after_spawn,
            start_arm_after_jsb,
            start_gripper_after_arm,
            rviz2,
            move_group,
        ]
    )