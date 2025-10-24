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

# Global variable to store the YOLOP result data
yolop_data = None
data_lock = threading.Lock()

class DataHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        # Enable CORS for local development
        self.send_header('Access-Control-Allow-Origin', '*')
        SimpleHTTPRequestHandler.end_headers(self)
    
    def do_GET(self):
        if self.path == '/data':
            # Return the current YOLOP result data as JSON
            with data_lock:
                data = {
                    'yolop_result': yolop_data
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

def yolop_callback(img_msg):
    """Process YOLOP result"""
    global yolop_data
    
    bridge = CvBridge()
    try:
        # Convert ROS Image message to OpenCV image using passthrough encoding
        cv_image = bridge.imgmsg_to_cv2(img_msg, desired_encoding="passthrough")
        
        # Convert to JPEG and then to base64
        _, buffer = cv2.imencode('.jpg', cv_image, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
        jpg_as_text = base64.b64encode(buffer).decode('utf-8')
        
        with data_lock:
            yolop_data = jpg_as_text
            
    except Exception as e:
        rospy.logerr(f"Error processing YOLOP result: {e}")

def create_html_file(port):
    """Create the HTML file for visualization"""
    html_content = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Multi-Task Detection</title>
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
            overflow: hidden;
        }
        
        #visualization {
            position: relative;
            width: 80%;
            height: 100%;
            display: flex;
            justify-content: center;
            align-items: center;
            margin: 0;
            padding: 0;
        }
        
        #yolop-image {
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            max-width: 80%;
            max-height: 100%;
            width: auto;
            height: 100%;
            object-fit: contain;
            z-index: 1;
        }
    </style>
</head>
<body>
    <div id="logo">
        <img src="logo.png" alt="Logo">
    </div>
    
    <div id="title">Multi-Task Detection</div>
    
    <div id="image-container">
        <div id="visualization">
            <img id="yolop-image" src="data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==" alt="YOLOP Detection">
        </div>
    </div>

    <script>
        const dataUrl = 'http://localhost:${PORT}/data';
        let updateInterval;
        
        function updateYOLOPImage(yolopData) {
            if (yolopData) {
                document.getElementById('yolop-image').src = 'data:image/jpeg;base64,' + yolopData;
            }
        }
        
        function fetchData() {
            fetch(dataUrl)
                .then(response => response.json())
                .then(data => {
                    if (data.yolop_result) {
                        updateYOLOPImage(data.yolop_result);
                    }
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
    with open("yolop_visualization.html", "w") as f:
        f.write(html_content)
    
    print(f"Created visualization HTML file: {os.path.abspath('yolop_visualization.html')}")

def main():
    # Initialize ROS node
    rospy.init_node('yolop_visualization_node', anonymous=True)
    
    # Subscribe to the YOLOP result topic
    rospy.Subscriber('/yolop/result', Image, yolop_callback)
    rospy.loginfo("Subscribed to /yolop/result")
    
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
    webbrowser.open(f"http://localhost:{port}/yolop_visualization.html")
    
    # Start server in a separate thread
    server_thread = threading.Thread(target=httpd.serve_forever)
    server_thread.daemon = True
    server_thread.start()
    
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