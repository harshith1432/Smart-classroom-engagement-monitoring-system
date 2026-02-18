"""
SIMPLIFIED Eye and Head Detection using OpenCV
No MediaPipe dependency - using OpenCV's built-in face and eye detection
"""

import cv2
import numpy as np
from typing import Tuple, Dict
import time


class SimpleEyeHeadDetector:
    """
    Simplified attention detector using OpenCV Haar Cascades
    """
    
    def __init__(self):
        # Load OpenCV's pre-trained Haar Cascade classifiers
        try:
            self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
            self.eye_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_eye.xml')
            print("✅ OpenCV Face/Eye Detector initialized")
        except Exception as e:
            print(f"❌ Failed to load Haar Cascades: {e}")
            raise
        
        # Tracking state
        self.eyes_closed_start_times = {}
        self.looking_away_start_times = {}
        self.sleep_event_counts = {}
        self.distraction_counts = {}
        
        # Thresholds
        self.drowsy_threshold = 2.0  # seconds
        self.distraction_threshold = 5.0  # seconds
    
    def detect_attention(self, frame: np.ndarray, face_id: int = 0) -> Dict:
        """
        Detect if person is attentive, drowsy, or distracted
        
        Returns dict with:
            - face_detected: bool
            - eyes_detected: bool  
            - eyes_count: int
            - is_drowsy: bool
            - is_attentive: bool
            - looking_away: bool
            - sleep_events: int
            - distraction_count: int
        """
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        result = {
            'face_detected': False,
            'eyes_detected': False,
            'eyes_count': 0,
            'is_drowsy': False,
            'is_attentive': True,
            'looking_away': False,
            'sleep_events': self.sleep_event_counts.get(face_id, 0),
            'distraction_count': self.distraction_counts.get(face_id, 0),
            'eyes_closed_duration': 0.0,
            'looking_away_duration': 0.0
        }
        
        # Detect faces
        faces = self.face_cascade.detectMultiScale(gray, 1.3, 5)
        
        if len(faces) == 0:
            # No face detected - might be looking away
            result['looking_away'] = True
            
            if face_id not in self.looking_away_start_times:
                self.looking_away_start_times[face_id] = time.time()
            
            duration = time.time() - self.looking_away_start_times[face_id]
            result['looking_away_duration'] = duration
            
            if duration >= self.distraction_threshold:
                if face_id not in self.distraction_counts:
                   self.distraction_counts[face_id] = 0
                # Don't increment continuously
            
            # Reset eye closure tracking
            if face_id in self.eyes_closed_start_times:
                del self.eyes_closed_start_times[face_id]
                
            return result
        
        # Face detected
        result['face_detected'] = True
        result['is_attentive'] = True
        
        # Reset looking away tracking
        if face_id in self.looking_away_start_times:
            duration = time.time() - self.looking_away_start_times[face_id]
            if duration >= self.distraction_threshold:
                self.distraction_counts[face_id] = self.distraction_counts.get(face_id, 0) + 1
                result['distraction_count'] = self.distraction_counts[face_id]
            del self.looking_away_start_times[face_id]
        
        # Detect eyes in the face region
        (x, y, w, h) = faces[0]  # Use first face
        roi_gray = gray[y:y+h, x:x+w]
        # Reduced minNeighbors from 5 to 3 for MORE SENSITIVE eye detection
        eyes = self.eye_cascade.detectMultiScale(roi_gray, 1.1, 3)
        
        eyes_count = len(eyes)
        result['eyes_count'] = eyes_count
        
        if eyes_count >= 2:
            # Both eyes detected - person is awake and attentive
            result['eyes_detected'] = True
            result['is_attentive'] = True
            
            # Reset drowsy tracking
            if face_id in self.eyes_closed_start_times:
                duration = time.time() - self.eyes_closed_start_times[face_id]
                if duration >= self.drowsy_threshold:
                    self.sleep_event_counts[face_id] = self.sleep_event_counts.get(face_id, 0) + 1
                    result['sleep_events'] = self.sleep_event_counts[face_id]
                del self.eyes_closed_start_times[face_id]
        else:
            # Eyes not detected (likely closed)
            result['eyes_detected'] = False
            result['is_attentive'] = False
            
            if face_id not in self.eyes_closed_start_times:
                self.eyes_closed_start_times[face_id] = time.time()
            
            duration = time.time() - self.eyes_closed_start_times[face_id]
            result['eyes_closed_duration'] = duration
            
            if duration >= self.drowsy_threshold:
                result['is_drowsy'] = True
        
        return result
    
    def reset_tracking(self, face_id: int = None):
        """Reset tracking for a face or all faces"""
        if face_id is None:
            self.eyes_closed_start_times.clear()
            self.looking_away_start_times.clear()
            self.sleep_event_counts.clear()
            self.distraction_counts.clear()
        else:
            self.eyes_closed_start_times.pop(face_id, None)
            self.looking_away_start_times.pop(face_id, None)
            self.sleep_event_counts.pop(face_id, None)
            self.distraction_counts.pop(face_id, None)


if __name__ == "__main__":
    print("🧪 Testing Simple Eye/Head Detector...")
    detector = SimpleEyeHeadDetector()
    
    cap = cv2.VideoCapture(0)
    print("📹 Press 'q' to quit, 'r' to reset")
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        result = detector.detect_attention(frame)
        
        # Draw status
        if result['face_detected']:
            status_text = "ATTENTIVE" if result['is_attentive'] else "DROWSY" if result['is_drowsy'] else "EYES CLOSED"
            color = (0, 255, 0) if result['is_attentive'] else (0, 0, 255)
            cv2.putText(frame, status_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
            cv2.putText(frame, f"Eyes: {result['eyes_count']}", (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.putText(frame, f"Sleep Events: {result['sleep_events']}", (10, 110), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        else:
            cv2.putText(frame, "LOOKING AWAY", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 165, 255), 2)
            cv2.putText(frame, f"Distractions: {result['distraction_count']}", (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        cv2.imshow('Simple Detector Test',frame)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('r'):
            detector.reset_tracking()
            print("🔄 Reset")
    
    cap.release()
    cv2.destroyAllWindows()
    print("✅ Test complete")
