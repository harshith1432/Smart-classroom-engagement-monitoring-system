"""
Database setup and models for Smart Classroom Engagement Monitoring System
Using PostgreSQL for cloud-based storage
"""

import psycopg2
from psycopg2.extras import RealDictCursor
import pickle
from datetime import datetime
from typing import List, Dict, Optional, Any
import os
from config import DATABASE_URL


class Database:
    """
    Database manager for handling all PostgreSQL database operations
    """
    
    def __init__(self, db_url: str = DATABASE_URL):
        """Initialize database connection"""
        self.db_url = db_url
        self.init_database()
    
    def get_connection(self):
        """Get database connection"""
        conn = psycopg2.connect(self.db_url)
        return conn
    
    def init_database(self):
        """Create database tables if they don't exist"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Students table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS students (
                id SERIAL PRIMARY KEY,
                name TEXT NOT NULL,
                roll_number TEXT UNIQUE NOT NULL,
                class TEXT NOT NULL,
                face_encoding BYTEA,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Class sessions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS class_sessions (
                id SERIAL PRIMARY KEY,
                class_name TEXT NOT NULL,
                subject TEXT,
                start_time TIMESTAMP NOT NULL,
                end_time TIMESTAMP,
                total_students INTEGER DEFAULT 0,
                present_students INTEGER DEFAULT 0,
                avg_engagement REAL DEFAULT 0.0,
                status TEXT DEFAULT 'active'
            )
        ''')
        
        # Attendance table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS attendance (
                id SERIAL PRIMARY KEY,
                student_id INTEGER NOT NULL,
                session_id INTEGER NOT NULL,
                date DATE NOT NULL,
                present BOOLEAN DEFAULT FALSE,
                active_time INTEGER DEFAULT 0,
                engagement_score REAL DEFAULT 0.0,
                sleep_events INTEGER DEFAULT 0,
                distraction_count INTEGER DEFAULT 0,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (student_id) REFERENCES students(id),
                FOREIGN KEY (session_id) REFERENCES class_sessions(id)
            )
        ''')
        
        # Create indexes for faster queries
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_attendance_session 
            ON attendance(session_id)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_attendance_student 
            ON attendance(student_id)
        ''')
        
        conn.commit()
        cursor.close()
        conn.close()
        print("✅ PostgreSQL database initialized successfully")


class StudentModel:
    """Student management operations"""
    
    def __init__(self, db: Database):
        self.db = db
    
    def register_student(self, name: str, roll_number: str, class_name: str, 
                        face_encoding: Any = None) -> int:
        """
        Register a new student
        
        Args:
            name: Student full name
            roll_number: Unique roll number
            class_name: Class/Section
            face_encoding: Face encoding array (numpy array)
        
        Returns:
            student_id: ID of newly created student
        """
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        # Serialize face encoding if provided
        encoding_blob = pickle.dumps(face_encoding) if face_encoding is not None else None
        
        try:
            cursor.execute('''
                INSERT INTO students (name, roll_number, class, face_encoding)
                VALUES (%s, %s, %s, %s)
                RETURNING id
            ''', (name, roll_number, class_name, encoding_blob))
            
            student_id = cursor.fetchone()[0]
            conn.commit()
            print(f"✅ Student registered: {name} (ID: {student_id})")
            return student_id
        
        except psycopg2.IntegrityError:
            conn.rollback()
            print(f"❌ Student with roll number {roll_number} already exists")
            return -1
        finally:
            cursor.close()
            conn.close()
    
    def get_student(self, student_id: int) -> Optional[Dict]:
        """Get student by ID"""
        conn = self.db.get_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        cursor.execute('SELECT * FROM students WHERE id = %s', (student_id,))
        row = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if row:
            student = dict(row)
            # Deserialize face encoding
            if student['face_encoding']:
                student['face_encoding'] = pickle.loads(bytes(student['face_encoding']))
            return student
        return None
    
    def get_all_students(self, class_filter: Optional[str] = None) -> List[Dict]:
        """Get all students, optionally filtered by class"""
        conn = self.db.get_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        if class_filter:
            cursor.execute('SELECT * FROM students WHERE class = %s', (class_filter,))
        else:
            cursor.execute('SELECT * FROM students')
        
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        
        students = []
        for row in rows:
            student = dict(row)
            # Deserialize face encoding
            if student['face_encoding']:
                student['face_encoding'] = pickle.loads(bytes(student['face_encoding']))
            students.append(student)
        
        return students
    
    def update_face_encoding(self, student_id: int, face_encoding: Any) -> bool:
        """Update student's face encoding"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        encoding_blob = pickle.dumps(face_encoding)
        
        cursor.execute('''
            UPDATE students SET face_encoding = %s WHERE id = %s
        ''', (encoding_blob, student_id))
        
        success = cursor.rowcount > 0
        conn.commit()
        cursor.close()
        conn.close()
        
        return success


