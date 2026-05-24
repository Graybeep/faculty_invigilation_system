import sqlite3
import os

DB_NAME = "seating.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Check if users table exists
    c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
    users_table_exists = c.fetchone() is not None
    
    # Faculty table with new structure
    c.execute('''CREATE TABLE IF NOT EXISTS faculty (
                    faculty_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    designation TEXT CHECK(designation IN ('Professor', 'Assistant Professor', 'Associate Professor', 'Lecturer')) NOT NULL,
                    department TEXT NOT NULL,
                    total_duties INTEGER DEFAULT 0,
                    remaining_duties INTEGER DEFAULT 0,
                    is_available BOOLEAN DEFAULT TRUE
                )''')
    
    # Exam halls table
    c.execute('''CREATE TABLE IF NOT EXISTS halls (
                    hall_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    hall_name TEXT NOT NULL UNIQUE,
                    capacity INTEGER NOT NULL,
                    is_available BOOLEAN DEFAULT TRUE
                )''')
    
    # Exams table with new exam types
    c.execute('''CREATE TABLE IF NOT EXISTS exams (
                    exam_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    exam_type TEXT CHECK(exam_type IN ('Mid Term', 'Missed Evaluation', 'End Sem', 'Supplementary Exam')) NOT NULL,
                    date DATE NOT NULL,
                    session TEXT CHECK(session IN ('Forenoon', 'Afternoon')) NOT NULL,
                    rooms_required INTEGER NOT NULL,
                    invigilators_required INTEGER NOT NULL,
                    course_code TEXT,
                    course_name TEXT
                )''')
    
    # Faculty duty allocation table
    c.execute('''CREATE TABLE IF NOT EXISTS faculty_duties (
                    duty_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    faculty_id INTEGER NOT NULL,
                    exam_id INTEGER NOT NULL,
                    duties_assigned INTEGER DEFAULT 1,
                    FOREIGN KEY (faculty_id) REFERENCES faculty (faculty_id),
                    FOREIGN KEY (exam_id) REFERENCES exams (exam_id)
                )''')
    
    # Duty allocation table
    c.execute('''CREATE TABLE IF NOT EXISTS duty_allocations (
                    allocation_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    exam_id INTEGER NOT NULL,
                    date DATE NOT NULL,
                    session TEXT NOT NULL,
                    faculty_id INTEGER NOT NULL,
                    FOREIGN KEY (exam_id) REFERENCES exams (exam_id),
                    FOREIGN KEY (faculty_id) REFERENCES faculty (faculty_id)
                )''')
    
    # Users table for authentication
    if not users_table_exists:
        c.execute('''CREATE TABLE users (
                        user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                        username TEXT UNIQUE NOT NULL,
                        password TEXT NOT NULL,
                        role TEXT DEFAULT 'admin'
                    )''')
        
        # Default admin user
        c.execute('''INSERT INTO users (username, password, role)
                     VALUES (?, ?, ?)''', ('admin', 'admin123', 'admin'))
        print("Created users table and added default admin user")
    
    # Insert sample data only if tables are empty
    # Check if faculty table is empty
    c.execute("SELECT COUNT(*) FROM faculty")
    if c.fetchone()[0] == 0:
        faculty_data = [
            ('Dr. Smith', 'Professor', 'Computer Science', 10, 10, True),
            ('Prof. Johnson', 'Professor', 'Mathematics', 10, 10, True),
            ('Dr. Williams', 'Associate Professor', 'Physics', 12, 12, True),
            ('Prof. Brown', 'Associate Professor', 'Chemistry', 12, 12, True),
            ('Dr. Davis', 'Assistant Professor', 'Computer Science', 15, 15, True),
            ('Prof. Miller', 'Assistant Professor', 'Mathematics', 15, 15, True),
            ('Dr. Wilson', 'Lecturer', 'Physics', 20, 20, True),
            ('Prof. Moore', 'Lecturer', 'Chemistry', 20, 20, True),
            ('Dr. Taylor', 'Professor', 'Electronics', 10, 10, True),
            ('Prof. Anderson', 'Associate Professor', 'Mechanical', 12, 12, True)
        ]
        
        c.executemany('''INSERT INTO faculty (name, designation, department, total_duties, remaining_duties, is_available)
                         VALUES (?, ?, ?, ?, ?, ?)''', faculty_data)
        print("Inserted sample faculty data")
    
    # Check if halls table is empty
    c.execute("SELECT COUNT(*) FROM halls")
    if c.fetchone()[0] == 0:
        halls_data = [
            ('Room 101', 60, True),
            ('Room 102', 60, True),
            ('Room 201', 80, True),
            ('Room 202', 80, True),
            ('Main Hall', 120, True),
            ('Auditorium', 200, True),
            ('Lab A', 40, True),
            ('Lab B', 40, True)
        ]
        
        c.executemany('''INSERT INTO halls (hall_name, capacity, is_available)
                         VALUES (?, ?, ?)''', halls_data)
        print("Inserted sample halls data")
    
    # Check if exams table is empty
    c.execute("SELECT COUNT(*) FROM exams")
    if c.fetchone()[0] == 0:
        # Add some sample exams for the next few days
        from datetime import datetime, timedelta
        
        tomorrow = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
        day_after = (datetime.now() + timedelta(days=2)).strftime('%Y-%m-%d')
        
        exams_data = [
            ('Mid Term', tomorrow, 'Forenoon', 2, 4, 'CS101', 'Introduction to Programming'),
            ('End Sem', tomorrow, 'Afternoon', 3, 6, 'MA201', 'Advanced Mathematics'),
            ('Missed Evaluation', day_after, 'Forenoon', 1, 2, 'PH101', 'Physics Fundamentals'),
            ('Supplementary Exam', day_after, 'Afternoon', 2, 4, 'CH201', 'Organic Chemistry')
        ]
        
        c.executemany('''INSERT INTO exams (exam_type, date, session, rooms_required, invigilators_required, course_code, course_name)
                         VALUES (?, ?, ?, ?, ?, ?, ?)''', exams_data)
        print("Inserted sample exams data")
    
    conn.commit()
    conn.close()
    print("Database initialization completed successfully!")

