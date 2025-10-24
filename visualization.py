#!/usr/bin/env python3

import rospy
import json
import threading
import time
import socket
import os
from http.server import HTTPServer, SimpleHTTPRequestHandler
from sensor_msgs.msg import Image
import cv2
from cv_bridge import CvBridge
import base64
import webbrowser
import numpy as np

# Global variables to store the data
lidar_data = None
yolop_detection_data = None
yolop_lane_data = None
data_lock = threading.Lock()

class DataHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        # Enable CORS for local development
        self.send_header('Access-Control-Allow-Origin', '*')
        SimpleHTTPRequestHandler.end_headers(self)
    
    def do_GET(self):
        if self.path == '/data':
            # Return the current data as JSON
            with data_lock:
                data = {
                    'lidar': lidar_data,
                    'yolop_detection': yolop_detection_data,
                    'yolop_lane': yolop_lane_data
                }
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(data).encode())
        else:
            # Serve static files
            return SimpleHTTPRequestHandler.do_GET(self)

def find_free_port():
    """Find a free port to run the HTTP server on"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('', 0))
        return s.getsockname()[1]

def lidar_callback(img_msg):
    """Process lidar image"""
    global lidar_data
    
    bridge = CvBridge()
    try:
        # Convert ROS Image message to OpenCV image using passthrough encoding
        cv_image = bridge.imgmsg_to_cv2(img_msg, desired_encoding="passthrough")
        rospy.loginfo(f"Received LiDAR image in visualization with shape: {cv_image.shape}")
        
        # Convert to JPEG and then to base64
        _, buffer = cv2.imencode('.jpg', cv_image, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
        jpg_as_text = base64.b64encode(buffer).decode('utf-8')
        
        with data_lock:
            lidar_data = jpg_as_text
            rospy.loginfo("Updated LiDAR data in visualization")
            
    except Exception as e:
        rospy.logerr(f"Error processing lidar image: {e}")
        rospy.logerr(f"Error type: {type(e)}")
        import traceback
        rospy.logerr(f"Traceback: {traceback.format_exc()}")

def yolop_detection_callback(img_msg):
    """Process YOLOP object detection result"""
    global yolop_detection_data
    
    bridge = CvBridge()
    try:
        # Convert ROS Image message to OpenCV image using passthrough encoding
        cv_image = bridge.imgmsg_to_cv2(img_msg, desired_encoding="passthrough")
        rospy.loginfo(f"Received object detection in visualization with shape: {cv_image.shape}")
        
        # Convert to JPEG and then to base64
        _, buffer = cv2.imencode('.jpg', cv_image, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
        jpg_as_text = base64.b64encode(buffer).decode('utf-8')
        
        with data_lock:
            yolop_detection_data = jpg_as_text
            rospy.loginfo("Updated object detection data in visualization")
            
    except Exception as e:
        rospy.logerr(f"Error processing YOLOP detection: {e}")
        rospy.logerr(f"Error type: {type(e)}")
        import traceback
        rospy.logerr(f"Traceback: {traceback.format_exc()}")

def yolop_lane_callback(img_msg):
    """Process YOLOP lane detection result"""
    global yolop_lane_data
    
    bridge = CvBridge()
    try:
        # Convert ROS Image message to OpenCV image using passthrough encoding
        cv_image = bridge.imgmsg_to_cv2(img_msg, desired_encoding="passthrough")
        rospy.loginfo(f"Received lane detection in visualization with shape: {cv_image.shape}")
        
        # Check if the image contains any non-zero pixels
        non_zero = np.count_nonzero(cv_image)
        rospy.loginfo(f"Found {non_zero} non-zero pixels in lane detection")
        
        # Check the unique values in the image
        unique_values = np.unique(cv_image)
        rospy.loginfo(f"Unique values in lane detection: {unique_values}")
        
        # Convert to JPEG and then to base64
        _, buffer = cv2.imencode('.jpg', cv_image, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
        jpg_as_text = base64.b64encode(buffer).decode('utf-8')
        
        with data_lock:
            yolop_lane_data = jpg_as_text
            rospy.loginfo("Updated lane detection data in visualization")
            
    except Exception as e:
        rospy.logerr(f"Error processing YOLOP lane detection: {e}")
        rospy.logerr(f"Error type: {type(e)}")
        import traceback
        rospy.logerr(f"Traceback: {traceback.format_exc()}")

def create_html_file(port):
    """Create the HTML file for visualization"""
    html_content = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Camera-Lidar Fusion Detection</title>
    <style>
        body {
            margin: 0;
            padding: 0;
            background-color: #222;
            color: white;
            font-family: Arial, sans-serif;
            display: flex;
            flex-direction: column;
            height: 100vh;
            overflow: hidden;
        }
        
        #logo {
            position: absolute;
            top: 10px;
            left: 10px;
            z-index: 10;
            display: flex;
            align-items: center;
            background: rgba(0,0,0,0.5);
            padding: 5px;
            border-radius: 5px;
        }
        
        #logo img {
            height: 50px;
        }
        
        #title {
            position: absolute;
            top: 10px;
            left: 50%;
            transform: translateX(-50%);
            font-size: 24px;
            font-weight: bold;
            z-index: 10;
            background: rgba(0,0,0,0.5);
            padding: 5px 15px;
            border-radius: 5px;
        }
        
        #image-container {
            flex: 1;
            display: flex;
            justify-content: center;
            align-items: center;
            width: 100%;
            height: 100%;
            padding: 0;
            margin: 0;
            position: relative;
        }
        
        #visualization {
            position: relative;
            width: 100%;
            height: 100%;
            display: flex;
            justify-content: center;
            align-items: center;
            margin: 0;
            padding: 0;
        }
        
        #lidar-image, #yolop-detection, #yolop-lane {
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            max-width: 100%;
            max-height: 100%;
            width: auto;
            height: auto;
            object-fit: contain;
        }
        
        #yolop-lane {
            opacity: 0.9;  /* Increase from 0.1 to 0.3 for better visibility */
            z-index: 4;
            pointer-events: none;
            mix-blend-mode: lighten;  /* Keep this if you added it */
        }
        
        #lidar-image {
            opacity: 1.0;
            z-index: 3;
            filter: brightness(1.2) contrast(1.15) saturate(1.2);
        }
        
        #yolop-detection {
            opacity: 0.8;
            z-index: 3;
            pointer-events: none;
        }
    </style>
</head>
<body>
    <div id="logo">
        <img src="logo.png" alt="Logo">
    </div>
    
    <div id="title">Camera-Lidar Fusion Detection</div>
    
    <div id="image-container">
        <div id="visualization">
            <img id="yolop-lane" src="data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==" alt="YOLOP Lane">
            <img id="lidar-image" src="data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==" alt="LiDAR Image">
            <img id="yolop-detection" src="data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==" alt="YOLOP Detection">
        </div>
    </div>

    <script>
        const dataUrl = 'http://localhost:${PORT}/data';
        let updateInterval;
        
        function updateImages(data) {
            if (data.yolop_lane) {
                document.getElementById('yolop-lane').src = 'data:image/jpeg;base64,' + data.yolop_lane;
            }
            if (data.lidar) {
                document.getElementById('lidar-image').src = 'data:image/jpeg;base64,' + data.lidar;
            }
            if (data.yolop_detection) {
                document.getElementById('yolop-detection').src = 'data:image/jpeg;base64,' + data.yolop_detection;
            }
        }
        
        function fetchData() {
            fetch(dataUrl)
                .then(response => response.json())
                .then(data => {
                    updateImages(data);
                })
                .catch(error => {
                    console.error('Error fetching data:', error);
                });
        }
        
        // Start fetching data immediately, then at regular intervals
        fetchData();
        updateInterval = setInterval(fetchData, 100);
        
        // Handle page visibility changes to conserve resources
        document.addEventListener('visibilitychange', function() {
            if (document.hidden) {
                clearInterval(updateInterval);
            } else {
                fetchData(); // Fetch immediately when becoming visible
                updateInterval = setInterval(fetchData, 100);
            }
        });
    </script>
</body>
</html>
""".replace('${PORT}', str(port))

    # Write HTML file
    with open("visualization.html", "w") as f:
        f.write(html_content)
    
    print(f"Created visualization HTML file: {os.path.abspath('visualization.html')}")

