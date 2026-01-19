#!/usr/bin/env python3
"""
TartanAir V2 to ROS Bag Converter

This script converts TartanAir V2 dataset to ROS bags with the following streams:
- 4 camera streams (front, right, left, back) at 10Hz from doublesphere cameras
- 1 IMU stream at 100Hz (accelerometer + gyroscope)

Directory structure:
data/
  <environment>/
    Data_easy/
      P000/
      P001/
      ...
    Data_hard/
      P000/
      P001/
      ...
"""

import os
import sys
import argparse
import cv2
import numpy as np
from pathlib import Path
from typing import List, Tuple
import rosbag
from sensor_msgs.msg import Image, Imu
from std_msgs.msg import Header
import rospy


class TartanAirToRosbag:
    """Converts TartanAir dataset to ROS bags."""
    
    # Camera configuration
    CAMERA_CONFIGS = {
        'front': 'image_lcam_custom0_front_doublesphere',
        'right': 'image_lcam_custom1_right_doublesphere',
        'left': 'image_lcam_custom2_left_doublesphere',
        'back': 'image_lcam_custom3_back_doublesphere'
    }
    
    CAMERA_FPS = 10  # Hz
    IMU_FPS = 100    # Hz
    
    def __init__(self, data_root: str):
        """
        Initialize the converter.
        
        Args:
            data_root: Path to the data/ directory containing environments
        """
        self.data_root = Path(data_root)
        
        if not self.data_root.exists():
            raise ValueError(f"Data root does not exist: {data_root}")
    
    def cv2_to_imgmsg(self, cv_image, encoding="bgr8"):
        """
        Convert OpenCV image to ROS Image message without cv_bridge.
        
        Args:
            cv_image: OpenCV image (numpy array)
            encoding: Image encoding (default: bgr8)
            
        Returns:
            sensor_msgs/Image message
        """
        img_msg = Image()
        img_msg.height = cv_image.shape[0]
        img_msg.width = cv_image.shape[1]
        img_msg.encoding = encoding
        img_msg.is_bigendian = 0
        img_msg.step = cv_image.shape[1] * cv_image.shape[2]
        img_msg.data = cv_image.tobytes()
        return img_msg
    
    def find_all_trajectories(self) -> List[Tuple[str, str, str]]:
        """
        Find all trajectories in the dataset.
        
        Returns:
            List of tuples (environment, difficulty, trajectory)
            e.g., [('Apocalyptic', 'Data_easy', 'P000'), ...]
        """
        trajectories = []
        
        # Iterate through environments
        for env_dir in sorted(self.data_root.iterdir()):
            if not env_dir.is_dir():
                continue
                
            # Iterate through difficulty levels
            for diff_dir in sorted(env_dir.iterdir()):
                if not diff_dir.is_dir() or not diff_dir.name.startswith('Data_'):
                    continue
                    
                # Iterate through trajectories
                for traj_dir in sorted(diff_dir.iterdir()):
                    if not traj_dir.is_dir() or not traj_dir.name.startswith('P'):
                        continue
                    
                    trajectories.append((env_dir.name, diff_dir.name, traj_dir.name))
        
        return trajectories
    
    def load_imu_data(self, trajectory_path: Path) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Load IMU data from trajectory.
        
        Args:
            trajectory_path: Path to trajectory directory (e.g., data/Apocalyptic/Data_easy/P000)
            
        Returns:
            Tuple of (timestamps, accelerations, gyroscope_data)
        """
        imu_dir = trajectory_path / 'imu'
        
        # Load timestamps (in seconds)
        timestamps = np.loadtxt(imu_dir / 'imu_time.txt')
        
        # Load accelerometer data (m/s^2)
        acc = np.loadtxt(imu_dir / 'acc.txt')
        
        # Load gyroscope data (rad/s)
        gyro = np.loadtxt(imu_dir / 'gyro.txt')
        
        return timestamps, acc, gyro
    
    def get_camera_images(self, trajectory_path: Path, camera_name: str) -> List[Path]:
        """
        Get sorted list of camera images.
        
        Args:
            trajectory_path: Path to trajectory directory
            camera_name: Name of camera ('front', 'right', 'left', 'back')
            
        Returns:
            Sorted list of image paths
        """
        camera_folder = self.CAMERA_CONFIGS[camera_name]
        image_dir = trajectory_path / camera_folder
        
        if not image_dir.exists():
            raise ValueError(f"Camera directory does not exist: {image_dir}")
        
        # Get all PNG images and sort them
        images = sorted(image_dir.glob('*.png'))
        return images
    
    def create_rosbag(self, environment: str, difficulty: str, trajectory: str, 
                     output_dir: str = None):
        """
        Create a ROS bag for a single trajectory.
        
        Args:
            environment: Environment name (e.g., 'Apocalyptic')
            difficulty: Difficulty level (e.g., 'Data_easy')
            trajectory: Trajectory name (e.g., 'P000')
            output_dir: Output directory for bag file (default: same as trajectory)
        """
        trajectory_path = self.data_root / environment / difficulty / trajectory
        
        if not trajectory_path.exists():
            print(f"Trajectory does not exist: {trajectory_path}")
            return
        
        # Determine output path
        if output_dir:
            output_path = Path(output_dir) / environment / difficulty
            output_path.mkdir(parents=True, exist_ok=True)
            bag_name = f"{trajectory}.bag"
        else:
            # Default: create bags/ folder at data_root with mirrored structure
            output_path = self.data_root / "bags" / environment / difficulty
            output_path.mkdir(parents=True, exist_ok=True)
            bag_name = f"{trajectory}.bag"
        
        bag_file = output_path / bag_name
        
        print(f"Creating ROS bag: {bag_file}")
        print(f"  Environment: {environment}")
        print(f"  Difficulty: {difficulty}")
        print(f"  Trajectory: {trajectory}")
        
        # Load IMU data
        print("  Loading IMU data...")
        imu_timestamps, acc_data, gyro_data = self.load_imu_data(trajectory_path)
        print(f"    Found {len(imu_timestamps)} IMU samples")
        
        # Load camera images
        print("  Loading camera images...")
        camera_images = {}
        for cam_name in self.CAMERA_CONFIGS.keys():
            try:
                images = self.get_camera_images(trajectory_path, cam_name)
                camera_images[cam_name] = images
                print(f"    {cam_name}: {len(images)} images")
            except ValueError as e:
                print(f"    Warning: {e}")
                camera_images[cam_name] = []
        
        # Check if all cameras have the same number of images
        num_frames = None
        for cam_name, images in camera_images.items():
            if len(images) > 0:
                if num_frames is None:
                    num_frames = len(images)
                elif num_frames != len(images):
                    print(f"    Warning: {cam_name} has different number of images ({len(images)} vs {num_frames})")
        
        if num_frames is None:
            print("  Error: No camera images found")
            return
        
        # Create ROS bag
        print("  Writing to bag file...")
        with rosbag.Bag(str(bag_file), 'w') as bag:
            # Write camera data
            for frame_idx in range(num_frames):
                # Camera timestamp (10Hz: 0.1s, 0.2s, 0.3s, ...)
                cam_timestamp_sec = (frame_idx + 1) * (1.0 / self.CAMERA_FPS)
                cam_timestamp = rospy.Time.from_sec(cam_timestamp_sec)
                
                for cam_name, images in camera_images.items():
                    if frame_idx >= len(images):
                        continue
                    
                    # Read image
                    img_path = images[frame_idx]
                    img = cv2.imread(str(img_path))
                    
                    if img is None:
                        print(f"    Warning: Could not read {img_path}")
                        continue
                    
                    # Convert to ROS Image message
                    img_msg = self.cv2_to_imgmsg(img, encoding="bgr8")
                    img_msg.header = Header()
                    img_msg.header.stamp = cam_timestamp
                    img_msg.header.frame_id = f"cam_{cam_name}"
                    
                    # Write to bag
                    topic = f"/camera/{cam_name}/image_raw"
                    bag.write(topic, img_msg, cam_timestamp)
                
                if (frame_idx + 1) % 50 == 0:
                    print(f"    Progress: {frame_idx + 1}/{num_frames} frames")
            
            print(f"  Wrote {num_frames} camera frames")
            
            # Write IMU data
            for imu_idx in range(len(imu_timestamps)):
                imu_timestamp = rospy.Time.from_sec(imu_timestamps[imu_idx])
                
                # Create IMU message
                imu_msg = Imu()
                imu_msg.header = Header()
                imu_msg.header.stamp = imu_timestamp
                imu_msg.header.frame_id = "imu"
                
                # Linear acceleration
                imu_msg.linear_acceleration.x = float(acc_data[imu_idx, 0])
                imu_msg.linear_acceleration.y = float(acc_data[imu_idx, 1])
                imu_msg.linear_acceleration.z = float(acc_data[imu_idx, 2])
                
                # Angular velocity
                imu_msg.angular_velocity.x = float(gyro_data[imu_idx, 0])
                imu_msg.angular_velocity.y = float(gyro_data[imu_idx, 1])
                imu_msg.angular_velocity.z = float(gyro_data[imu_idx, 2])
                
                # Write to bag
                bag.write("/imu/data", imu_msg, imu_timestamp)
            
            print(f"  Wrote {len(imu_timestamps)} IMU samples")
        
        print(f"✓ Successfully created: {bag_file}")
        print()
    
    def convert_all(self, output_dir: str = None):
        """
        Convert all trajectories in the dataset to ROS bags.
        
        Args:
            output_dir: Output directory for bag files (default: same as trajectory)
        """
        trajectories = self.find_all_trajectories()
        
        print(f"Found {len(trajectories)} trajectories to convert")
        print()
        
        for idx, (env, diff, traj) in enumerate(trajectories):
            print(f"[{idx + 1}/{len(trajectories)}]")
            self.create_rosbag(env, diff, traj, output_dir)
    
    def convert_specific(self, environment: str, difficulty: str, trajectory: str,
                        output_dir: str = None):
        """
        Convert a specific trajectory to ROS bag.
        
        Args:
            environment: Environment name (e.g., 'Apocalyptic')
            difficulty: Difficulty level (e.g., 'Data_easy')
            trajectory: Trajectory name (e.g., 'P000')
            output_dir: Output directory for bag file
        """
        self.create_rosbag(environment, difficulty, trajectory, output_dir)
    
    def list_trajectories(self):
        """
        List all available trajectories in the dataset.
        """
        trajectories = self.find_all_trajectories()
        
        if not trajectories:
            print("No trajectories found in the dataset.")
            return
        
        print(f"Found {len(trajectories)} trajectories:\n")
        
        # Group by environment and difficulty
        current_env = None
        current_diff = None
        
        for env, diff, traj in trajectories:
            if env != current_env:
                current_env = env
                print(f"\n{env}/")
                current_diff = None
            
            if diff != current_diff:
                current_diff = diff
                print(f"  {diff}/")
            
            print(f"    {traj}")
        
        print(f"\nTotal: {len(trajectories)} trajectories")


def main():
    parser = argparse.ArgumentParser(
        description='Convert TartanAir V2 dataset to ROS bags',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # List all available trajectories
  python tartanairv2_to_rosbag.py --data_root ./data --list
  
  # Convert all trajectories
  python tartanairv2_to_rosbag.py --data_root ./data --all
  
  # Convert specific trajectory
  python tartanairv2_to_rosbag.py --data_root ./data --env Apocalyptic --diff Data_easy --traj P000
  
  # Convert specific trajectory with custom output directory
  python tartanairv2_to_rosbag.py --data_root ./data --env Apocalyptic --diff Data_easy --traj P000 --output ./bags
        """
    )
    
    parser.add_argument('--data_root', type=str, required=True,
                       help='Path to data/ directory containing environments')
    parser.add_argument('--list', action='store_true',
                       help='List all available trajectories')
    parser.add_argument('--all', action='store_true',
                       help='Convert all trajectories')
    parser.add_argument('--env', type=str,
                       help='Environment name (e.g., Apocalyptic)')
    parser.add_argument('--diff', type=str,
                       help='Difficulty level (e.g., Data_easy)')
    parser.add_argument('--traj', type=str,
                       help='Trajectory name (e.g., P000)')
    parser.add_argument('--output', type=str,
                       help='Output directory for bag files (default: same as trajectory)')
    
    args = parser.parse_args()
    
    # Initialize converter
    converter = TartanAirToRosbag(args.data_root)
    
    if args.list:
        # List all trajectories
        converter.list_trajectories()
    elif args.all:
        # Convert all trajectories
        converter.convert_all(args.output)
    elif args.env and args.diff and args.traj:
        # Convert specific trajectory
        converter.convert_specific(args.env, args.diff, args.traj, args.output)
    else:
        parser.error("Either --list, --all, or (--env, --diff, --traj) must be specified")


if __name__ == '__main__':
    main()
