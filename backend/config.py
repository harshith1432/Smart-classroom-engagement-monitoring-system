"""
Configuration settings for Smart Classroom Engagement Monitoring System
"""

import os

# Base directory
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Database configuration (PostgreSQL)
DATABASE_URL = "postgresql://neondb_owner:npg_7TMkzOeW9KCv@ep-fancy-snow-a1ahi8in-pooler.ap-southeast-1.aws.neon.tech/neondb?sslmode=require"

# Computer Vision Thresholds
# Eye Aspect Ratio threshold for drowsiness detection
EYE_AR_THRESH = 0.25

# Time thresholds (in seconds)
DROWSY_TIME_THRESH = 1.0  # Eyes closed for 1.0 seconds = drowsy (INCREASED SENSITIVITY)
DISTRACTION_TIME_THRESH = 1.0  # Looking away for 2 seconds = distracted (INCREASED SENSITIVITY)
ABSENCE_TIME_THRESH = 240.0  # Face not detected for 4 minutes = left class

# Head pose thresholds (in degrees)
# Student is "attentive" when head angles are within these ranges
HEAD_POSE_YAW_RANGE = (-30, 30)  # Left-right head turn
HEAD_POSE_PITCH_RANGE = (-20, 20)  # Up-down head tilt

# Camera settings
CAMERA_INDEX = 0  # Default webcam, change if using external camera
FRAME_WIDTH = 1280
FRAME_HEIGHT = 720
FPS = 30

# MediaPipe Face Detection settings
MIN_DETECTION_CONFIDENCE = 0.5
MIN_TRACKING_CONFIDENCE = 0.5

# Face Recognition settings
FACE_ENCODING_MODEL = "large"  # Options: 'large' (more accurate) or 'small' (faster)
FACE_RECOGNITION_TOLERANCE = 0.6  # Lower = more strict matching

# Data directories
MODELS_DIR = os.path.join(BASE_DIR, 'models')
FACE_ENCODINGS_DIR = os.path.join(MODELS_DIR, 'face_encodings')

# Flask settings
FLASK_HOST = '0.0.0.0'
FLASK_PORT = 5000
FLASK_DEBUG = True

# Dashboard update interval (milliseconds)
DASHBOARD_UPDATE_INTERVAL = 1000  # Update every 5 seconds

# Session settings
MAX_SESSION_DURATION = 7200  # Maximum class duration: 2 hours (in seconds)

# Privacy settings
DATA_RETENTION_DAYS = 30  # Keep attendance data for 30 days
ANONYMIZE_REPORTS = False  # Set to True to remove names from exported reports

# Performance settings
# Lower FRAME_SKIP = smoother but more CPU intensive
FRAME_SKIP = 1  # Process every frame for smooth, responsive detection
TARGET_FPS = 15  # Target streaming FPS (balance between smoothness and performance)
MAX_STUDENTS_PER_FRAME = 50  # Maximum number of faces to track simultaneously

# Create necessary directories
os.makedirs(os.path.join(BASE_DIR, 'database'), exist_ok=True)
os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(FACE_ENCODINGS_DIR, exist_ok=True)
