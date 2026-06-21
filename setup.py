from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'udh1_navigation'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'params'), glob('params/*.yaml')),
        (os.path.join('share', package_name, 'maps'),   glob('maps/*')),  # ← ADICIONADO
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='UnipDroidians Robotics Team',
    maintainer_email='unipdroidians@gmail.com',
    description='ROS 2 package responsible for navigation, odometry, safety, localization, laser filtering, and map management for the UDH1 robotic platform.',
    license='MIT',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'base_driver = udh1_navigation.base_driver:main',
            'safe_stop = udh1_navigation.safe_stop:main',
            'initial_pose_publisher = udh1_navigation.initial_pose_publisher:main',
            'global_localization = udh1_navigation.global_localization:main',
        ],
    },
)