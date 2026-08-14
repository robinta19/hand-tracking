"""
Flask Web Application for Hand Tracking Portal Lens
Hosts the real-time MJPEG video stream, REST APIs, and futuristic Cyberpunk Web UI.
"""

import cv2
import threading
import time
import os
import io
import json
from flask import Flask, render_template, Response, jsonify, request, send_file
from portal_engine import PortalEngine

app = Flask(__name__)
engine = PortalEngine()

# Camera Capture Thread & Global state
camera_lock = threading.Lock()
current_camera_index = 0
cap = None
is_running = True
last_frame_bytes = None
last_processed_frame = None


def open_camera(index=0):
    global cap
    if cap is not None:
        try:
            cap.release()
        except Exception:
            pass
    
    # Try DirectShow first on Windows for fast startup
    try:
        new_cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
        if not new_cap.isOpened():
            new_cap = cv2.VideoCapture(index)
    except Exception:
        new_cap = cv2.VideoCapture(index)

    if new_cap.isOpened():
        new_cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        new_cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        new_cap.set(cv2.CAP_PROP_FPS, 30)
        new_cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        cap = new_cap
        print(f"[Camera] Opened webcam index {index} successfully.")
        return True
    else:
        print(f"[Camera] Warning: Could not open camera index {index}. Demo mode will be used.")
        cap = None
        return False


def camera_worker():
    """Background worker thread that captures frames and processes them with PortalEngine."""
    global cap, last_frame_bytes, last_processed_frame, is_running
    
    open_camera(current_camera_index)

    while is_running:
        raw_frame = None
        
        with camera_lock:
            if cap is not None and cap.isOpened():
                ret, frame = cap.read()
                if ret and frame is not None:
                    raw_frame = frame
                else:
                    # Camera read error, try reconnect after a delay
                    time.sleep(0.05)

        if raw_frame is not None:
            processed = engine.process_frame(raw_frame)
        else:
            # Fallback to procedural animated demo stream
            processed = engine.generate_demo_frame()
            time.sleep(0.03)

        last_processed_frame = processed

        # Encode to JPEG for MJPEG stream
        ret, jpeg = cv2.imencode('.jpg', processed, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
        if ret:
            last_frame_bytes = jpeg.tobytes()


# Start background capture thread
capture_thread = threading.Thread(target=camera_worker, daemon=True)
capture_thread.start()


@app.route('/')
def index():
    """Main Web App UI."""
    return render_template('index.html')


@app.route('/video_feed')
def video_feed():
    """MJPEG Streaming route for the video canvas."""
    def generate():
        while is_running:
            if last_frame_bytes is not None:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + last_frame_bytes + b'\r\n')
            time.sleep(0.02)

    return Response(generate(), mimetype='multipart/x-mixed-replace; boundary=frame')


@app.route('/api/state', methods=['GET'])
def get_state():
    """Returns real-time tracking stats, detected gestures, and audio events."""
    return jsonify(engine.current_state)


@app.route('/api/config', methods=['POST'])
def update_config():
    """Updates portal shader settings, glow color, mirror mode, etc."""
    global current_camera_index
    data = request.get_json() or {}

    if 'filter' in data:
        engine.set_filter(data['filter'])
    if 'glowColor' in data:
        engine.set_glow_color(data['glowColor'])
    if 'glowThickness' in data:
        engine.glow_thickness = max(1, min(12, int(data['glowThickness'])))
    if 'mirror' in data:
        engine.mirror_mode = bool(data['mirror'])
    if 'showHud' in data:
        engine.show_hud = bool(data['showHud'])
    if 'showLandmarks' in data:
        engine.show_landmarks = bool(data['showLandmarks'])
    if 'cameraIndex' in data and int(data['cameraIndex']) != current_camera_index:
        current_camera_index = int(data['cameraIndex'])
        with camera_lock:
            open_camera(current_camera_index)

    return jsonify({"status": "ok", "state": engine.current_state})


@app.route('/api/snapshot', methods=['GET'])
def get_snapshot():
    """Downloads current processed frame as full-res JPEG file."""
    if last_processed_frame is not None:
        ret, jpeg = cv2.imencode('.jpg', last_processed_frame, [int(cv2.IMWRITE_JPEG_QUALITY), 95])
        if ret:
            return send_file(
                io.BytesIO(jpeg.tobytes()),
                mimetype='image/jpeg',
                as_attachment=True,
                download_name=f'portal_lens_{int(time.time())}.jpg'
            )
    return jsonify({"error": "No frame available"}), 404


@app.route('/api/cameras', methods=['GET'])
def list_cameras():
    """Lists available camera ports."""
    available = []
    # Quick probe ports 0, 1, 2
    for i in range(3):
        temp_cap = cv2.VideoCapture(i)
        if temp_cap.isOpened():
            available.append({"id": i, "name": f"Camera {i}"})
            temp_cap.release()
    if not available:
        available.append({"id": 0, "name": "Default / Virtual Camera (Demo Mode)"})
    return jsonify({"cameras": available, "active": current_camera_index})


if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    print(f"[*] Hand Tracking Portal Lens running at: http://127.0.0.1:{port}")
    app.run(host='0.0.0.0', port=port, debug=False, threaded=True)
