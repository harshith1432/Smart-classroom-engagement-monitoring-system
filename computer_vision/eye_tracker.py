"""
Eye Tracking Module for Drowsiness Detection
Uses Eye Aspect Ratio (EAR) to detect when students are sleepy
"""

import cv2
import numpy as np
import mediapipe as mp
from scipy.spatial import distance
from typing import Tuple, Optional
import time


class EyeTracker:
    """
    Detects drowsiness by monitoring eye aspect ratio (EAR)
    """
    
    # MediaPipe Face Mesh eye landmark indices
    LEFT_EYE_INDICES = [33, 160, 158, 133, 153, 144]
    RIGHT_EYE_INDICES = [362, 385, 387, 263, 373, 380]
    
    def __init__(self, ear_threshold: float = 0.25, drowsy_time_threshold: float = 2.0):
        """
        Initialize eye tracker
        
        Args:
            ear_threshold: Eye Aspect Ratio below this = eyes closed
            drowsy_time_threshold: Seconds eyes must be closed to trigger drowsy alert
        """
        self.ear_threshold = ear_threshold
        self.drowsy_time_threshold = drowsy_time_threshold
        
        # Initialize MediaPipe Face Mesh
        import mediapipe.solutions as mp_solutions
        
        self.face_mesh = mp_solutions.face_mesh.FaceMesh(
            max_num_faces=10,  # Support multiple students
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        
        # Track eye closure state per face
        self.eyes_closed_start_times = {}  # face_id: start_time
        self.sleep_event_counts = {}  # face_id: count
        
        print("✅ Eye Tracker initialized")
    
    def calculate_ear(self, eye_landmarks: np.ndarray) -> float:
        """
        Calculate Eye Aspect Ratio (EAR)
        
        Formula: EAR = (||p2-p6|| + ||p3-p5||) / (2 * ||p1-p4||)
        
        Args:
            eye_landmarks: Array of 6 (x,y) coordinates for eye landmarks
        
        Returns:
            EAR value (typically 0.2-0.3 when eyes open, <0.2 when closed)
        """
        # Vertical distances
        A = distance.euclidean(eye_landmarks[1], eye_landmarks[5])
        B = distance.euclidean(eye_landmarks[2], eye_landmarks[4])
        
        # Horizontal distance
        C = distance.euclidean(eye_landmarks[0], eye_landmarks[3])
        
        # EAR calculation
        ear = (A + B) / (2.0 * C)
        return ear
    
    def get_eye_landmarks(self, face_landmarks, 
                         image_width: int, 
                         image_height: int,
                         eye_indices: list) -> np.ndarray:
        """
        Extract eye landmark coordinates
        
        Args:
            face_landmarks: MediaPipe face landmarks
            image_width: Frame width
            image_height: Frame height
            eye_indices: List of landmark indices for the eye
        
        Returns:
            Array of (x, y) coordinates for eye landmarks
        """
        landmarks = []
        for idx in eye_indices:
            landmark = face_landmarks.landmark[idx]
            x = int(landmark.x * image_width)
            y = int(landmark.y * image_height)
            landmarks.append((x, y))
        
        return np.array(landmarks)
    
    def detect_drowsiness(self, frame: np.ndarray, face_id: int = 0) -> dict:
        """
        Detect if eyes are closed and check for drowsiness
        
        Args:
            frame: BGR image
            face_id: Unique identifier for this face (for multi-student tracking)
        
        Returns:
            {
                'eyes_detected': bool,
                'left_ear': float,
                'right_ear': float,
                'avg_ear': float,
                'eyes_closed': bool,
                'eyes_closed_duration': float,
                'is_drowsy': bool,
                'sleep_events': int
            }
        """
        # Convert to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.face_mesh.process(rgb_frame)
        
        result = {
            'eyes_detected': False,
            'left_ear': 0.0,
            'right_ear': 0.0,
            'avg_ear': 0.0,
            'eyes_closed': False,
            'eyes_closed_duration': 0.0,
            'is_drowsy': False,
            'sleep_events': self.sleep_event_counts.get(face_id, 0)
        }
        
        if not results.multi_face_landmarks:
            # No faces detected - reset tracking
            if face_id in self.eyes_closed_start_times:
                del self.eyes_closed_start_times[face_id]
            return result
        
        # Process first face (or specific face by index)
        # In real implementation, match face_id to specific face landmarks
        face_landmarks = results.multi_face_landmarks[0]
        
        h, w, _ = frame.shape
        
        # Get eye landmarks
        left_eye = self.get_eye_landmarks(face_landmarks, w, h, self.LEFT_EYE_INDICES)
        right_eye = self.get_eye_landmarks(face_landmarks, w, h, self.RIGHT_EYE_INDICES)
        
        # Calculate EAR for both eyes
        left_ear = self.calculate_ear(left_eye)
        right_ear = self.calculate_ear(right_eye)
        avg_ear = (left_ear + right_ear) / 2.0
        
        result['eyes_detected'] = True
        result['left_ear'] = left_ear
        result['right_ear'] = right_ear
        result['avg_ear'] = avg_ear
        
        # Check if eyes are closed
        if avg_ear < self.ear_threshold:
            result['eyes_closed'] = True
            
            # Track how long eyes have been closed
            if face_id not in self.eyes_closed_start_times:
                self.eyes_closed_start_times[face_id] = time.time()
            
            duration = time.time() - self.eyes_closed_start_times[face_id]
            result['eyes_closed_duration'] = duration
            
            # Check if duration exceeds drowsy threshold
            if duration >= self.drowsy_time_threshold:
                result['is_drowsy'] = True
                
                # Increment sleep event count (only once per continuous closure)
                if face_id not in self.sleep_event_counts:
                    self.sleep_event_counts[face_id] = 1
                    result['sleep_events'] = 1
        else:
            # Eyes are open - reset tracking
            if face_id in self.eyes_closed_start_times:
                # Eyes just opened after being closed
                duration = time.time() - self.eyes_closed_start_times[face_id]
                
                # If they were closed long enough, it counts as a sleep event
                if duration >= self.drowsy_time_threshold:
                    if face_id not in self.sleep_event_counts:
                        self.sleep_event_counts[face_id] = 0
                    self.sleep_event_counts[face_id] += 1
                
                del self.eyes_closed_start_times[face_id]
        
        return result
    
    def draw_eye_status(self, frame: np.ndarray, result: dict, 
                       position: Tuple[int, int] = (10, 30)) -> np.ndarray:
        """
        Draw eye status information on frame
        
        Args:
            frame: BGR image
            result: Result from detect_drowsiness()
            position: (x, y) position for text
        
        Returns:
            Annotated frame
        """
        annotated_frame = frame.copy()
        x, y = position
        
        if result['eyes_detected']:
            # Display EAR
            ear_text = f"EAR: {result['avg_ear']:.2f}"
            color = (0, 255, 0) if not result['eyes_closed'] else (0, 0, 255)
            cv2.putText(annotated_frame, ear_text, (x, y),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
            
            # Display status
            if result['is_drowsy']:
                status = f"DROWSY! ({result['eyes_closed_duration']:.1f}s)"
                cv2.putText(annotated_frame, status, (x, y + 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            elif result['eyes_closed']:
                status = f"Eyes Closed ({result['eyes_closed_duration']:.1f}s)"
                cv2.putText(annotated_frame, status, (x, y + 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 165, 255), 2)
            else:
                status = "Eyes Open"
                cv2.putText(annotated_frame, status, (x, y + 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # Display sleep events
            cv2.putText(annotated_frame, f"Sleep Events: {result['sleep_events']}", 
                       (x, y + 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        return annotated_frame
    
    def reset_tracking(self, face_id: int = None):
        """
        Reset tracking for specific face or all faces
        
        Args:
            face_id: Face ID to reset, or None to reset all
        """
        if face_id is None:
            self.eyes_closed_start_times.clear()
            self.sleep_event_counts.clear()
        else:
            if face_id in self.eyes_closed_start_times:
                del self.eyes_closed_start_times[face_id]
            if face_id in self.sleep_event_counts:
                del self.sleep_event_counts[face_id]
    
    def cleanup(self):
        """Release resources"""
        self.face_mesh.close()


# Test the eye tracker
if __name__ == "__main__":
    print("🧪 Testing Eye Tracker...")
    print("💡 Close your eyes for 2+ seconds to trigger drowsy alert")
    print("📹 Press 'q' to quit, 'r' to reset tracking")
    
    # Initialize tracker
    tracker = EyeTracker(ear_threshold=0.25, drowsy_time_threshold=2.0)
    
    # Test with webcam
    cap = cv2.VideoCapture(0)
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Detect drowsiness
        result = tracker.detect_drowsiness(frame, face_id=0)
        
        # Draw status
        frame = tracker.draw_eye_status(frame, result)
        
        # Display
        cv2.imshow('Eye Tracker Test', frame)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('r'):
            tracker.reset_tracking()
            print("🔄 Tracking reset")
    
    cap.release()
    cv2.destroyAllWindows()
    tracker.cleanup()
    print("✅ Test completed")