def main():
    # Initialize ROS node
    rospy.init_node('visualization_node', anonymous=True)
    rospy.loginfo("Initializing visualization node...")
    
    # Subscribe to the LiDAR and YOLOP topics
    rospy.loginfo("Setting up subscribers...")
    rospy.Subscriber('/output/projected_image', Image, lidar_callback)
    rospy.Subscriber('/output/lane_detection', Image, yolop_lane_callback)
    rospy.Subscriber('/output/object_detection', Image, yolop_detection_callback)
    
    rospy.loginfo("Subscribed to topics:")
    rospy.loginfo("  - /output/projected_image")
    rospy.loginfo("  - /output/lane_detection")
    rospy.loginfo("  - /output/object_detection")
    
    # Find a free port
    port = find_free_port()
    rospy.loginfo(f"Using port: {port}")
    
    # Create the HTML visualization file
    create_html_file(port)
    
    # Change to the directory where the script is located
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    # Start HTTP server
    server_address = ('localhost', port)
    httpd = HTTPServer(server_address, DataHandler)
    
    rospy.loginfo(f"Starting web server at http://localhost:{port}")
    
    # Open the visualization in the default browser
    webbrowser.open(f"http://localhost:{port}/visualization.html")
    
    # Start server in a separate thread
    server_thread = threading.Thread(target=httpd.serve_forever)
    server_thread.daemon = True
    server_thread.start()
    
    rospy.loginfo("Visualization node initialization complete")
    
    # Keep the main thread alive for ROS callbacks
    try:
        rospy.spin()
    except KeyboardInterrupt:
        rospy.loginfo("Shutting down...")
    finally:
        httpd.shutdown()
        rospy.loginfo("Web server stopped")

if __name__ == "__main__":
    main()