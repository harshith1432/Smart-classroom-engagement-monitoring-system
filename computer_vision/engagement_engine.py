"""
Main Engagement Engine - Integrates all CV modules
Processes video feed and calculates engagement metrics
"""

import cv2
import numpy as np
from typing import List, Dict, Optional
import time
from datetime import datetime
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from computer_vision.face_detector import FaceDetector
from computer_vision.simple_detector import SimpleEyeHeadDetector
from backend.config import *


class StudentTracker:
    """Tracks individual student's engagement metrics"""
    
    def __init__(self, student_id: int, name: str):
        self.student_id = student_id
        self.name = name
        self.present = False
        self.last_seen_time = None
        self.first_seen_time = None
        
        # Engagement metrics
        self.active_time = 0  # seconds
        self.sleep_events = 0
        self.distraction_count = 0
        self.current_attention_status = "unknown"
        
        # Tracking state
        self.eyes_closed_duration = 0.0
        self.looking_away_duration = 0.0
        self.is_drowsy = False
        self.is_distracted = False
    
    def update_presence(self, is_present: bool):
        """Update presence status"""
        current_time = time.time()
        
        if is_present:
            if not self.present:
                # Just arrived
                self.first_seen_time = current_time
            self.present = True
            self.last_seen_time = current_time
        else:
            # Check if been absent for too long
            if self.present and self.last_seen_time:
                absence_duration = current_time - self.last_seen_time
                if absence_duration > ABSENCE_TIME_THRESH:
                    self.present = False
    
    def calculate_engagement_score(self, total_session_time: float) -> float:
        """
        Calculate engagement percentage
        
        Formula: engagement = active_time / total_time * 100
        
        Args:
            total_session_time: Total class duration in seconds
        
        Returns:
            Engagement score (0-100%)
        """
        if total_session_time <= 0:
            return 0.0
        
        engagement = (self.active_time / total_session_time) * 100
        return min(100.0, max(0.0, engagement))  # Clamp to 0-100
    
    def to_dict(self, total_session_time: float = 0) -> Dict:
        """Convert to dictionary for API/database"""
        return {
            'student_id': self.student_id,
            'name': self.name,
            'present': self.present,
            'active_time': int(self.active_time),
            'engagement_score': self.calculate_engagement_score(total_session_time),
            'sleep_events': self.sleep_events,
            'distraction_count': self.distraction_count,
            'attention_status': self.current_attention_status,
            'is_drowsy': self.is_drowsy,
            'is_distracted': self.is_distracted
        }


