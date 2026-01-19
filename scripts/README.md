# TartanAir Scripts Documentation

This directory contains utility scripts for working with the TartanAir dataset. All scripts accept the data directory path as a command-line argument for flexibility.

Before running any of these scripts, you will need to first install this repo as a pip package in development mode: 

```bash
(your_venv) pip install -e <repo_root_dir>
```

---

## 1. `download.py`

### Purpose
Downloads TartanAir v2 dataset from either HuggingFace or AirLab storage servers. This script demonstrates how to use the TartanAir Python API to download specific environments, difficulties, modalities, and camera views.

### Usage
```bash
python scripts/download.py <data_root_path>
```

**Arguments:**
- `data_root_path`: Root directory where TartanAir data will be downloaded

**Example:**
```bash
python scripts/download.py /path/to/tartanair/data
```

### Customization
The script is designed to be easily customized by editing the code directly. Key parameters you can modify:

#### 1. **Environments** (`env`)
```python
env = ["ArchVizTinyHouseDay"]
# Or multiple environments:
# env = ["ArchVizTinyHouseDay", "ForestEnv", "Gascola"]
```

Available environments include: `AbandonedCable`, `AbandonedFactory`, `Apocalyptic`, `ArchVizTinyHouseDay`, `ForestEnv`, `Gascola`, `Hospital`, `JapaneseAlley`, `ModernCityDowntown`, `OldTownNight`, and many more.

#### 2. **Difficulty Levels** (`difficulty`)
```python
difficulty = ['easy']  # Options: 'easy', 'hard'
# Or both:
# difficulty = ['easy', 'hard']
```

#### 3. **Modalities** (`modality`)
```python
modality = ['image', 'imu']
# Available options: 'image', 'depth', 'seg', 'imu', 'lidar', 'flow'
```

#### 4. **Camera Names** (`camera_name`)
```python
camera_name = ['lcam_front', 'lcam_left']
# Available cameras: 
# 'lcam_front', 'lcam_left', 'lcam_right', 'lcam_back', 'lcam_top', 'lcam_bottom',
# 'rcam_front', 'rcam_left', 'rcam_right', 'rcam_back', 'rcam_top', 'rcam_bottom',
# 'lcam_fish', 'rcam_fish', 'lcam_equirect', 'rcam_equirect'
```

**Note:** IMU and LIDAR modalities do not require camera names.

#### 5. **Download Options**
```python
unzip = True              # Automatically unzip files after download
data_source = 'airlab'    # Choose 'huggingface' or 'airlab'
delete_zip = False        # Delete zip files after extraction
num_workers = 8           # Number of parallel download workers
```

#### 6. **Download Entire Dataset**
Uncomment the following code block to download everything:
```python
all_data = ta.get_all_data()
ta.download(**all_data, unzip=True, num_workers=8)
```

---

## 2. `customise.py`

### Purpose
Customizes TartanAir dataset by generating images from custom camera models. This is useful when you need specific camera configurations (e.g., different FOV, resolution, or camera positions) that differ from the default TartanAir cameras.

### Usage
```bash
python scripts/customise.py <data_root_path>
```

**Arguments:**
- `data_root_path`: Root directory containing existing TartanAir data

**Example:**
```bash
python scripts/customise.py /path/to/tartanair/data
```

### What It Does
The script demonstrates customizing a dataset with **4 double-sphere cameras** positioned in cardinal directions (front, right, left, back) with specific camera parameters and rotations.

### Key Customization Parameters

#### 1. **Camera Model Definition**
Each camera is defined with:
- **Camera Type**: `'doublesphere'` (fisheye camera model)
- **Custom Name**: User-defined name (e.g., `'front'`, `'right'`)
- **Raw Side**: Which TartanAir camera to use as source (`'left'` or `'right'`)
- **Intrinsic Parameters**:
  - `fx`, `fy`: Focal lengths
  - `cx`, `cy`: Principal point
  - `width`, `height`: Image dimensions
  - `alpha`, `xi`: Double-sphere model parameters
  - `fov_degree`: Field of view
- **Rotation Matrix** (`R_raw_new`): 3x3 rotation from original to new camera orientation

#### 2. **Coordinate Frame Conversion**
```python
# ROS (x forward, y left, z up) → TartanAir (x forward, y right, z down)
R_conv_base = Rotation.from_euler('x', 90, degrees=True).as_matrix()
```

#### 3. **Camera Rotations**
Example for front-facing camera:
```python
q_fl_ros = [0.0, 0.0, 0.0, 1.0]  # Quaternion in ROS convention
R_fl_ros = Rotation.from_quat(q_fl_ros).as_matrix()
R_raw_new_fl = (R_conv @ R_fl_ros @ R_conv.T).tolist()
```

#### 4. **Dataset Selection**
```python
ta.customize(
    env = ["Apocalyptic"],
    difficulty = ['easy', 'hard'],
    trajectory_id = ['P000', 'P001', 'P002', 'P003', 'P004'],
    modality = ['image'],
    new_camera_models_params=[cam_model_fl, cam_model_fr, cam_model_bl, cam_model_br],
    num_workers = 4,
    device = "cuda"  # or "cpu"
)
```

### How to Customize
1. **Modify camera parameters** to match your target camera specifications
2. **Adjust rotations** to orient cameras as needed
3. **Select environments and trajectories** you want to process
4. **Set `device`** to `"cuda"` for GPU acceleration or `"cpu"` for CPU processing

