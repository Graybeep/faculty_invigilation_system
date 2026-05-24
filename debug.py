import sqlite3
import os

def recreate_database():
    """Completely recreate the database with correct structure"""
    
    # Backup old database
    if os.path.exists('seating.db'):
        os.rename('seating.db', 'seating.db.backup')
        print("Backed up old database to seating.db.backup")
    
    conn = sqlite3.connect('seating.db')
    c = conn.cursor()
    
    # Create tables with correct constraints
    print("Creating new database structure...")
    
    # Faculty table with correct constraint
    c.execute('''CREATE TABLE faculty (
                    faculty_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    designation TEXT CHECK(designation IN ('Professor', 'Associate Professor', 'Assistant Professor', 'Lecturer')) NOT NULL,
                    department TEXT NOT NULL,
                    total_duties INTEGER DEFAULT 0,
                    remaining_duties INTEGER DEFAULT 0,
                    is_available BOOLEAN DEFAULT TRUE
                )''')
    
    # Other tables...
    c.execute('''CREATE TABLE halls (
                    hall_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    hall_name TEXT NOT NULL UNIQUE,
                    capacity INTEGER NOT NULL,
                    is_available BOOLEAN DEFAULT TRUE
                )''')
    
    c.execute('''CREATE TABLE exams (
                    exam_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    exam_type TEXT CHECK(exam_type IN ('Mid Term', 'Missed Evaluation', 'End Sem', 'Supplementary Exam')) NOT NULL,
                    date DATE NOT NULL,
                    session TEXT CHECK(session IN ('Forenoon', 'Afternoon')) NOT NULL,
                    rooms_required INTEGER NOT NULL,
                    invigilators_required INTEGER NOT NULL,
                    course_code TEXT,
                    course_name TEXT
                )''')
    
    c.execute('''CREATE TABLE faculty_duties (
                    duty_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    faculty_id INTEGER NOT NULL,
                    exam_id INTEGER NOT NULL,
                    duties_assigned INTEGER DEFAULT 1,
                    FOREIGN KEY (faculty_id) REFERENCES faculty (faculty_id),
                    FOREIGN KEY (exam_id) REFERENCES exams (exam_id)
                )''')
    
    c.execute('''CREATE TABLE duty_allocations (
                    allocation_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    exam_id INTEGER NOT NULL,
                    date DATE NOT NULL,
                    session TEXT NOT NULL,
                    faculty_id INTEGER NOT NULL,
                    FOREIGN KEY (exam_id) REFERENCES exams (exam_id),
                    FOREIGN KEY (faculty_id) REFERENCES faculty (faculty_id)
                )''')
    
    c.execute('''CREATE TABLE users (
                    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    role TEXT DEFAULT 'admin'
                )''')
    
    # Insert sample data
    print("Inserting sample data...")
    
    # Faculty with correct designations
    faculty_data = [
        ('Dr. Smith', 'Professor', 'Computer Science', 10, 10, True),
        ('Prof. Johnson', 'Professor', 'Mathematics', 10, 10, True),
        ('Dr. Williams', 'Associate Professor', 'Physics', 12, 12, True),
        ('Prof. Brown', 'Associate Professor', 'Chemistry', 12, 12, True),
        ('Dr. Davis', 'Assistant Professor', 'Computer Science', 15, 15, True),
        ('Prof. Miller', 'Assistant Professor', 'Mathematics', 15, 15, True),
        ('Dr. Wilson', 'Lecturer', 'Physics', 20, 20, True),
        ('Prof. Moore', 'Lecturer', 'Chemistry', 20, 20, True)
    ]
    
    c.executemany('''INSERT INTO faculty (name, designation, department, total_duties, remaining_duties, is_available)
                     VALUES (?, ?, ?, ?, ?, ?)''', faculty_data)
    
    # Default admin user
    c.execute('''INSERT INTO users (username, password, role)
                 VALUES (?, ?, ?)''', ('admin', 'admin123', 'admin'))
    
    conn.commit()
    conn.close()
    print("New database created successfully!")

# Uncomment the line below to recreate the database
# recreate_database()