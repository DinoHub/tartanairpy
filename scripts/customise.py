import tartanair as ta

import numpy as np
import argparse

# For help with rotations.
from scipy.spatial.transform import Rotation

# Parse command line arguments
parser = argparse.ArgumentParser(description='Customize TartanAir dataset with custom camera models')
parser.add_argument('data_root', type=str, help='Root directory of TartanAir data')
args = parser.parse_args()

# Initialize TartanAir.
tartanair_data_root = args.data_root
ta.init(tartanair_data_root)

# --------- Customised camera setup ----------
# ROS (x forward, y left, z up) → TartanAir coordinate (x forward, y right, z down) conversion
R_conv_base = Rotation.from_euler('x', 90, degrees=True).as_matrix()

# # IMU 
# R_imu = Rotation.from_euler('y', 90, degrees=True).as_matrix()
# R_extra = Rotation.from_euler('z', 90, degrees=True).as_matrix()
# R_conv_base = R_conv_base @ R_imu @ R_extra

R_conv = R_conv_base

## front_left

# start off from T_cam_imu in ROS2 convention
# q_fl_ros = [-0.55339, 0.55339, -0.44018, 0.44018]
q_fl_ros = [0.0, 0.0, 0.0, 1.0] # front
# convert to rotation matrix
R_fl_ros = Rotation.from_quat(q_fl_ros).as_matrix()

R_raw_new_fl = (R_conv @ R_fl_ros @ R_conv.T).tolist() 
cam_model_fl = {'name': 'doublesphere',
                    'custom_name': 'front',
                    'raw_side': 'left',
                    'params':
                        {
                            'fx': 471.594410377,
                            'fy': 471.59215521,
                            'cx': 1220.10257631,
                            'cy': 975.7332865,
                            'width': 2472,
                            'height': 2064,
                            'alpha': 0.62709289,
                            'xi': -0.17667084,
                            'fov_degree': 200.0
                        },
                    'R_raw_new': R_raw_new_fl}

## front_right
# q_fr_ros = [0.0, 0.78261, -0.62252, 0.0]
q_fr_ros = [0.0, 0.0, -0.707, 0.707] # right
R_fr_ros = Rotation.from_quat(q_fr_ros).as_matrix()
R_raw_new_fr = (R_conv @ R_fr_ros @ R_conv.T).tolist()
cam_model_fr = {'name': 'doublesphere',
                    'custom_name': 'right',
                    'raw_side': 'left',
                    'params':
                        {
                            'fx': 471.594410377,
                            'fy': 471.59215521,
                            'cx': 1220.10257631,
                            'cy': 975.7332865,
                            'width': 2472,
                            'height': 2064,
                            'alpha': 0.62709289,
                            'xi': -0.17667084,
                            'fov_degree': 200.0
                        },
                    'R_raw_new': R_raw_new_fr}

## back_left
# q_bl_ros = [0.78261, 0.0, 0.0, -0.62252]
q_bl_ros = [0.0, 0.0, 0.707, 0.707] # left
R_bl_ros = Rotation.from_quat(q_bl_ros).as_matrix()
R_raw_new_bl = (R_conv @ R_bl_ros @ R_conv.T).tolist()
cam_model_bl = {'name': 'doublesphere',
                    'custom_name': 'left',
                    'raw_side': 'left',
                    'params':
                        {
                            'fx': 471.594410377,
                            'fy': 471.59215521,
                            'cx': 1220.10257631,
                            'cy': 975.7332865,
                            'width': 2472,
                            'height': 2064,
                            'alpha': 0.62709289,
                            'xi': -0.17667084,
                            'fov_degree': 200.0
                        },
                    'R_raw_new': R_raw_new_bl}

## back_right
# q_br_ros = [0.55339, 0.55339, -0.44018, -0.44018]
q_br_ros = [0.0, 0.0, 1.0, 0.0] # back
R_br_ros = Rotation.from_quat(q_br_ros).as_matrix()
R_raw_new_br = (R_conv @ R_br_ros @ R_conv.T).tolist()
cam_model_br = {'name': 'doublesphere',
                    'custom_name': 'back',
                    'raw_side': 'left',
                    'params':
                        {
                            'fx': 471.594410377,
                            'fy': 471.59215521,
                            'cx': 1220.10257631,
                            'cy': 975.7332865,
                            'width': 2472,
                            'height': 2064,
                            'alpha': 0.62709289,
                            'xi': -0.17667084,
                            'fov_degree': 200.0
                        },
                    'R_raw_new': R_raw_new_br}

# Customize the dataset.
ta.customize(env = ["Apocalyptic"],
             difficulty = ['easy', 'hard'],
             trajectory_id = ['P000', 'P001', 'P002', 'P003', 'P004'],#, 'P005', 'P006'],
             modality = ['image'],
             new_camera_models_params=[cam_model_fl, cam_model_fr, cam_model_bl, cam_model_br],
             num_workers = 4,
             device = "cuda") # or cpu