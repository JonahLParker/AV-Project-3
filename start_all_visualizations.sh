#!/bin/bash

# Define the paths to your directories
POINTPILLARS_DIR="/home/eeavlab/Desktop/shuttle_scenarios/PointPillars"
YOLOP_CAM_LIDAR_FUSION_DIR="/home/eeavlab/Desktop/shuttle_scenarios/YOLOP_and_cam_lidar_fusion"

# Define the environments for each directory
POINTPILLARS_ENV="env"
YOLOP_CAM_LIDAR_FUSION_ENV="env"

# Function to run a command in a specific directory with a specific environment in a new terminal
run_in_terminal() {
    local directory=$1
    local env_name=$2
    local command=$3
    local title=$4
    
    # Alternative for virtualenv instead of conda
    gnome-terminal --title="$title" --working-directory="$directory" -- bash -c "source $env_name/bin/activate && $command; exec bash"
}

echo "Starting all visualization components..."

# Run lidar_object_detection.py in PointPillars directory
run_in_terminal "$POINTPILLARS_DIR" "$POINTPILLARS_ENV" "python lidar_object_detection.py" "LiDAR Object Detection"

# Wait a bit for the first script to initialize
sleep 2

# Run visualization.py in PointPillars directory
run_in_terminal "$POINTPILLARS_DIR" "$POINTPILLARS_ENV" "python visualization.py" "LiDAR Object Detection"

# Wait a bit before starting the next set
sleep 2

# Run cam_lidar_projection_v2.py in cam_lidar_fusion directory
run_in_terminal "$YOLOP_CAM_LIDAR_FUSION_DIR" "$YOLOP_CAM_LIDAR_FUSION_ENV" "python cam_lidar_projection_v2.py" "Camera-LiDAR Projection"

# Wait a bit for the projection script to initialize
sleep 2

# Run visualization.py in cam_lidar_fusion directory
run_in_terminal "$YOLOP_CAM_LIDAR_FUSION_DIR" "$YOLOP_CAM_LIDAR_FUSION_ENV" "python visualization.py" "Camera-LiDAR Visualization"

# Wait a bit for the projection script to initialize
sleep 2

# Run visualization.py in cam_lidar_fusion directory
run_in_terminal "$YOLOP_CAM_LIDAR_FUSION_DIR" "$YOLOP_CAM_LIDAR_FUSION_ENV" "python tools/ros_detector.py" "YOLOP"

# Wait a bit for the projection script to initialize
sleep 2

# Run visualization.py in cam_lidar_fusion directory
run_in_terminal "$YOLOP_CAM_LIDAR_FUSION_DIR" "$YOLOP_CAM_LIDAR_FUSION_ENV" "./yolop_visualization.py" "YOLOP"

echo "All components started."
