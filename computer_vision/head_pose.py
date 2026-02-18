"""
Head Pose Estimation Module for Attention Detection
Determines if student is looking at board or distracted
"""

import cv2
import numpy as np
import mediapipe.solutions as mp_solutions
from typing import Tuple, Dict
import time


class HeadPoseEstimator:
    """
    Estimates head pose (yaw, pitch, roll) to determine attention direction
    """
    
    def __init__(self, 
                 yaw_range: Tuple[float, float] = (-30, 30),
                 pitch_range: Tuple[float, float] = (-20, 20),
                 distraction_time_threshold: float = 5.0):
        """
        Initialize head pose estimator
        
        Args:
            yaw_range: (min, max) degrees for "looking forward" yaw angle
            pitch_range: (min, max) degrees for "looking forward" pitch angle
            distraction_time_threshold: Seconds looking away to count as distraction
        """
        self.yaw_range = yaw_range
        self.pitch_range = pitch_range
        self.distraction_time_threshold = distraction_time_threshold
        
        # Initialize MediaPipe Face Mesh
        self.face_mesh = mp_solutions.face_mesh.FaceMesh(
            max_num_faces=10,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        
        # 3D model points for head pose estimation
        self.model_points = np.array([
            (0.0, 0.0, 0.0),             # Nose tip
            (0.0, -330.0, -65.0),        # Chin
            (-225.0, 170.0, -135.0),     # Left eye left corner
            (225.0, 170.0, -135.0),      # Right eye right corner
            (-150.0, -150.0, -125.0),    # Left mouth corner
            (150.0, -150.0, -125.0)      # Right mouth corner
        ], dtype=np.float64)
        
        # Track distraction state per face
        self.looking_away_start_times = {}  # face_id: start_time
        self.distraction_counts = {}  # face_id: count
        
        print("✅ Head Pose Estimator initialized")
    
    def get_head_pose(self, frame: np.ndarray, face_id: int = 0) -> Dict:
        """
        Estimate head pose angles
        
        Args:
            frame: BGR image
            face_id: Unique identifier for this face
        
        Returns:
            {
                'pose_detected': bool,
                'yaw': float,    # Left-right rotation (-90 to 90)
                'pitch': float,  # Up-down rotation (-90 to 90)
                'roll': float,   # Head tilt (-90 to 90)
                'is_attentive': bool,
                'looking_away': bool,
                'looking_away_duration': float,
                'distraction_count': int,
                'attention_status': str  # 'attentive', 'distracted', 'looking_away'
            }
        """
        # Convert to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.face_mesh.process(rgb_frame)
        
        result = {
            'pose_detected': False,
            'yaw': 0.0,
            'pitch': 0.0,
            'roll': 0.0,
            'is_attentive': False,
            'looking_away': False,
            'looking_away_duration': 0.0,
            'distraction_count': self.distraction_counts.get(face_id, 0),
            'attention_status': 'unknown'
        }
        
        if not results.multi_face_landmarks:
            # No face detected
            if face_id in self.looking_away_start_times:
                del self.looking_away_start_times[face_id]
            return result
        
        # Process first face (or specific face by index)
        face_landmarks = results.multi_face_landmarks[0]
        
        h, w, c = frame.shape
        
        # 2D image points from face landmarks
        # Corresponding to model_points indices
        image_points = np.array([
            (face_landmarks.landmark[1].x * w, face_landmarks.landmark[1].y * h),      # Nose tip
            (face_landmarks.landmark[152].x * w, face_landmarks.landmark[152].y * h),  # Chin
            (face_landmarks.landmark[33].x * w, face_landmarks.landmark[33].y * h),    # Left eye left corner
            (face_landmarks.landmark[263].x * w, face_landmarks.landmark[263].y * h),  # Right eye right corner
            (face_landmarks.landmark[61].x * w, face_landmarks.landmark[61].y * h),    # Left mouth corner
            (face_landmarks.landmark[291].x * w, face_landmarks.landmark[291].y * h)   # Right mouth corner
        ], dtype=np.float64)
        
        # Camera internals (assuming standard webcam)
        focal_length = w
        center = (w / 2, h / 2)
        camera_matrix = np.array([
            [focal_length, 0, center[0]],
            [0, focal_length, center[1]],
            [0, 0, 1]
        ], dtype=np.float64)
        
        # Assuming no lens distortion
        dist_coeffs = np.zeros((4, 1))
        
        # Solve PnP (Perspective-n-Point)
        success, rotation_vector, translation_vector = cv2.solvePnP(
            self.model_points,
            image_points,
            camera_matrix,
            dist_coeffs,
            flags=cv2.SOLVEPNP_ITERATIVE
        )
        
        if not success:
            return result
        
        # Convert rotation vector to rotation matrix
        rotation_matrix, _ = cv2.Rodrigues(rotation_vector)
        
        # Calculate Euler angles from rotation matrix
        # Using decomposition
        sy = np.sqrt(rotation_matrix[0, 0] ** 2 + rotation_matrix[1, 0] ** 2)
        
        singular = sy < 1e-6
        
        if not singular:
            pitch = np.arctan2(rotation_matrix[2, 1], rotation_matrix[2, 2])
            yaw = np.arctan2(-rotation_matrix[2, 0], sy)
            roll = np.arctan2(rotation_matrix[1, 0], rotation_matrix[0, 0])
        else:
            pitch = np.arctan2(-rotation_matrix[1, 2], rotation_matrix[1, 1])
            yaw = np.arctan2(-rotation_matrix[2, 0], sy)
            roll = 0
        
        # Convert to degrees
        pitch = np.degrees(pitch)
        yaw = np.degrees(yaw)
        roll = np.degrees(roll)
        
        result['pose_detected'] = True
        result['yaw'] = yaw
        result['pitch'] = pitch
        result['roll'] = roll
        
        # Determine attention status
        yaw_attentive = self.yaw_range[0] <= yaw <= self.yaw_range[1]
        pitch_attentive = self.pitch_range[0] <= pitch <= self.pitch_range[1]
        
        if yaw_attentive and pitch_attentive:
            result['is_attentive'] = True
            result['attention_status'] = 'attentive'
            
            # Reset looking away tracking
            if face_id in self.looking_away_start_times:
                # Just stopped looking away
                duration = time.time() - self.looking_away_start_times[face_id]
                
                # If they were distracted long enough, count it
                if duration >= self.distraction_time_threshold:
                    if face_id not in self.distraction_counts:
                        self.distraction_counts[face_id] = 0
                    self.distraction_counts[face_id] += 1
                    result['distraction_count'] = self.distraction_counts[face_id]
                
                del self.looking_away_start_times[face_id]
        else:
            result['looking_away'] = True
            result['attention_status'] = 'looking_away'
            
            # Track how long they've been looking away
            if face_id not in self.looking_away_start_times:
                self.looking_away_start_times[face_id] = time.time()
            
            duration = time.time() - self.looking_away_start_times[face_id]
            result['looking_away_duration'] = duration
            
            # Check if duration exceeds distraction threshold
            if duration >= self.distraction_time_threshold:
                result['attention_status'] = 'distracted'
        
        return result
    
    def draw_head_pose(self, frame: np.ndarray, result: Dict,
                      position: Tuple[int, int] = (10, 100)) -> np.ndarray:
        """
        Draw head pose information on frame
        
        Args:
            frame: BGR image
            result: Result from get_head_pose()
            position: (x, y) position for text
        
        Returns:
            Annotated frame
        """
        annotated_frame = frame.copy()
        x, y = position
        
        if result['pose_detected']:
            # Display angles
            cv2.putText(annotated_frame, f"Yaw: {result['yaw']:.1f}°", (x, y),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            cv2.putText(annotated_frame, f"Pitch: {result['pitch']:.1f}°", (x, y + 25),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            # Display attention status
            if result['attention_status'] == 'attentive':
                status = "ATTENTIVE"
                color = (0, 255, 0)
            elif result['attention_status'] == 'distracted':
                status = f"DISTRACTED ({result['looking_away_duration']:.1f}s)"
                color = (0, 0, 255)
            else:
                status = f"Looking Away ({result['looking_away_duration']:.1f}s)"
                color = (0, 165, 255)
            
            cv2.putText(annotated_frame, status, (x, y + 50),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
            
            # Display distraction count
            cv2.putText(annotated_frame, f"Distractions: {result['distraction_count']}", 
                       (x, y + 80), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        return annotated_frame
    
    def reset_tracking(self, face_id: int = None):
        """
        Reset tracking for specific face or all faces
        
        Args:
            face_id: Face ID to reset, or None to reset all
        """
        if face_id is None:
            self.looking_away_start_times.clear()
            self.distraction_counts.clear()
        else:
            if face_id in self.looking_away_start_times:
                del self.looking_away_start_times[face_id]
            if face_id in self.distraction_counts:
                del self.distraction_counts[face_id]
    
    def cleanup(self):
        """Release resources"""
        self.face_mesh.close()


# Test the head pose estimator
if __name__ == "__main__":
    print("🧪 Testing Head Pose Estimator...")
    print("💡 Turn your head away for 5+ seconds to trigger distraction alert")
    print("📹 Press 'q' to quit, 'r' to reset tracking")
    
    # Initialize estimator
    estimator = HeadPoseEstimator()
    
    # Test with webcam
    cap = cv2.VideoCapture(0)
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Get head pose
        result = estimator.get_head_pose(frame, face_id=0)
        
        # Draw status
        frame = estimator.draw_head_pose(frame, result)
        
        # Display
        cv2.imshow('Head Pose Test', frame)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('r'):
            estimator.reset_tracking()
            print("🔄 Tracking reset")
    
    cap.release()
    cv2.destroyAllWindows()
    estimator.cleanup()
    print("✅ Test completed")
