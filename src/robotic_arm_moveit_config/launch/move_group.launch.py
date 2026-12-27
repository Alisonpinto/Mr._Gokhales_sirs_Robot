"""Launch MoveIt 2 move_group for robotic_arm_description."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import Command, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    desc_share = FindPackageShare("robotic_arm_description")
    moveit_share = FindPackageShare("robotic_arm_moveit_config")

    use_sim_time_arg = DeclareLaunchArgument(
        "use_sim_time",
        default_value="true",
        description="Use simulation clock if true",
    )
    use_rviz_arg = DeclareLaunchArgument(
        "use_rviz",
        default_value="false",
        description="Launch RViz2 with MoveIt MotionPlanning display",
    )
    standalone_arg = DeclareLaunchArgument(
        "standalone",
        default_value="false",
        description="Start robot_state_publisher and joint_state_publisher for standalone testing",
    )

    robot_description = ParameterValue(
        Command(
            [
                "xacro ",
                PathJoinSubstitution([desc_share, "urdf", "robotic_arm.urdf.xacro"]),
            ]
        ),
        value_type=str,
    )

    robot_description_semantic = ParameterValue(
        Command(
            [
                "cat ",
                PathJoinSubstitution([moveit_share, "config", "robotic_arm.srdf"]),
            ]
        ),
        value_type=str,
    )

    robot_state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        output="screen",
        parameters=[
            {
                "robot_description": robot_description,
                "use_sim_time": LaunchConfiguration("use_sim_time"),
            }
        ],
        condition=IfCondition(LaunchConfiguration("standalone")),
    )

    joint_state_publisher = Node(
        package="joint_state_publisher",
        executable="joint_state_publisher",
        output="screen",
        parameters=[{"use_sim_time": LaunchConfiguration("use_sim_time")}],
        condition=IfCondition(LaunchConfiguration("standalone")),
    )

    move_group = Node(
        package="moveit_ros_move_group",
        executable="move_group",
        output="screen",
        parameters=[
            {
                "robot_description": robot_description,
                "robot_description_semantic": robot_description_semantic,
                "planning_pipelines": ["ompl"],
                "default_planning_pipeline": "ompl",
                "use_sim_time": LaunchConfiguration("use_sim_time"),
            },
            PathJoinSubstitution([moveit_share, "config", "kinematics.yaml"]),
            PathJoinSubstitution([moveit_share, "config", "ompl_planning.yaml"]),
            PathJoinSubstitution([moveit_share, "config", "joint_limits.yaml"]),
            PathJoinSubstitution([moveit_share, "config", "moveit_controllers.yaml"]),
        ],
    )

    rviz2 = Node(
        package="rviz2",
        executable="rviz2",
        output="screen",
        arguments=[
            "-d",
            PathJoinSubstitution([moveit_share, "config", "moveit.rviz"]),
        ],
        parameters=[
            {
                "robot_description": robot_description,
                "robot_description_semantic": robot_description_semantic,
                "use_sim_time": LaunchConfiguration("use_sim_time"),
            },
            PathJoinSubstitution([moveit_share, "config", "kinematics.yaml"]),
        ],
        condition=IfCondition(LaunchConfiguration("use_rviz")),
    )

    return LaunchDescription(
        [
            use_sim_time_arg,
            use_rviz_arg,
            standalone_arg,
            robot_state_publisher,
            joint_state_publisher,
            move_group,
            rviz2,
        ]
    )