def get_designation_duties(designation):
    """Get total duties for each designation per semester"""
    designation_duties = {
        'Professor': 10,
        'Associate Professor': 12,
        'Assistant Professor': 15,
        'Lecturer': 20
    }
    return designation_duties.get(designation, 10)

def reset_all_duties():
    """Reset all faculty duties to their maximum based on designation"""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Get all faculty
    faculty = c.execute("SELECT faculty_id, designation FROM faculty").fetchall()
    
    for faculty_id, designation in faculty:
        total_duties = get_designation_duties(designation)
        c.execute("UPDATE faculty SET total_duties = ?, remaining_duties = ? WHERE faculty_id = ?",
                 (total_duties, total_duties, faculty_id))
    
    # Clear all duty allocations and faculty duties
    c.execute("DELETE FROM duty_allocations")
    c.execute("DELETE FROM faculty_duties")
    
    conn.commit()
    conn.close()
    print("All duties reset successfully!")

def update_faculty_designations():
    """Update old designation values to new ones"""
    conn = get_db_connection()
    c = conn.cursor()
    
    try:
        # Map old designations to new ones
        designation_mapping = {
            'Level1': 'Professor',
            'Level2': 'Associate Professor', 
            'Level3': 'Assistant Professor',
            'Level4': 'Lecturer'
        }
        
        # Update each old designation
        for old_designation, new_designation in designation_mapping.items():
            c.execute("UPDATE faculty SET designation = ? WHERE designation = ?", 
                     (new_designation, old_designation))
            updated_count = c.rowcount
            if updated_count > 0:
                print(f"Updated {updated_count} faculty from {old_designation} to {new_designation}")
        
        conn.commit()
        print("Faculty designations updated successfully!")
        
    except Exception as e:
        print(f"Error updating designations: {e}")
        conn.rollback()
    finally:
        conn.close()
def view_tables():
    """View all tables and their contents (for debugging)"""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Get all table names
    c.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = c.fetchall()
    
    for table in tables:
        table_name = table[0]
        print(f"\n--- {table_name} ---")
        try:
            c.execute(f"SELECT * FROM {table_name}")
            rows = c.fetchall()
            if rows:
                # Get column names
                col_names = [description[0] for description in c.description]
                print("Columns:", col_names)
                for row in rows:
                    print(row)
            else:
                print("No data")
        except sqlite3.Error as e:
            print(f"Error reading table {table_name}: {e}")
    
    conn.close()

if __name__ == "__main__":
    print("Initializing database...")
    init_db()
    print("\nDatabase contents:")
    view_tables()
    
    # Uncomment the line below to reset all duties
    # reset_all_duties()