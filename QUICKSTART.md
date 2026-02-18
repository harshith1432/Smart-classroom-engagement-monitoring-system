# 🚀 Quick Start Guide

## Prerequisites
- Python 3.8+
- Webcam
- Good lighting

## Installation (5 minutes)

### 1. Install Dependencies
```bash
cd "d:\projects softwares\Smart Classroom Engagement Monitoring System"
pip install -r requirements.txt
```

> **Note**: If `dlib` installation fails on Windows, try:
> ```bash
> pip install https://github.com/jloh02/dlib/releases/download/v19.22/dlib-19.22.99-cp38-cp38-win_amd64.whl
> ```

### 2. Initialize Database
```bash
python backend/database.py
```
Expected output: `✅ PostgreSQL database initialized successfully`

### 3. Register Students
```bash
python utils/register_students.py
```
Choose option 1 (webcam) and follow prompts.

## Running the System (30 seconds)

### Start Server
```bash
python backend/app.py
```

### Open Dashboard
Navigate to: http://localhost:5000

### Start Session
1. Enter class name: `CS-A`
2. Enter subject: `Machine Learning`
3. Click **▶️ Start Session**
4. ✅ Camera starts automatically
5. ✅ Dashboard updates every 5 seconds

## What You'll See

### Statistics Cards
- 👥 Students Present
- ✅ Attentive Count
- 👀 Distracted Count
- 😴 Sleepy Count
- 📊 Average Engagement %

### Student Table
- Name & Status (Present/Absent)
- Attention Status (color-coded)
- Active Time
- Engagement Bar
- Sleep Events & Distractions

### Live Chart
Real-time engagement trend over session

## Testing Without Students

The system works even without registered students! It will:
- Detect faces in camera
- Show as "Unknown" in table
- Track engagement metrics
- Update dashboard in real-time

## Common Commands

```bash
# Test database
python backend/database.py

# Register students
python utils/register_students.py

# Start server
python backend/app.py

# Test individual modules
python computer_vision/face_detector.py
python computer_vision/eye_tracker.py
python computer_vision/head_pose.py
```

## Default Settings

| Setting | Value | Description |
|---------|-------|-------------|
| EAR Threshold | 0.25 | Eye closure detection |
| Drowsy Time | 2 sec | Time before "sleepy" |
| Distraction Time | 5 sec | Time before "distracted" |
| Camera FPS | 30 | Frames per second |
| Dashboard Update | 5 sec | Refresh interval |
| Database Update | 10 sec | Auto-save interval |

## Keyboard Shortcuts (Testing modules)

When running test scripts:
- **SPACE**: Capture photo (registration)
- **Q**: Quit
- **R**: Reset tracking
- **S**: Show statistics

## Troubleshoot

### Camera Not Working
```python
# Edit backend/config.py
CAMERA_INDEX = 1  # Try 0, 1, 2...
```

### Port Already in Use
```python
# Edit backend/config.py
FLASK_PORT = 5001  # Change port
```

### Slow Performance
```python
# Edit backend/config.py
FRAME_SKIP = 3  # Process fewer frames
FRAME_WIDTH = 640
FRAME_HEIGHT = 480
```

## Next Steps

1. ✅ Register your students
2. ✅ Run a test session
3. ✅ Check the reports (future feature)
4. ✅ Customize thresholds in `config.py`

## Support

- 📖 Full documentation: [README.md](file:///d:/projects%20softwares/Smart%20Classroom%20Engagement%20Monitoring%20System/README.md)
- 📊 Project walkthrough: See walkthrough artifact
- ⚙️ Configuration: `backend/config.py`

---

**Ready to monitor your classroom! 🎓**
