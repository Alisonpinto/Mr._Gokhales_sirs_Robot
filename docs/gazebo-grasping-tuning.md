# Gazebo Grasping Physics & Contact Tuning

## Environment & Physics Engine
- **ROS 2**: Lyrical (`gz_ros2_control` 3.0.9, `ros_gz_sim` 3.0.12)
- **Simulator**: Gazebo Sim 10 (`--force-version 10`), `max_step_size = 0.001 s` (1 kHz), `real_time_factor = 1.0`

## Contact Friction & Surface Compliance
Applied identically to `left_finger_link`, `right_finger_link` (`robotic_arm.urdf.xacro`), and `cube_red`, `cube_green`, `cube_blue` (`worlds/arm_world.sdf`):

| Parameter | Value | Rationale |
| :--- | :--- | :--- |
| `mu` / `mu1`, `mu2` | `1.5` | Increases tangential grip on 0.02 kg PLA cubes without solver instability. |
| `kp` | `100000.0` | Prevents rigid-body contact bounce/jitter on lightweight (20 g) cubes. |
| `kd` | `100.0` | Damps normal contact velocity at impact. |
| `min_depth` / `minDepth` | `0.001` m | Allows 1 mm contact penetration so grasp force remains steady without micro-bouncing. |
| `max_vel` / `maxVel` | `0.1` m/s | Caps contact penetration correction speed to eliminate sudden ejection. |

## Passive Gripper Joint Dynamics & PID Gains
Applied to `right_gear_joint`, `left_finger_joint`, `right_finger_joint`, `left_grip_link_joint`, and `right_grip_link_joint`:
- **Joint dynamics**: `damping = 0.02`, `friction = 0.01`
- **`JointPositionController` gains**: `p_gain = 8.0`, `i_gain = 0.05`, `d_gain = 0.8` (increased from `5.0 / 0.05 / 0.5` for symmetrical, well-damped finger tracking against cube contact forces).

## Known Limitations
- The finger collision geometry uses the original `gripper_1.stl` meshes directly; no mesh modification was performed to preserve CAD fidelity.
- Real-world servo backlash and PLA surface friction may differ slightly and require hardware calibration via `config/servo_calibration.yaml`.