class EngagementEngine:
    """
    Main engine that processes video and tracks engagement for all students
    """
    
    def __init__(self, camera_index: int = CAMERA_INDEX):
        """
        Initialize engagement engine
        
        Args:
            camera_index: Camera device index (0 for default webcam)
        """
        print("🚀 Initializing Engagement Engine...")
        
        # Initialize CV modules
        self.face_detector = FaceDetector(detection_confidence=MIN_DETECTION_CONFIDENCE)
        self.attention_detector = SimpleEyeHeadDetector()  # Uses OpenCV instead of MediaPipe
        
        # Camera setup
        self.camera_index = camera_index
        self.cap = None
        self.frame_count = 0
        
        # Student tracking
        self.student_trackers: Dict[int, StudentTracker] = {}
        
        # Session timing
        self.session_start_time = None
        self.last_update_time = None
        
        print("✅ Engagement Engine initialized")
        
        # Camera setup
        self.camera_index = camera_index
        self.cap = None
        self.frame_count = 0
        
        # Student tracking
        self.student_trackers: Dict[int, StudentTracker] = {}
        
        # Session timing
        self.session_start_time = None
        self.last_update_time = None
        
        print("✅ Engagement Engine initialized")
    
    def load_students(self, students: List[Dict]):
        """
        Load student data and face encodings
        
        Args:
            students: List of student dicts from database
        """
        # Load face encodings for recognition
        self.face_detector.load_student_encodings(students)
        
        # Create trackers for each student
        for student in students:
            tracker = StudentTracker(student['id'], student['name'])
            self.student_trackers[student['id']] = tracker
        
        print(f"✅ Loaded {len(students)} students")
    
    def start_camera(self) -> bool:
        """
        Start camera capture
        
        Returns:
            True if camera started successfully
        """
        self.cap = cv2.VideoCapture(self.camera_index)
        
        if not self.cap.isOpened():
            print(f"❌ Failed to open camera {self.camera_index}")
            return False
        
        # Set camera properties
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
        self.cap.set(cv2.CAP_PROP_FPS, FPS)
        
        print(f"✅ Camera started: {FRAME_WIDTH}x{FRAME_HEIGHT} @ {FPS}fps")
        return True
    
    def start_session(self):
        """Start a new tracking session"""
        self.session_start_time = time.time()
        self.last_update_time = self.session_start_time
        
        # Reset all student trackers
        for tracker in self.student_trackers.values():
            tracker.present = False
            tracker.active_time = 0
            tracker.sleep_events = 0
            tracker.distraction_count = 0
        
        print("✅ Session started")
    
    def process_frame(self, frame: np.ndarray) -> Dict:
        """
        Process a single frame and update engagement metrics
        
        Args:
            frame: BGR image from camera
        
        Returns:
            Dictionary with frame processing results
        """
        self.frame_count += 1
        current_time = time.time()
        
        # Skip frames for performance (process every FRAME_SKIP frames)
        if self.frame_count % FRAME_SKIP != 0:
            return {'skipped': True}
        
        # Calculate time delta for active time tracking
        time_delta = 0
        if self.last_update_time:
            time_delta = current_time - self.last_update_time
        self.last_update_time = current_time
        
        # Step 1: Detect faces
        face_locations = self.face_detector.detect_faces(frame)
        
        # Step 2: Recognize students
        recognized_faces = self.face_detector.recognize_faces(frame, face_locations)
        
        # Track which students were seen this frame
        seen_student_ids = set()
        
        # Step 3: Process each recognized face
        for face in recognized_faces:
            student_id = face['student_id']
            
            if student_id is None or student_id not in self.student_trackers:
                continue
            
            tracker = self.student_trackers[student_id]
            tracker.update_presence(True)
            seen_student_ids.add(student_id)
            
            # Step 4 & 5: Analyze attention using simple detector
            attention_result = self.attention_detector.detect_attention(frame, face_id=student_id)
            
            # Update tracker metrics
            tracker.eyes_closed_duration = attention_result.get('eyes_closed_duration', 0)
            tracker.looking_away_duration = attention_result.get('looking_away_duration', 0)
            tracker.is_drowsy = attention_result.get('is_drowsy', False)
            tracker.sleep_events = attention_result.get('sleep_events', 0)
            tracker.distraction_count = attention_result.get('distraction_count', 0)
            
            # Determine attention status priority: drowsy > looking_away > attentive
            if attention_result.get('is_drowsy', False):
                tracker.current_attention_status = "sleepy"
                tracker.is_distracted = False
            elif attention_result.get('looking_away', False):
                tracker.current_attention_status = "looking_away"
                tracker.is_distracted = True
            elif attention_result.get('is_attentive', True):
                tracker.current_attention_status = "attentive"
                tracker.is_distracted = False
            else:
                tracker.current_attention_status = "unknown"
                tracker.is_distracted = False
            
            # Increment active time if attentive
            if tracker.current_attention_status == "attentive":
                tracker.active_time += time_delta
        
        # Update presence for students not seen in this frame
        for student_id, tracker in self.student_trackers.items():
            if student_id not in seen_student_ids:
                tracker.update_presence(False)
        
        # Add attention status to recognized faces for visualization
        for face in recognized_faces:
            student_id = face['student_id']
            if student_id and student_id in self.student_trackers:
                tracker = self.student_trackers[student_id]
                face['status'] = tracker.current_attention_status
            else:
                face['status'] = 'unknown'
        
        # Draw visualizations on frame
        annotated_frame = self.face_detector.draw_faces(frame, recognized_faces)
        
        return {
            'skipped': False,
            'frame': annotated_frame,
            'faces_detected': len(face_locations),
            'students_recognized': len(seen_student_ids),
            'timestamp': current_time
        }
    
    def get_session_stats(self) -> Dict:
        """
        Get current session statistics
        
        Returns:
            Dictionary with aggregated stats for dashboard
        """
        if not self.session_start_time:
            return {}
        
        total_session_time = time.time() - self.session_start_time
        
        present_students = [t for t in self.student_trackers.values() if t.present]
        attentive_students = [t for t in present_students if t.current_attention_status == "attentive"]
        distracted_students = [t for t in present_students if t.is_distracted]
        sleepy_students = [t for t in present_students if t.is_drowsy]
        
        # Calculate average engagement
        if len(present_students) > 0:
            avg_engagement = sum(t.calculate_engagement_score(total_session_time) 
                                for t in present_students) / len(present_students)
        else:
            avg_engagement = 0.0
        
        return {
            'session_duration': int(total_session_time),
            'total_students': len(self.student_trackers),
            'present_students': len(present_students),
            'attentive_count': len(attentive_students),
            'distracted_count': len(distracted_students),
            'sleepy_count': len(sleepy_students),
            'avg_engagement': round(avg_engagement, 2),
            'students': [t.to_dict(total_session_time) for t in self.student_trackers.values()]
        }
    
    def stop_camera(self):
        """Stop camera capture"""
        if self.cap:
            self.cap.release()
            print("✅ Camera stopped")
    
    def cleanup(self):
        """Clean up all resources"""
        self.stop_camera()
        self.face_detector.cleanup()
        cv2.destroyAllWindows()
        print("✅ Engagement Engine cleaned up")


# Test the engagement engine
if __name__ == "__main__":
    print("🧪 Testing Engagement Engine...")
    print("📹 Press 'q' to quit, 's' to show stats")
    
    # Create test students (without face encodings for demo)
    test_students = [
        {'id': 1, 'name': 'Student 1', 'face_encoding': None},
        {'id': 2, 'name': 'Student 2', 'face_encoding': None},
    ]
    
    # Initialize engine
    engine = EngagementEngine()
    engine.load_students(test_students)
    
    if not engine.start_camera():
        print("❌ Camera test failed")
        sys.exit(1)
    
    engine.start_session()
    
    try:
        while True:
            ret, frame = engine.cap.read()
            if not ret:
                print("❌ Failed to read frame")
                break
            
            # Process frame
            result = engine.process_frame(frame)
            
            if not result.get('skipped', False):
                # Display frame
                cv2.imshow('Engagement Engine Test', result['frame'])
            
            # Handle keyboard input
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('s'):
                stats = engine.get_session_stats()
                print("\n" + "="*50)
                print(f"Session Duration: {stats['session_duration']}s")
                print(f"Present: {stats['present_students']}/{stats['total_students']}")
                print(f"Average Engagement: {stats['avg_engagement']:.2f}%")
                print(f"Attentive: {stats['attentive_count']}, Distracted: {stats['distracted_count']}, Sleepy: {stats['sleepy_count']}")
                print("="*50 + "\n")
    
    finally:
        engine.cleanup()
        print("✅ Test completed")
