"""
Face Detection Module using face_recognition library
Detects and identifies student faces in classroom
"""

import cv2
import numpy as np
import face_recognition
from typing import List, Dict, Tuple, Optional
import pickle
import os


class FaceDetector:
    """
    Face detection and recognition for student identification
    """
    
    def __init__(self, detection_confidence: float = 0.5):
        """
        Initialize face detector
        
        Args:
            detection_confidence: Minimum confidence for face detection (0.0-1.0)
        """
        # No initialization needed - face_recognition uses HOG-based detection
        self.detection_confidence = detection_confidence
        
        # Store known face encodings for recognition
        self.known_face_encodings = []
        self.known_face_ids = []
        self.known_face_names = []
        
        print("✅ Face Detector initialized (using face_recognition/dlib)")
    
    def load_student_encodings(self, students: List[Dict]):
        """
        Load face encodings for registered students
        
        Args:
            students: List of student dicts with 'id', 'name', and 'face_encoding'
        """
        self.known_face_encodings = []
        self.known_face_ids = []
        self.known_face_names = []
        
        for student in students:
            if student.get('face_encoding') is not None:
                self.known_face_encodings.append(student['face_encoding'])
                self.known_face_ids.append(student['id'])
                self.known_face_names.append(student['name'])
        
        print(f"✅ Loaded {len(self.known_face_encodings)} student face encodings")
    
    def detect_faces(self, frame: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """
        Detect faces in frame using face_recognition library
        
        Args:
            frame: BGR image from camera
        
        Returns:
            List of face bounding boxes [(x, y, w, h), ...]
        """
        # Convert BGR to RGB for face_recognition
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Detect faces using HOG-based detector (faster) or CNN (more accurate but slower)
        # face_locations format: (top, right, bottom, left)
        face_locations = face_recognition.face_locations(rgb_frame, model='hog')
        
        # Convert from (top, right, bottom, left) to (x, y, w, h)
        faces = []
        for (top, right, bottom, left) in face_locations:
            x = left
            y = top
            w = right - left
            h = bottom - top
            faces.append((x, y, w, h))
        
        return faces
    
    def recognize_faces(self, frame: np.ndarray, 
                       face_locations: List[Tuple[int, int, int, int]]) -> List[Dict]:
        """
        Recognize students from detected faces
        
        Args:
            frame: BGR image
            face_locations: List of (x, y, w, h) tuples
        
        Returns:
            List of recognition results with student_id, name, confidence
        """
        if len(self.known_face_encodings) == 0:
            return []
        
        # Convert to RGB for face_recognition library
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Convert (x, y, w, h) to (top, right, bottom, left) format
        face_locations_converted = []
        for (x, y, w, h) in face_locations:
            top = y
            right = x + w
            bottom = y + h
            left = x
            face_locations_converted.append((top, right, bottom, left))
        
        # Get face encodings for detected faces
        face_encodings = face_recognition.face_encodings(rgb_frame, face_locations_converted)
        
        recognized_faces = []
        for i, face_encoding in enumerate(face_encodings):
            # Compare with known faces
            matches = face_recognition.compare_faces(
                self.known_face_encodings, 
                face_encoding,
                tolerance=0.6  # Lower = more strict
            )
            
            # Calculate face distances
            face_distances = face_recognition.face_distance(
                self.known_face_encodings, 
                face_encoding
            )
            
            student_id = None
            name = "Unknown"
            confidence = 0.0
            
            if len(face_distances) > 0:
                best_match_index = np.argmin(face_distances)
                
                if matches[best_match_index]:
                    student_id = self.known_face_ids[best_match_index]
                    name = self.known_face_names[best_match_index]
                    # Convert distance to confidence (0-100%)
                    confidence = (1 - face_distances[best_match_index]) * 100
            
            x, y, w, h = face_locations[i]
            recognized_faces.append({
                'student_id': student_id,
                'name': name,
                'confidence': confidence,
                'bbox': (x, y, w, h)
            })
        
        return recognized_faces
    
    def encode_face_from_image(self, image_path: str) -> Optional[np.ndarray]:
        """
        Generate face encoding from an image file
        
        Args:
            image_path: Path to student photo
        
        Returns:
            Face encoding array or None if no face found
        """
        # Load image
        image = face_recognition.load_image_file(image_path)
        
        # Find face encodings
        encodings = face_recognition.face_encodings(image)
        
        if len(encodings) > 0:
            print(f"✅ Face encoding created from {image_path}")
            return encodings[0]
        else:
            print(f"❌ No face found in {image_path}")
            return None
    
    def encode_face_from_frame(self, frame: np.ndarray, 
                              bbox: Tuple[int, int, int, int]) -> Optional[np.ndarray]:
        """
        Generate face encoding from video frame
        
        Args:
            frame: BGR image
            bbox: Face bounding box (x, y, w, h)
        
        Returns:
            Face encoding or None if failed
        """
        # Convert to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Convert bbox to face_recognition format
        x, y, w, h = bbox
        face_location = (y, x + w, y + h, x)  # (top, right, bottom, left)
        
        # Get encoding
        encodings = face_recognition.face_encodings(rgb_frame, [face_location])
        
        if len(encodings) > 0:
            return encodings[0]
        return None
    
    def draw_faces(self, frame: np.ndarray, 
                   recognized_faces: List[Dict]) -> np.ndarray:
        """
        Draw bounding boxes and labels on frame
        
        Args:
            frame: BGR image
            recognized_faces: List of recognition results
        
        Returns:
            Annotated frame
        """
        annotated_frame = frame.copy()
        
        for face in recognized_faces:
            x, y, w, h = face['bbox']
            student_id = face['student_id']
            name = face['name']
            confidence = face['confidence']
            status = face.get('status', 'unknown')  # Get attention status
            
            # Choose color based on recognition
            if student_id is not None:
                box_color = (0, 255, 0)  # Green for recognized
                name_label = f"{name} ({confidence:.1f}%)"
            else:
                box_color = (0, 0, 255)  # Red for unknown
                name_label = "Unknown"
            
            # Draw rectangle
            cv2.rectangle(annotated_frame, (x, y), (x + w, y + h), box_color, 2)
            
            # Draw name label background
            name_size, _ = cv2.getTextSize(name_label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
            cv2.rectangle(annotated_frame, (x, y - 30), (x + name_size[0] + 10, y), box_color, -1)
            
            # Draw name text
            cv2.putText(annotated_frame, name_label, (x + 5, y - 10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            # Draw status label below name (only for known status states)
            status = face.get('status', 'unknown')
            
            # Only draw status if it's a meaningful state (not unknown)
            if status in ['attentive', 'sleepy', 'looking_away']:
                # Map status to display text and color
                status_map = {
                    'attentive': ('✓ Active', (0, 200, 0)),      # Green
                    'sleepy': ('😴 Sleeping', (0, 0, 255)),      # Red
                    'looking_away': ('👀 Distracted', (0, 165, 255))  # Orange
                }
                
                status_text, status_color = status_map.get(status, ('', (128, 128, 128)))
                
                if status_text:  # Only draw if we have text
                    # Position status label below the name
                    # Assuming 'y' is the top of the face bbox, and 'h' is its height
                    # The name label is drawn above the bbox, so status should be below
                    status_y_pos = y + h + 18 # Adjusted to match original vertical positioning
                    
                    # Get text size for background
                    (status_w, status_h), _ = cv2.getTextSize(
                        status_text, 
                        cv2.FONT_HERSHEY_SIMPLEX, 
                        0.5, 
                        1
                    )
                    
                    # Draw background rectangle for status
                    cv2.rectangle(
                        annotated_frame,
                        (x, y + h), # Start from bottom-left of face bbox
                        (x + status_w + 10, y + h + 25), # End point for background
                        status_color,
                        -1
                    )
                    
                    # Draw status text
                    cv2.putText(
                        annotated_frame,
                        status_text,
                        (x + 5, status_y_pos), # Text position
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.5,
                        (255, 255, 255),  # White text
                        1,
                        cv2.LINE_AA
                    )
        
        return annotated_frame
    
    def cleanup(self):
        """Release resources"""
        # No cleanup needed for face_recognition library
        pass


# Test the face detector
if __name__ == "__main__":
    print("🧪 Testing Face Detector...")
    
    # Initialize detector
    detector = FaceDetector()
    
    # Test with webcam
    cap = cv2.VideoCapture(0)
    
    print("📹 Press 'q' to quit")
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Detect faces
        faces = detector.detect_faces(frame)
        
        # Draw rectangles
        for (x, y, w, h) in faces:
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
        
        # Display
        cv2.putText(frame, f"Faces detected: {len(faces)}", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.imshow('Face Detection Test', frame)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    cap.release()
    cv2.destroyAllWindows()
    detector.cleanup()
    print("✅ Test completed")
