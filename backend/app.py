"""
Flask Backend API for Smart Classroom Engagement Monitoring System
Provides REST endpoints for student management, attendance, and dashboard
"""

from flask import Flask, request, jsonify, render_template, send_from_directory, Response
from flask_cors import CORS
from datetime import datetime, date, timedelta
import sys
import os
import cv2  # For video streaming
import threading
import time

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import Database, StudentModel, SessionModel, AttendanceModel
from backend.config import *
from computer_vision.engagement_engine import EngagementEngine
from computer_vision.face_detector import FaceDetector
import asyncio
from backend.webrtc_stream import create_peer_connection, cleanup_connections

# Initialize Flask app
app = Flask(__name__, 
            template_folder='../frontend',
            static_folder='../static')
CORS(app)  # Enable cross-origin requests

# Initialize database
db = Database()
student_model = StudentModel(db)
session_model = SessionModel(db)
attendance_model = AttendanceModel(db)

# Initialize engagement engine (will be started when session begins)
engine = None
engine_thread = None
engine_running = False

print("✅ Flask app initialized")


# ========================
# STUDENT MANAGEMENT APIs
# ========================

@app.route('/api/students/register', methods=['POST'])
def register_student():
    """
    Register a new student
    
    Body: {
        "name": "John Doe",
        "roll_number": "CS101",
        "class": "Computer Science - A",
        "photo": "base64_encoded_image" (optional)
    }
    """
    try:
        import base64
        import io
        from PIL import Image
        import numpy as np
        import face_recognition
        
        data = request.get_json()
        name = data.get('name')
        roll_number = data.get('roll_number')
        class_name = data.get('class')
        photo_base64 = data.get('photo')  # Base64 encoded image
        
        if not all([name, roll_number, class_name]):
            return jsonify({'error': 'Missing required fields'}), 400
        
        # Generate face encoding if photo provided
        face_encoding = None
        if photo_base64:
            try:
                # Remove data URL prefix if present
                if ',' in photo_base64:
                    photo_base64 = photo_base64.split(',')[1]
                
                # Decode base64 to image
                image_data = base64.b64decode(photo_base64)
                image = Image.open(io.BytesIO(image_data))
                
                # Convert to RGB numpy array
                image_np = np.array(image.convert('RGB'))
                
                # Generate face encoding
                encodings = face_recognition.face_encodings(image_np)
                
                if len(encodings) == 0:
                    return jsonify({'error': 'No face detected in the photo. Please ensure face is clearly visible.'}), 400
                elif len(encodings) > 1:
                    return jsonify({'error': 'Multiple faces detected. Please ensure only one face is in the photo.'}), 400
                
                face_encoding = encodings[0]
                print(f"✅ Face encoding generated for {name}")
                
            except Exception as e:
                print(f"❌ Error processing photo: {e}")
                return jsonify({'error': f'Failed to process photo: {str(e)}'}), 400
        
        # Register student
        student_id = student_model.register_student(name, roll_number, class_name, face_encoding)
        
        if student_id == -1:
            return jsonify({'error': 'Student with this roll number already exists'}), 409
        
        return jsonify({
            'success': True,
            'student_id': student_id,
            'message': f'Student {name} registered successfully',
            'has_face': face_encoding is not None
        }), 201
    
    except Exception as e:
        print(f"❌ Registration error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/students', methods=['GET'])
def get_students():
    """Get all students"""
    try:
        class_filter = request.args.get('class')
        students = student_model.get_all_students(class_filter)
        
        # Remove face encodings from response (too large)
        for student in students:
            if 'face_encoding' in student:
                del student['face_encoding']
        
        return jsonify(students), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/students/<int:student_id>', methods=['GET'])
def get_student(student_id):
    """Get student by ID"""
    try:
        student = student_model.get_student(student_id)
        
        if not student:
            return jsonify({'error': 'Student not found'}), 404
        
        # Remove face encoding
        if 'face_encoding' in student:
            del student['face_encoding']
        
        return jsonify(student), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/students/<int:student_id>/report', methods=['GET'])
def get_student_report(student_id):
    """Get engagement report for a student"""
    try:
        student = student_model.get_student(student_id)
        if not student:
            return jsonify({'error': 'Student not found'}), 404
        
        # Get attendance history
        history = attendance_model.get_student_history(student_id, limit=10)
        
        # Calculate summary statistics
        if len(history) > 0:
            avg_engagement = sum(h['engagement_score'] or 0 for h in history) / len(history)
            total_sleep_events = sum(h['sleep_events'] or 0 for h in history)
            total_distractions = sum(h['distraction_count'] or 0 for h in history)
            attendance_rate = (sum(1 for h in history if h['present']) / len(history)) * 100
        else:
            avg_engagement = 0
            total_sleep_events = 0
            total_distractions = 0
            attendance_rate = 0
        
        return jsonify({
            'student': student,
            'summary': {
                'avg_engagement': round(avg_engagement, 2),
                'total_sleep_events': total_sleep_events,
                'total_distractions': total_distractions,
                'attendance_rate': round(attendance_rate, 2),
                'classes_attended': len([h for h in history if h['present']])
            },
            'history': history
        }), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ========================
# SESSION MANAGEMENT APIs
# ========================

@app.route('/api/sessions/start', methods=['POST'])
def start_session():
    """
    Start a new class session
    
    Body: {
        "class_name": "CS-A",
        "subject": "Data Structures"
    }
    """
    global engine, engine_thread, engine_running
    
    try:
        data = request.get_json()
        class_name = data.get('class_name')
        subject = data.get('subject')
        
        if not class_name:
            return jsonify({'error': 'class_name is required'}), 400
        
        # Start database session
        session_id = session_model.start_session(class_name, subject)
        
        # Initialize and start engagement engine
        engine = EngagementEngine()
        
        # Load students for this class
        students = student_model.get_all_students(class_filter=class_name)
        engine.load_students(students)
        
        # Start camera
        if not engine.start_camera():
            return jsonify({'error': 'Failed to start camera'}), 500
        
        engine.start_session()
        
        # Start background processing thread
        engine_running = True
        engine_thread = threading.Thread(target=process_video_feed, daemon=True)
        engine_thread.start()
        
        return jsonify({
            'success': True,
            'session_id': session_id,
            'message': 'Session started successfully'
        }), 201
    
    except Exception as e:
        import traceback
        print(f"❌ ERROR starting session: {e}")
        print(f"❌ Stack trace:\n{traceback.format_exc()}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/sessions/<int:session_id>/end', methods=['POST'])
def end_session(session_id):
    """End an active session"""
    global engine, engine_running
    
    try:
        # Stop engine
        if engine:
            engine_running = False
            time.sleep(1)  # Give thread time to finish
            engine.cleanup()
            engine = None
        
        # Update database
        success = session_model.end_session(session_id)
        
        if not success:
            return jsonify({'error': 'Session not found or already ended'}), 404
        
        return jsonify({
            'success': True,
            'message': 'Session ended successfully'
        }), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/sessions/active', methods=['GET'])
def get_active_session():
    """Get currently active session"""
    try:
        session = session_model.get_active_session()
        
        if not session:
            return jsonify({'error': 'No active session'}), 404
        
        return jsonify(session), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ========================
# ATTENDANCE APIs
# ========================

@app.route('/api/attendance/mark', methods=['POST'])
def mark_attendance():
    """
    Mark student attendance
    
    Body: {
        "student_id": 1,
        "session_id": 1,
        "present": true
    }
    """
    try:
        data = request.get_json()
        student_id = data.get('student_id')
        session_id = data.get('session_id')
        present = data.get('present', True)
        
        if not all([student_id, session_id]):
            return jsonify({'error': 'Missing required fields'}), 400
        
        attendance_id = attendance_model.mark_attendance(student_id, session_id, present)
        
        return jsonify({
            'success': True,
            'attendance_id': attendance_id
        }), 201
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/attendance/update', methods=['PUT'])
def update_attendance():
    """
    Update engagement metrics
    
    Body: {
        "student_id": 1,
        "session_id": 1,
        "active_time": 1800,
        "engagement_score": 85.5,
        "sleep_events": 1,
        "distraction_count": 3
    }
    """
    try:
        data = request.get_json()
        
        success = attendance_model.update_engagement(
            student_id=data.get('student_id'),
            session_id=data.get('session_id'),
            active_time=data.get('active_time', 0),
            engagement_score=data.get('engagement_score', 0.0),
            sleep_events=data.get('sleep_events', 0),
            distraction_count=data.get('distraction_count', 0)
        )
        
        if not success:
            return jsonify({'error': 'Failed to update attendance'}), 500
        
        return jsonify({'success': True}), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/attendance/session/<int:session_id>', methods=['GET'])
def get_session_attendance(session_id):
    """Get all attendance for a session"""
    try:
        attendance = attendance_model.get_session_attendance(session_id)
        return jsonify(attendance), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ========================
# DASHBOARD APIs
# ========================

@app.route('/api/dashboard/live', methods=['GET'])
def get_live_dashboard():
    """Get real-time class statistics"""
    global engine
    
    try:
        if not engine:
            return jsonify({'error': 'No active session'}), 404
        
        stats = engine.get_session_stats()
        return jsonify(stats), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/dashboard/distracted', methods=['GET'])
def get_distracted_students():
    """Get currently distracted students"""
    global engine
    
    try:
        if not engine:
            return jsonify([]), 200
        
        stats = engine.get_session_stats()
        distracted = [s for s in stats['students'] if s['is_distracted']]
        
        return jsonify(distracted), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/dashboard/sleepy', methods=['GET'])
def get_sleepy_students():
    """Get currently sleepy students"""
    global engine
    
    try:
        if not engine:
            return jsonify([]), 200
        
        stats = engine.get_session_stats()
        sleepy = [s for s in stats['students'] if s['is_drowsy']]
        
        return jsonify(sleepy), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ========================
# REPORTS APIs
# ========================

@app.route('/api/reports/daily/<string:report_date>', methods=['GET'])
def get_daily_report(report_date):
    """
    Get daily engagement report
    
    Args:
        report_date: Date in YYYY-MM-DD format
    """
    try:
        # Parse date
        target_date = datetime.strptime(report_date, '%Y-%m-%d').date()
        
        # Get all sessions for this date
        # TODO: Add session query by date
        
        return jsonify({
            'date': report_date,
            'message': 'Daily reports coming soon'
        }), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ========================
# FRONTEND ROUTES
# ========================

@app.route('/')
def index():
    """Home page"""
    return render_template('dashboard.html')


@app.route('/reports')
def reports():
    """Reports page"""
    return render_template('reports.html')


# ========================
# BACKGROUND PROCESSING
# ========================

def process_video_feed():
    """Background thread for processing video and updating database"""
    global engine, engine_running, latest_annotated_frame
    
    print("🎥 Video processing thread started")
    
    session = session_model.get_active_session()
    if not session:
        print("❌ No active session found")
        return
    
    session_id = session['id']
    
    # Track which students have been marked present for THIS session
    # Once marked, we don't check attendance again until next session
    attendance_marked_students = set()
    
    try:
        while engine_running and engine:
            ret, frame = engine.cap.read()
            if not ret:
                print("⚠️ Failed to read frame")
                time.sleep(0.1)
                continue
            
            # Process frame with face detection and annotations
            result = engine.process_frame(frame)
            
            # Update the globally cached annotated frame for smooth streaming
            if not result.get('skipped', False) and 'frame' in result:
                with frame_lock:
                    latest_annotated_frame = result['frame']
            
            # Update database periodically (every 10 seconds)
            if int(time.time()) % 10 == 0:
                stats = engine.get_session_stats()
                
                # Update session stats
                session_model.update_session_stats(
                    session_id,
                    stats['total_students'],
                    stats['present_students'],
                    stats['avg_engagement']
                )
                
                # Update attendance and engagement for each student
                for student_data in stats['students']:
                    if student_data['present']:
                        student_id = student_data['student_id']
                        
                        # ONLY mark attendance ONCE when student is first detected
                        if student_id not in attendance_marked_students:
                            attendance_model.mark_attendance(
                                student_id,
                                session_id,
                                True
                            )
                            attendance_marked_students.add(student_id)
                            print(f"✅ Attendance marked for student {student_id}")
                        
                        # Always update engagement metrics (sleep, distraction, etc.)
                        attendance_model.update_engagement(
                            student_id,
                            session_id,
                            student_data['active_time'],
                            student_data['engagement_score'],
                            student_data['sleep_events'],
                            student_data['distraction_count']
                        )
                
                time.sleep(1)  # Avoid updating multiple times in same second
    
    except Exception as e:
        print(f"❌ Video processing error: {e}")
    
    finally:
        print("🛑 Video processing thread stopped")


# Global variable to store the latest annotated frame
latest_annotated_frame = None
frame_lock = threading.Lock()

def generate_frames():
    """Optimized generator for SMOOTH 30 FPS video streaming"""
    global engine, latest_annotated_frame
    
    print(f"🎥 generate_frames called! engine={engine is not None}, engine_running={engine_running}")
    
    frame_count = 0
    while engine and engine_running:
        if engine.cap is None or not engine.cap.isOpened():
            print(f"⚠️  Camera not opened, waiting...")
            time.sleep(0.1)
            continue
        
        # Read frame directly from camera (no processing delay)
        ret, frame = engine.cap.read()
        if not ret:
            print(f"⚠️  Failed to read frame from camera")
            time.sleep(0.1)
            continue
        
        # Use the latest processed frame with annotations if available
        # This allows smooth 30 FPS streaming while processing happens separately
        with frame_lock:
            if latest_annotated_frame is not None:
                display_frame = latest_annotated_frame.copy()
            else:
                display_frame = frame
        
        # Encode frame as JPEG with quality optimized for speed
        ret, buffer = cv2.imencode('.jpg', display_frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        if not ret:
            continue
        
        frame_bytes = buffer.tobytes()
        frame_count += 1
        
        if frame_count % 90 == 0:  # Log every 3 seconds at 30 FPS
            print(f"📹 Streamed {frame_count} frames ({frame_count//3}s of smooth video)")
        
        # Yield frame in multipart format
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
        
        # 30 FPS for smooth video!
        time.sleep(0.033)


@app.route('/api/video_feed')
def video_feed():
    """Video streaming route - serves live camera feed as MJPEG"""
    print(f"📹 /api/video_feed requested! engine={engine is not None}, engine_running={engine_running}")
    
    if not engine or not engine_running:
        print(f"❌ No active session - returning 404")
        return jsonify({'error': 'No active session'}), 404
    
    print(f"✅ Starting video stream...")
    return Response(generate_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')


# ========================
# RUN SERVER
# ========================

@app.route('/api/webrtc/offer', methods=['POST'])
def webrtc_offer():
    """WebRTC signaling - handle offer from client and return answer"""
    print(f"🔗 WebRTC offer received!")
    
    if not engine or not engine_running:
        print(f"❌ No active session for WebRTC")
        return jsonify({'error': 'No active session'}), 404
    
    try:
        data = request.get_json()
        offer_sdp = data.get('sdp')
        
        if not offer_sdp:
            return jsonify({'error': 'Missing SDP offer'}), 400
        
        # Create peer connection in async context
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        answer = loop.run_until_complete(create_peer_connection(engine, offer_sdp))
        
        print(f"✅ WebRTC answer created!")
        return jsonify(answer), 200
        
    except Exception as e:
        print(f"❌ WebRTC offer error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    print("    GET    /api/dashboard/live")
    print("    GET    /api/dashboard/distracted")
    print("    GET    /api/dashboard/sleepy")
    print("\n  Frontend:")
    print("    GET    /")
    print("    GET    /reports")
    print("\n" + "="*60 + "\n")
    
    app.run(host=FLASK_HOST, port=FLASK_PORT, debug=FLASK_DEBUG, threaded=True)
