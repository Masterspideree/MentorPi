import os
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    params = os.path.expanduser(
        '~/ros2_ws/src/mentorpi/robot_config/joystick.yaml')
    return LaunchDescription([
        Node(
            package='joy',
            executable='joy_node',
            name='joy_node',
            parameters=[{'device_id': 0, 'deadzone': 0.1}],
        ),
        Node(
            package='teleop_twist_joy',
            executable='teleop_node',
            name='teleop_twist_joy_node',
            parameters=[params],
        ),
    ])
