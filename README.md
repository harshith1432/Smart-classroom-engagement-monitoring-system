# 🎓 Smart Classroom Engagement Monitoring System

[![CI](https://github.com/harshith1432/Smart-classroom-engagement-monitoring-system/actions/workflows/ci.yml/badge.svg)](https://github.com/harshith1432/Smart-classroom-engagement-monitoring-system/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) ![Python](https://img.shields.io/badge/python-3.12-blue.svg)

An AI-powered system that uses computer vision to monitor student attention, detect drowsiness, track engagement, and provide real-time analytics to teachers.

![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
![Flask](https://img.shields.io/badge/flask-2.3-green.svg)
![OpenCV](https://img.shields.io/badge/opencv-4.8-red.svg)
![MediaPipe](https://img.shields.io/badge/mediapipe-0.10-orange.svg)

## ✨ Features

### 🎥 Computer Vision Capabilities
- **Face Detection & Recognition**: Identifies students using MediaPipe and face_recognition.
- **Drowsiness Detection**: Monitors eye aspect ratio (EAR) to detect when students are sleepy (High sensitivity).
- **Attention Tracking**: Uses head pose estimation to determine if students are looking at the board.
- **Real-time Monitoring**: Processes video feeds to track engagement status (Attentive,  Distracted, Sleepy) instantly.

### 📊 Real-Time Dashboard
- **Live Video Feed**: Low-latency MJPEG streaming (WebRTC ready) for real-time classroom view.
- **Live Statistics**: See present students, engagement levels, distractions, and sleepy students at a glance.
- **Student Table**: View detailed status for each student with color-coded indicators.
- **Engagement Chart**: Track class engagement over time with dynamic Chart.js visualizations.
- **Smart Alerts**: Get notified immediately when students are distracted or sleepy.

### 🗄️ Data Management & Architecture
- **PostgreSQL Database**: Cloud-based data storage (configured for Neon Tech).
- **Attendance Tracking**: Automatic attendance marking upon face detection.
- **Engagement Metrics**: Calculates active time and engagement percentage per student.
- **Privacy Focused**: Face encodings are encrypted; processing happens locally.

## 🛠️ Technology Stack

| Component | Technology |
|-----------|-----------|
| **Backend** | Flask (Python), Flask-CORS |
| **Database** | PostgreSQL (Neon Cloud) |
| **Computer Vision** | OpenCV, MediaPipe, face_recognition, numpy |
| **Frontend** | HTML5, CSS3, JavaScript (Vanilla) |
| **Visualization** | Chart.js |
| **Streaming** | MJPEG (default), WebRTC (aiortc supported) |

## � Installation & Setup

### Prerequisites
- Python 3.8 or higher
- Webcam or IP camera
- Internet connection (for database and dependencies)

### 1. Clone the Repository
```bash
git clone https://github.com/harshith1432/Smart-classroom-engagement-monitoring-system.git
cd Smart-classroom-engagement-monitoring-system
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```
*Note: Windows users may need to install Visual Studio Build Tools for `dlib`.*

### 3. Configuration
The system is pre-configured to use a Neon PostgreSQL database. To change this, edit `backend/config.py`:
```python
DATABASE_URL = "your_postgresql_connection_string"
```

### 4. Run the Application
**Windows:**
Simply double-click `start.bat` or run:
```cmd
start.bat
```

**Linux/Mac:**
```bash
python backend/app.py
```

## 📖 Usage Guide

1.  **Access the Dashboard**: Open your browser and navigate to `http://localhost:5000`.
2.  **Register Students**:
    *   Click "Add New Student".
    *   Enter details (Name, Roll No, Class).
    *   Capture a photo using the webcam or upload one.
3.  **Start a Class**:
    *   Enter Class Name and Subject.
    *   Click "▶️ Start Session".
    *   The camera feed will appear, and the system will start tracking.
4.  **Monitor**: Watch real-time stats, alerts, and the engagement graph.
5.  **End Session**: Click "⏹️ End Session" to save data and stop tracking.

## ⚙️ Customization (backend/config.py)
You can fine-tune detection sensitivity:
- `EYE_AR_THRESH`: Threshold for eye closure (default: 0.25).
- `DROWSY_TIME_THRESH`: Seconds of eye closure to trigger drowsiness alert (default: 1.0s).
- `DISTRACTION_TIME_THRESH`: Seconds of looking away to trigger distraction alert (default: 1.0s).

## 📄 License
MIT License - Free to use for educational purposes.

## 🙏 Acknowledgments
- **MediaPipe** for robust face detection.
- **face_recognition** for simple face identification.
- **Neon** for serverless PostgreSQL.
