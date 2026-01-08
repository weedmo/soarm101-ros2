from setuptools import setup, find_packages
import os
from glob import glob

package_name = 'so-arm-101_bridge'

setup(
    name=package_name,
    version='0.1.0',
    python_requires='>=3.10',
    packages=find_packages(include=['so_arm_bridge', 'so_arm_bridge.*']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.py')),
        (os.path.join('share', package_name, 'urdf'), glob('urdf/*.urdf')),
        (os.path.join('share', package_name, 'urdf/assets'), glob('urdf/assets/*')),
    ],
    install_requires=[
        'setuptools',
        'pyserial>=3.5',
        'deepdiff>=7.0.1',
        'tqdm>=4.64.0',
        'feetech-servo-sdk>=1.0.0',
    ],
    zip_safe=True,
    maintainer='weed',
    maintainer_email='jjoonmo0212@gmail.com',
    description='SO-ARM-101 ROS2 Bridge with Python support and motor control',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'python_bridge_node = so_arm_bridge.python_bridge_node:main',
            'hardware_bridge_node = so_arm_bridge.hardware_bridge_node:main',
            # Legacy ZMQ relay (deprecated, use rosbridge instead)
            'zmq_relay_node = so_arm_bridge.zmq_relay_node:main',
        ],
    },
)