### Requirements
- Requires downloaded TartanAir data with the source modality (usually `image`)
- GPU recommended for faster processing

---

## 3. `tartanairv2_to_rosbag.py`

### Purpose
Converts TartanAir v2 dataset to ROS bag format for easy integration with ROS-based robotics pipelines. Creates synchronized bags with camera and IMU data.

### Usage

#### List Available Trajectories
```bash
python scripts/tartanairv2_to_rosbag.py --data_root <data_path> --list
```

#### Convert All Trajectories
```bash
python scripts/tartanairv2_to_rosbag.py --data_root <data_path> --all [--output <output_path>]
```

#### Convert Specific Trajectory
```bash
python scripts/tartanairv2_to_rosbag.py --data_root <data_path> \
    --env <environment> --diff <difficulty> --traj <trajectory> \
    [--output <output_path>]
```

### Examples
```bash
# List all available trajectories
python scripts/tartanairv2_to_rosbag.py --data_root ./data --list

# Convert all trajectories to default bags/ directory
python scripts/tartanairv2_to_rosbag.py --data_root ./data --all

# Convert specific trajectory
python scripts/tartanairv2_to_rosbag.py --data_root ./data \
    --env Apocalyptic --diff Data_easy --traj P000

# Convert with custom output directory
python scripts/tartanairv2_to_rosbag.py --data_root ./data \
    --env Apocalyptic --diff Data_easy --traj P000 --output ./my_bags
```

### ROS Bag Contents

#### Camera Topics (10 Hz)
The script expects customized camera data from `customise.py` with the following naming convention:
- `/camera/front/image_raw` - Front camera (BGR8)
- `/camera/right/image_raw` - Right camera (BGR8)
- `/camera/left/image_raw` - Left camera (BGR8)
- `/camera/back/image_raw` - Back camera (BGR8)

#### IMU Topic (100 Hz)
- `/imu/data` - IMU data with linear acceleration and angular velocity

### Expected Data Structure

The script expects the following directory structure:

```
data/
├── <environment>/              # e.g., Apocalyptic
│   ├── Data_easy/
│   │   ├── P000/
│   │   │   ├── image_lcam_custom0_front_doublesphere/
│   │   │   │   ├── 000000.png
│   │   │   │   ├── 000001.png
│   │   │   │   └── ...
│   │   │   ├── image_lcam_custom1_right_doublesphere/
│   │   │   ├── image_lcam_custom2_left_doublesphere/
│   │   │   ├── image_lcam_custom3_back_doublesphere/
│   │   │   └── imu/
│   │   │       ├── imu_time.txt       # Timestamps in seconds
│   │   │       ├── acc.txt            # Accelerometer data (m/s²)
│   │   │       └── gyro.txt           # Gyroscope data (rad/s)
│   │   ├── P001/
│   │   └── ...
│   └── Data_hard/
│       └── ...
└── ...
```

### Output Structure

By default, bags are created in:
```
data/
├── bags/
│   └── <environment>/
│       └── <difficulty>/
│           └── <trajectory>.bag
```

Or in custom output directory:
```
<output_dir>/
└── <environment>/
    └── <difficulty>/
        └── <trajectory>.bag
```

### Assumptions and Requirements

1. **Customized Camera Data**: The script expects camera images generated by `customise.py` with specific folder names:
   - `image_lcam_custom0_front_doublesphere/`
   - `image_lcam_custom1_right_doublesphere/`
   - `image_lcam_custom2_left_doublesphere/`
   - `image_lcam_custom3_back_doublesphere/`

2. **Image Format**: All camera images must be PNG files

3. **IMU Data Files**:
   - `imu_time.txt`: Single column of timestamps (seconds)
   - `acc.txt`: 3 columns (x, y, z) of accelerometer data (m/s²)
   - `gyro.txt`: 3 columns (x, y, z) of gyroscope data (rad/s)

4. **Synchronized Frames**: All camera folders should contain the same number of images

5. **Frame Rates**:
   - Camera images are timestamped at 10 Hz (0.1s intervals)
   - IMU data uses timestamps from `imu_time.txt`

6. **Dependencies**:
   - `rospy`, `rosbag`, `sensor_msgs`, `std_msgs`
   - `opencv-python` (cv2)
   - `numpy`

### Notes
- If any camera directory is missing, the script will warn but continue processing available cameras
- The script does **not** require `cv_bridge`; it implements its own image conversion
- Progress is printed every 50 frames during conversion

---

## Typical Workflow

1. **Download Data**:
   ```bash
   python scripts/download.py /path/to/data
   ```

2. **Customize Cameras** (if needed):
   ```bash
   python scripts/customise.py /path/to/data
   ```

3. **Convert to ROS Bags**:
   ```bash
   python scripts/tartanairv2_to_rosbag.py --data_root /path/to/data --all
   ```

---

## Dependencies

Install required packages:
```bash
pip install tartanair numpy scipy opencv-python

# For ROS bag conversion:
pip install rospy rosbag sensor_msgs std_msgs
```

Or install from the main directory:
```bash
cd /path/to/tartanairpy
pip install -e .
```

---

## Additional Resources

- [TartanAir Official Documentation](https://tartanair.org/)
- [TartanAir GitHub Repository](https://github.com/castacks/tartanairpy)
- [Double Sphere Camera Model](https://vision.in.tum.de/research/vslam/double-sphere)
