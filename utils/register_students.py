"""
Utility script to register students with face encodings
"""

import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import Database, StudentModel
from computer_vision.face_detector import FaceDetector
import cv2

def register_from_photo(name, roll_number, class_name, photo_path):
    """
    Register a student from a photo file
    
    Args:
        name: Student name
        roll_number: Roll number
        class_name: Class/section
        photo_path: Path to student photo
    """
    db = Database()
    student_model = StudentModel(db)
    face_detector = FaceDetector()
    
    print(f"\n📸 Registering {name} from photo...")
    
    # Generate face encoding
    face_encoding = face_detector.encode_face_from_image(photo_path)
    
    if face_encoding is None:
        print(f"❌ Failed to detect face in {photo_path}")
        return False
    
    # Register student
    student_id = student_model.register_student(name, roll_number, class_name, face_encoding)
    
    if student_id == -1:
        print(f"❌ Student with roll number {roll_number} already exists")
        return False
    
    print(f"✅ Successfully registered {name} (ID: {student_id})")
    face_detector.cleanup()
    return True

def register_from_webcam(name, roll_number, class_name):
    """
    Register a student by capturing from webcam
    
    Args:
        name: Student name
        roll_number: Roll number
        class_name: Class/section
    """
    db = Database()
    student_model = StudentModel(db)
    face_detector = FaceDetector()
    
    print(f"\n📷 Opening camera for {name}...")
    print("Press SPACE to capture, ESC to cancel")
    
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("❌ Failed to open camera")
        return False
    
    captured_encoding = None
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Detect faces
            faces = face_detector.detect_faces(frame)
            
            # Draw rectangles
            for (x, y, w, h) in faces:
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            
            # Instructions
            cv2.putText(frame, "Press SPACE to capture", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(frame, f"Faces detected: {len(faces)}", (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            cv2.imshow('Register Student', frame)
            
            key = cv2.waitKey(1) & 0xFF
            
            if key == 32:  # SPACE
                if len(faces) == 1:
                    # Capture encoding
                    captured_encoding = face_detector.encode_face_from_frame(frame, faces[0])
                    if captured_encoding is not None:
                        print("✅ Face captured successfully!")
                        break
                else:
                    print(f"⚠️ Please ensure exactly 1 face is visible (detected: {len(faces)})")
            
            elif key == 27:  # ESC
                print("❌ Registration cancelled")
                break
    
    finally:
        cap.release()
        cv2.destroyAllWindows()
    
    if captured_encoding is None:
        print("❌ No face captured")
        face_detector.cleanup()
        return False
    
    # Register student
    student_id = student_model.register_student(name, roll_number, class_name, captured_encoding)
    
    if student_id == -1:
        print(f"❌ Student with roll number {roll_number} already exists")
        face_detector.cleanup()
        return False
    
    print(f"✅ Successfully registered {name} (ID: {student_id})")
    face_detector.cleanup()
    return True

def bulk_register_from_folder(class_name, folder_path):
    """
    Register multiple students from a folder of photos
    Photo filename format: "Name_RollNumber.jpg"
    
    Example: "John_Doe_CS101.jpg"
    """
    import glob
    
    photos = glob.glob(os.path.join(folder_path, "*.jpg")) + \
             glob.glob(os.path.join(folder_path, "*.png"))
    
    print(f"\n📁 Found {len(photos)} photos in {folder_path}")
    
    for photo_path in photos:
        filename = os.path.basename(photo_path)
        name_parts = os.path.splitext(filename)[0].split('_')
        
        if len(name_parts) < 2:
            print(f"⚠️ Skipping {filename} - Invalid format (use Name_RollNumber.jpg)")
            continue
        
        roll_number = name_parts[-1]
        name = ' '.join(name_parts[:-1])
        
        register_from_photo(name, roll_number, class_name, photo_path)

if __name__ == "__main__":
    print("="*60)
    print("🎓 Student Registration Utility")
    print("="*60)
    
    print("\nOptions:")
    print("1. Register from webcam")
    print("2. Register from photo file")
    print("3. Bulk register from folder")
    
    choice = input("\nEnter choice (1-3): ").strip()
    
    if choice == "1":
        name = input("Student name: ")
        roll_number = input("Roll number: ")
        class_name = input("Class: ")
        register_from_webcam(name, roll_number, class_name)
    
    elif choice == "2":
        name = input("Student name: ")
        roll_number = input("Roll number: ")
        class_name = input("Class: ")
        photo_path = input("Photo path: ")
        register_from_photo(name, roll_number, class_name, photo_path)
    
    elif choice == "3":
        class_name = input("Class: ")
        folder_path = input("Folder path: ")
        bulk_register_from_folder(class_name, folder_path)
    
    else:
        print("❌ Invalid choice")
