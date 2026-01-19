import tartanair as ta
import argparse

# Parse command line arguments
parser = argparse.ArgumentParser(description='Download TartanAir v2 dataset')
parser.add_argument('data_root', type=str, help='Root directory to download TartanAir data')
args = parser.parse_args()

# Initialize TartanAir.
tartanair_data_root = args.data_root
ta.init(tartanair_data_root)

ta.download(
            env = ["ArchVizTinyHouseDay"],
            # env = ["ArchVizTinyHouseDay", "ForestEnv", "Gascola"],
            difficulty = ['easy'], # this can be 'easy', and/or 'hard'
            modality = ['image', 
                # 'depth', 
                # 'seg', 
                'imu'], # available modalities are: image', 'depth', 'seg', 'imu', 'lidar', 'flow'
            camera_name = [
                'lcam_front', 
                'lcam_left'
                ],
            unzip = True,
            data_source = 'airlab', # choose between 'huggingface' and 'airlab'
            # delete_zip = False,
            # num_workers = 8
            ) # unzip files autonomously after download

# To download the entire dataset
# all_data = ta.get_all_data() # this will fill in all available TAv2 data for env, difficulty, modality and camera_name
# ta.download(**all_data,
#             unzip = True,
#             num_workers = 8)
