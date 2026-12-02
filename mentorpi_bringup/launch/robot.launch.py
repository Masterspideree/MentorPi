"""Real-robot bringup for the MentorPi (what the robot-bringup service runs).
 
Starts: motor board driver, robot description (TF), odometry, LD19 lidar,
and the ascamera depth camera.
"""
import os
 
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import TimerAction
from launch.substitutions import Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
 
 
def generate_launch_description():
    # Hiwonder's robot description and odom_publisher read this variable.
    # setdefault only sets it if nothing else already did.
    os.environ.setdefault('MACHINE_TYPE', 'MentorPi_Mecanum')
 
    bringup_pkg = get_package_share_directory('mentorpi_bringup')
    controller_pkg = get_package_share_directory('controller')
    ascamera_pkg = get_package_share_directory('ascamera')
 
    # Our own description, with the simulation-only parts turned off
    xacro_file = os.path.join(bringup_pkg, 'urdf', 'robot.urdf.xacro')
    robot_description = ParameterValue(
        Command(['xacro ', xacro_file, ' sim_mode:=false']), value_type=str)
 
    # 1. Motor board driver (talks to the board through /dev/rrc)
    ros_robot_controller = Node(
        package='ros_robot_controller',
        executable='ros_robot_controller',
        output='screen',
    )
 
    # 2. Robot description -> TF tree
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[{'robot_description': robot_description,
                     'use_sim_time': False}],
    )
 
    # 3. Joint states for the wheel joints (so the wheel frames exist in TF)
    joint_state_publisher = Node(
        package='joint_state_publisher',
        executable='joint_state_publisher',
        name='joint_state_publisher',
        output='screen',
    )
 
    # 4. Odometry and motor commands. Waits 2 s for the board driver to start.
    #    The driver publishes odom_raw. We rename it to odom so the name
    #    matches the simulation. Teleop drives it on /controller/cmd_vel.
    odom_publisher = TimerAction(
        period=2.0,
        actions=[Node(
            package='controller',
            executable='odom_publisher',
            name='odom_publisher',
            output='screen',
            parameters=[
                os.path.join(controller_pkg, 'config', 'calibrate_params.yaml'),
                {'base_frame_id': 'base_footprint',
                 'odom_frame_id': 'odom',
                 'pub_odom_topic': True},
            ],
            remappings=[('odom_raw', 'odom')],
        )],
    )
 
    # 5. LD19 lidar. Same topic name as the simulation (scan_raw), and the
    #    frame is the lidar_frame link from our URDF (the driver default,
    #    base_laser, does not exist in our robot).
    ld19 = Node(
        package='ldlidar_stl_ros2',
        executable='ldlidar_stl_ros2_node',
        name='LD19',
        output='screen',
        parameters=[{
            'topic_name': 'scan',
            'product_name': 'LDLiDAR_LD19',
            'port_baudrate': 230400,
            'port_name': '/dev/ldlidar',
            'frame_id': 'lidar_frame',
            'laser_scan_dir': True,
            'enable_angle_crop_func': False,
            'angle_crop_min': 135.0,
            'angle_crop_max': 225.0,
        }],
        remappings=[('scan', 'scan_raw')],
    )
 
    # 6. ascamera depth camera. Lower fps or the sizes here if the Wi-Fi
    #    link or the Pi can't keep up.
    ascamera = Node(
        namespace='ascamera',
        package='ascamera',
        executable='ascamera_node',
        respawn=True,
        output='both',
        parameters=[
            {'usb_bus_no': -1},
            {'usb_path': 'null'},
            {'confiPath': '/home/eli/ros2_ws/src/ascamera/configurationfiles'},
            {'color_pcl': True},
            {'pub_tfTree': True},
            {'depth_width': 640},
            {'depth_height': 480},
            {'rgb_width': 640},
            {'rgb_height': 480},
            {'fps': 15},
        ],
    )
 
    # Camera optical frames (same rotation as the simulation:
    # roll -90 degrees, yaw -90 degrees)
    optical_link = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        arguments=['0', '0', '0', '-1.57', '0', '-1.57',
                   'depth_cam', 'ascamera_camera_link_0'],
    )
    optical_color = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        arguments=['0', '0', '0', '-1.57', '0', '-1.57',
                   'depth_cam', 'ascamera_color_0'],
    )
 
    return LaunchDescription([
        ros_robot_controller,
        robot_state_publisher,
        joint_state_publisher,
        odom_publisher,
        ld19,
        ascamera,
        optical_link,
        optical_color,
    ])