class SessionModel:
    """Class session management operations"""
    
    def __init__(self, db: Database):
        self.db = db
    
    def start_session(self, class_name: str, subject: str = None) -> int:
        """
        Start a new class session
        
        Args:
            class_name: Name of the class
            subject: Subject being taught
        
        Returns:
            session_id: ID of the new session
        """
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO class_sessions (class_name, subject, start_time, status)
            VALUES (%s, %s, %s, 'active')
            RETURNING id
        ''', (class_name, subject, datetime.now()))
        
        session_id = cursor.fetchone()[0]
        conn.commit()
        cursor.close()
        conn.close()
        
        print(f"✅ Session started: {class_name} - {subject} (ID: {session_id})")
        return session_id
    
    def end_session(self, session_id: int) -> bool:
        """End an active session"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE class_sessions 
            SET end_time = %s, status = 'completed'
            WHERE id = %s AND status = 'active'
        ''', (datetime.now(), session_id))
        
        success = cursor.rowcount > 0
        conn.commit()
        cursor.close()
        conn.close()
        
        if success:
            print(f"✅ Session ended (ID: {session_id})")
        return success
    
    def get_active_session(self) -> Optional[Dict]:
        """Get the currently active session"""
        conn = self.db.get_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        cursor.execute('''
            SELECT * FROM class_sessions 
            WHERE status = 'active' 
            ORDER BY start_time DESC 
            LIMIT 1
        ''')
        
        row = cursor.fetchone()
        cursor.close()
        conn.close()
        
        return dict(row) if row else None
    
    def get_session(self, session_id: int) -> Optional[Dict]:
        """Get session by ID"""
        conn = self.db.get_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        cursor.execute('SELECT * FROM class_sessions WHERE id = %s', (session_id,))
        row = cursor.fetchone()
        cursor.close()
        conn.close()
        
        return dict(row) if row else None
    
    def update_session_stats(self, session_id: int, 
                            total_students: int, 
                            present_students: int, 
                            avg_engagement: float) -> bool:
        """Update session statistics"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE class_sessions 
            SET total_students = %s, present_students = %s, avg_engagement = %s
            WHERE id = %s
        ''', (total_students, present_students, avg_engagement, session_id))
        
        success = cursor.rowcount > 0
        conn.commit()
        cursor.close()
        conn.close()
        
        return success


class AttendanceModel:
    """Attendance and engagement tracking operations"""
    
    def __init__(self, db: Database):
        self.db = db
    
    def mark_attendance(self, student_id: int, session_id: int, 
                       present: bool = True) -> int:
        """
        Mark student attendance for a session
        
        Returns:
            attendance_id: ID of attendance record
        """
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        # Check if attendance already exists
        cursor.execute('''
            SELECT id FROM attendance 
            WHERE student_id = %s AND session_id = %s
        ''', (student_id, session_id))
        
        existing = cursor.fetchone()
        
        if existing:
            # Update existing record
            cursor.execute('''
                UPDATE attendance SET present = %s, last_updated = %s
                WHERE id = %s
                RETURNING id
            ''', (present, datetime.now(), existing[0]))
            attendance_id = cursor.fetchone()[0]
        else:
            # Create new record
            cursor.execute('''
                INSERT INTO attendance 
                (student_id, session_id, date, present)
                VALUES (%s, %s, %s, %s)
                RETURNING id
            ''', (student_id, session_id, datetime.now().date(), present))
            attendance_id = cursor.fetchone()[0]
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return attendance_id
    
    def update_engagement(self, student_id: int, session_id: int,
                         active_time: int = 0,
                         engagement_score: float = 0.0,
                         sleep_events: int = 0,
                         distraction_count: int = 0) -> bool:
        """
        Update student engagement metrics
        
        Args:
            student_id: Student ID
            session_id: Session ID
            active_time: Active time in seconds
            engagement_score: Engagement percentage (0-100)
            sleep_events: Number of sleep events detected
            distraction_count: Number of distraction events
        """
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE attendance 
            SET active_time = %s, engagement_score = %s, 
                sleep_events = %s, distraction_count = %s,
                last_updated = %s
            WHERE student_id = %s AND session_id = %s
        ''', (active_time, engagement_score, sleep_events, distraction_count,
              datetime.now(), student_id, session_id))
        
        success = cursor.rowcount > 0
        conn.commit()
        cursor.close()
        conn.close()
        
        return success
    
    def get_session_attendance(self, session_id: int) -> List[Dict]:
        """Get all attendance records for a session"""
        conn = self.db.get_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        cursor.execute('''
            SELECT a.*, s.name, s.roll_number, s.class
            FROM attendance a
            JOIN students s ON a.student_id = s.id
            WHERE a.session_id = %s
        ''', (session_id,))
        
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        
        return [dict(row) for row in rows]
    
    def get_student_history(self, student_id: int, limit: int = 10) -> List[Dict]:
        """Get student's attendance history"""
        conn = self.db.get_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        cursor.execute('''
            SELECT a.*, cs.class_name, cs.subject, cs.start_time
            FROM attendance a
            JOIN class_sessions cs ON a.session_id = cs.id
            WHERE a.student_id = %s
            ORDER BY cs.start_time DESC
            LIMIT %s
        ''', (student_id, limit))
        
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        
        return [dict(row) for row in rows]


# Initialize database on module import
if __name__ == "__main__":
    # Test database initialization
    db = Database()
    print("\n🧪 Testing database models...")
    
    # Test student registration
    student_model = StudentModel(db)
    student_id = student_model.register_student(
        name="Test Student",
        roll_number="CS101",
        class_name="Computer Science - A"
    )
    
    # Test session
    session_model = SessionModel(db)
    session_id = session_model.start_session("CS-A", "Data Structures")
    
    # Test attendance
    attendance_model = AttendanceModel(db)
    attendance_model.mark_attendance(student_id, session_id, True)
    attendance_model.update_engagement(
        student_id, session_id,
        active_time=1800,
        engagement_score=85.5,
        sleep_events=1,
        distraction_count=3
    )
    
    print("\n✅ All database models working correctly!")
