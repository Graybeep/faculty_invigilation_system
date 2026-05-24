import os
import sqlite3
import csv
from flask import Flask, render_template, request, redirect, url_for, flash, session, Response
from datetime import datetime, timedelta
from functools import wraps

app = Flask(__name__)
app.secret_key = "your_secret_key_here_change_in_production"
DB_NAME = "seating.db"

# Initialize database with new structure
def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Check if users table exists
    c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
    users_table_exists = c.fetchone() is not None
    
    # Faculty table with new structure
 # NEW - correct constraint
    c.execute('''CREATE TABLE IF NOT EXISTS faculty (
                faculty_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                designation TEXT CHECK(designation IN ('Professor', 'Associate Professor', 'Assistant Professor', 'Lecturer')) NOT NULL,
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
            ('Prof. Moore', 'Lecturer', 'Chemistry', 20, 20, True)
        ]
        
        c.executemany('''INSERT INTO faculty (name, designation, department, total_duties, remaining_duties, is_available)
                         VALUES (?, ?, ?, ?, ?, ?)''', faculty_data)
    
    # Check if halls table is empty
    c.execute("SELECT COUNT(*) FROM halls")
    if c.fetchone()[0] == 0:
        halls_data = [
            ('Room 101', 60, True),
            ('Room 102', 60, True),
            ('Room 201', 80, True),
            ('Room 202', 80, True),
            ('Main Hall', 120, True),
            ('Auditorium', 200, True)
        ]
        
        c.executemany('''INSERT INTO halls (hall_name, capacity, is_available)
                         VALUES (?, ?, ?)''', halls_data)
    
    conn.commit()
    conn.close()

init_db()


# Authentication decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# ---------- UTILITY FUNCTIONS ----------
def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def calculate_invigilators_required(exam_type, rooms_required):
    """Calculate invigilators required based on exam type and rooms"""
    duty_requirements = {
        'Mid Term': 2,
        'Missed Evaluation': 2,
        'End Sem': 1,  # per invigilator
        'Supplementary Exam': 2
    }
    
    base_requirement = duty_requirements.get(exam_type, 1)
    
    if exam_type == 'End Sem':
        # For End Sem, we need 2 invigilators per requirement
        return base_requirement * 2 * rooms_required
    else:
        return base_requirement * rooms_required

def get_duty_requirement(exam_type):
    """Get duty requirement for a specific exam type"""
    duty_requirements = {
        'Mid Term': 2,
        'Missed Evaluation': 2,
        'End Sem': 1,
        'Supplementary Exam': 2
    }
    return duty_requirements.get(exam_type, 1)

def get_designation_duties(designation):
    """Get total duties for each designation per semester"""
    designation_duties = {
        'Professor': 10,
        'Associate Professor': 12,
        'Assistant Professor': 15,
        'Lecturer': 20
    }
    return designation_duties.get(designation, 10)

def reset_semester_duties():
    """Reset all faculty duties for new semester"""
    conn = get_db_connection()
    
    # Update all faculty remaining duties to their total duties based on designation
    conn.execute('''
        UPDATE faculty 
        SET remaining_duties = total_duties
    ''')
    
    conn.commit()
    conn.close()
    flash("Semester duties reset successfully!", "success")


# ---------- AUTHENTICATION ROUTES ----------
@app.route("/login", methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()
        
        if user and user['password'] == password:
            session['user_id'] = user['user_id']
            session['username'] = user['username']
            session['role'] = user['role']
            flash('Login successful!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password', 'danger')
    
    return render_template('login.html')

@app.route("/logout")
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

# ---------- MAIN ROUTES ----------
@app.route("/")
@login_required
def index():
    conn = get_db_connection()
    
    # Get statistics for dashboard
    faculty_count = conn.execute("SELECT COUNT(*) FROM faculty WHERE is_available = TRUE").fetchone()[0]
    hall_count = conn.execute("SELECT COUNT(*) FROM halls WHERE is_available = TRUE").fetchone()[0]
    upcoming_exams = conn.execute("""
        SELECT COUNT(*) FROM exams 
        WHERE date >= date('now') 
        ORDER BY date LIMIT 5
    """).fetchone()[0]
    
    # Get recent duty allocations
    recent_allocations = conn.execute("""
        SELECT e.exam_type, e.date, e.session, f.name as faculty_name, f.designation
        FROM duty_allocations da
        JOIN exams e ON da.exam_id = e.exam_id
        JOIN faculty f ON da.faculty_id = f.faculty_id
        WHERE e.date >= date('now')
        ORDER BY e.date, e.session
        LIMIT 5
    """).fetchall()
    
    conn.close()
    
    return render_template("index.html", 
                         faculty_count=faculty_count,
                         hall_count=hall_count,
                         upcoming_exams=upcoming_exams,
                         recent_allocations=recent_allocations)
def remove_duplicate_faculty():
    """Remove duplicate faculty entries from the database"""
    conn = get_db_connection()
    c = conn.cursor()
    
    try:
        # Find and remove duplicates
        c.execute("""
            DELETE FROM faculty 
            WHERE faculty_id NOT IN (
                SELECT MIN(faculty_id) 
                FROM faculty 
                GROUP BY name, designation, department
            )
        """)
        
        deleted_count = c.rowcount
        if deleted_count > 0:
            print(f"Removed {deleted_count} duplicate faculty entries")
        
        conn.commit()
        
    except Exception as e:
        print(f"Error removing duplicates: {e}")
        conn.rollback()
    finally:
        conn.close()

# Update the faculty route to include both fixes
@app.route("/faculty")
@login_required
def faculty():
    # Remove duplicates first
    remove_duplicate_faculty()
    
    # Update designations
    update_faculty_designations()
    
    conn = get_db_connection()
    faculty = conn.execute("""
        SELECT *, (total_duties - remaining_duties) as duties_completed 
        FROM faculty 
        ORDER BY department, designation, name
    """).fetchall()
    conn.close()
    return render_template("faculty.html", faculty=faculty)
@app.route("/add_faculty", methods=["POST"])
@login_required
def add_faculty():
    name = request.form["name"]
    designation = request.form["designation"]
    department = request.form["department"]
    
    # Calculate total duties based on designation
    total_duties = get_designation_duties(designation)
    
    conn = get_db_connection()
    conn.execute("""
        INSERT INTO faculty (name, designation, department, total_duties, remaining_duties) 
        VALUES (?, ?, ?, ?, ?)
    """, (name, designation, department, total_duties, total_duties))
    conn.commit()
    conn.close()
    
    flash("Faculty member added successfully!", "success")
    return redirect(url_for("faculty"))

@app.route("/toggle_faculty/<int:faculty_id>")
@login_required
def toggle_faculty(faculty_id):
    conn = get_db_connection()
    faculty = conn.execute("SELECT * FROM faculty WHERE faculty_id = ?", (faculty_id,)).fetchone()
    new_status = not faculty['is_available']
    
    conn.execute("UPDATE faculty SET is_available = ? WHERE faculty_id = ?", (new_status, faculty_id))
    conn.commit()
    conn.close()
    
    status = "available" if new_status else "unavailable"
    flash(f"Faculty member marked as {status}!", "success")
    return redirect(url_for("faculty"))

@app.route("/reset_duties/<int:faculty_id>")
@login_required
def reset_faculty_duties(faculty_id):
    conn = get_db_connection()
    faculty = conn.execute("SELECT * FROM faculty WHERE faculty_id = ?", (faculty_id,)).fetchone()
    
    if faculty:
        conn.execute("UPDATE faculty SET remaining_duties = total_duties WHERE faculty_id = ?", (faculty_id,))
        conn.commit()
        flash(f"Duties reset for {faculty['name']}!", "success")
    
    conn.close()
    return redirect(url_for("faculty"))

@app.route("/reset_all_duties")
@login_required
def reset_all_duties():
    reset_semester_duties()
    return redirect(url_for("faculty"))

@app.route("/halls")
@login_required
def halls():
    conn = get_db_connection()
    halls = conn.execute("SELECT * FROM halls ORDER BY hall_name").fetchall()
    conn.close()
    return render_template("halls.html", halls=halls)

@app.route("/add_hall", methods=["POST"])
@login_required
def add_hall():
    hall_name = request.form["hall_name"]
    capacity = int(request.form["capacity"])
    
    conn = get_db_connection()
    conn.execute("INSERT INTO halls (hall_name, capacity) VALUES (?, ?)", (hall_name, capacity))
    conn.commit()
    conn.close()
    
    flash("Hall added successfully!", "success")
    return redirect(url_for("halls"))

@app.route("/toggle_hall/<int:hall_id>")
@login_required
def toggle_hall(hall_id):
    conn = get_db_connection()
    hall = conn.execute("SELECT * FROM halls WHERE hall_id = ?", (hall_id,)).fetchone()
    new_status = not hall['is_available']
    
    conn.execute("UPDATE halls SET is_available = ? WHERE hall_id = ?", (new_status, hall_id))
    conn.commit()
    conn.close()
    
    status = "available" if new_status else "unavailable"
    flash(f"Hall marked as {status}!", "success")
    return redirect(url_for("halls"))

@app.route("/exams")
@login_required
def exams():
    conn = get_db_connection()
    exams = conn.execute("""
        SELECT e.*, COUNT(DISTINCT da.faculty_id) as assigned_invigilators 
        FROM exams e 
        LEFT JOIN duty_allocations da ON e.exam_id = da.exam_id 
        GROUP BY e.exam_id 
        ORDER BY e.date, e.session
    """).fetchall()
    conn.close()
    return render_template("exams.html", exams=exams)

@app.route("/add_exam", methods=["POST"])
@login_required
def add_exam():
    exam_type = request.form["exam_type"]
    date = request.form["date"]
    session = request.form["session"]
    rooms_required = int(request.form["rooms_required"])
    course_code = request.form.get("course_code", "")
    course_name = request.form.get("course_name", "")
    
    # Calculate invigilators required
    invigilators_required = calculate_invigilators_required(exam_type, rooms_required)
    
    conn = get_db_connection()
    conn.execute("""
        INSERT INTO exams (exam_type, date, session, rooms_required, invigilators_required, course_code, course_name)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (exam_type, date, session, rooms_required, invigilators_required, course_code, course_name))
    
    exam_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.commit()
    conn.close()
    
    flash(f"Exam added successfully! Required invigilators: {invigilators_required}", "success")
    return redirect(url_for("assign_invigilators", exam_id=exam_id))

@app.route("/assign_invigilators/<int:exam_id>")
@login_required
def assign_invigilators(exam_id):
    conn = get_db_connection()
    
    # Get exam details
    exam = conn.execute("SELECT * FROM exams WHERE exam_id = ?", (exam_id,)).fetchone()
    
    # Get available faculty with remaining duties
    available_faculty = conn.execute("""
        SELECT f.* FROM faculty f 
        WHERE f.is_available = TRUE 
        AND f.remaining_duties > 0
        AND f.faculty_id NOT IN (
            SELECT da.faculty_id FROM duty_allocations da 
            JOIN exams e ON da.exam_id = e.exam_id 
            WHERE e.date = ? AND e.session = ? AND e.exam_id != ?
        )
        ORDER BY f.designation, f.remaining_duties DESC
    """, (exam['date'], exam['session'], exam_id)).fetchall()
    
    conn.close()
    
    return render_template("assignments.html", 
                         exam=exam, 
                         faculty=available_faculty)

@app.route("/make_assignment", methods=["POST"])
@login_required
def make_assignment():
    exam_id = int(request.form["exam_id"])
    faculty_ids = [int(id) for id in request.form.getlist("faculty_ids")]
    
    if not faculty_ids:
        flash("Please select at least one faculty member!", "error")
        return redirect(url_for("assign_invigilators", exam_id=exam_id))
    
    conn = get_db_connection()
    
    # Get exam details
    exam = conn.execute("SELECT * FROM exams WHERE exam_id = ?", (exam_id,)).fetchone()
    
    # Check if we have enough faculty
    if len(faculty_ids) < exam['invigilators_required']:
        flash(f"Not enough faculty selected. Required: {exam['invigilators_required']}", "error")
        return redirect(url_for("assign_invigilators", exam_id=exam_id))
    
    # Get duty requirement for this exam type
    duty_requirement = get_duty_requirement(exam['exam_type'])
    
    # Create duty allocations and update faculty duties
    for faculty_id in faculty_ids:
        # Create duty allocation
        conn.execute("""
            INSERT INTO duty_allocations (exam_id, date, session, faculty_id)
            VALUES (?, ?, ?, ?)
        """, (exam_id, exam['date'], exam['session'], faculty_id))
        
        # Update faculty duties
        conn.execute("""
            UPDATE faculty 
            SET remaining_duties = remaining_duties - ? 
            WHERE faculty_id = ? AND remaining_duties >= ?
        """, (duty_requirement, faculty_id, duty_requirement))
        
        # Record faculty duty assignment
        conn.execute("""
            INSERT INTO faculty_duties (faculty_id, exam_id, duties_assigned)
            VALUES (?, ?, ?)
        """, (faculty_id, exam_id, duty_requirement))
    
    conn.commit()
    conn.close()
    
    flash("Invigilators assigned successfully!", "success")
    return redirect(url_for("schedule"))

@app.route("/schedule")
@login_required
def schedule():
    conn = get_db_connection()
    schedule_data = conn.execute("""
        SELECT e.exam_id, e.date, e.session, e.exam_type, e.course_code, e.course_name,
               f.faculty_id, f.name as faculty_name, f.designation, f.department,
               fd.duties_assigned
        FROM duty_allocations da
        JOIN faculty f ON da.faculty_id = f.faculty_id
        JOIN exams e ON da.exam_id = e.exam_id
        LEFT JOIN faculty_duties fd ON f.faculty_id = fd.faculty_id AND e.exam_id = fd.exam_id
        ORDER BY e.date, e.session, f.department
    """).fetchall()
    conn.close()
    
    return render_template("schedule.html", schedule=schedule_data)

@app.route("/upload_faculty", methods=["POST"])
@login_required
def upload_faculty():
    if 'file' not in request.files:
        flash("No file uploaded", "error")
        return redirect(url_for("faculty"))
    
    file = request.files['file']
    if file and file.filename.endswith('.csv'):
        stream = file.stream.read().decode("UTF8")
        csv_data = csv.reader(stream.splitlines())
        
        conn = get_db_connection()
        next(csv_data)  # Skip header if exists
        for row in csv_data:
            if len(row) >= 3:
                name, designation, department = row[0], row[1], row[2]
                total_duties = get_designation_duties(designation)
                conn.execute("""
                    INSERT OR IGNORE INTO faculty (name, designation, department, total_duties, remaining_duties) 
                    VALUES (?, ?, ?, ?, ?)
                """, (name, designation, department, total_duties, total_duties))
        conn.commit()
        conn.close()
        
        flash("Faculty data uploaded successfully!", "success")
    else:
        flash("Invalid file format. Please upload a CSV file.", "error")
    
    return redirect(url_for("faculty"))

@app.route("/reports")
@login_required
def reports():
    conn = get_db_connection()
    
    # Faculty workload report
    faculty_workload = conn.execute("""
        SELECT f.faculty_id, f.name, f.designation, f.department,
               f.total_duties, f.remaining_duties,
               (f.total_duties - f.remaining_duties) as duties_completed,
               COUNT(DISTINCT da.exam_id) as exams_assigned
        FROM faculty f
        LEFT JOIN duty_allocations da ON f.faculty_id = da.faculty_id
        GROUP BY f.faculty_id
        ORDER BY duties_completed DESC
    """).fetchall()
    
    # Exam assignments report
    exam_assignments = conn.execute("""
        SELECT e.exam_type, e.date, e.session, e.course_code,
               COUNT(DISTINCT da.faculty_id) as faculty_assigned,
               e.invigilators_required
        FROM exams e
        LEFT JOIN duty_allocations da ON e.exam_id = da.exam_id
        GROUP BY e.exam_id
        ORDER BY e.date, e.session
    """).fetchall()
    
    conn.close()
    
    return render_template("reports.html", 
                         faculty_workload=faculty_workload,
                         exam_assignments=exam_assignments)

@app.route("/export_schedule")
@login_required
def export_schedule():
    conn = get_db_connection()
    schedule_data = conn.execute("""
        SELECT e.date, e.session, e.exam_type, e.course_code, e.course_name,
               f.name as faculty_name, f.designation, f.department,
               fd.duties_assigned
        FROM duty_allocations da
        JOIN faculty f ON da.faculty_id = f.faculty_id
        JOIN exams e ON da.exam_id = e.exam_id
        LEFT JOIN faculty_duties fd ON f.faculty_id = fd.faculty_id AND e.exam_id = fd.exam_id
        ORDER BY e.date, e.session, f.department
    """).fetchall()
    
    conn.close()
    
    def generate():
        data = []
        data.append(['Date', 'Session', 'Exam Type', 'Course Code', 'Course Name', 
                    'Faculty', 'Designation', 'Department', 'Duties Assigned'])
        
        for row in schedule_data:
            data.append([
                row['date'], row['session'], row['exam_type'], row['course_code'],
                row['course_name'], row['faculty_name'], row['designation'],
                row['department'], row['duties_assigned'] or 1
            ])
        
        import io
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerows(data)
        output.seek(0)
        
        yield output.getvalue()
    
    return Response(
        generate(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=invigilation_schedule.csv"}
    )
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

if __name__ == "__main__":
    app.run(debug=True, host='0.0.0.0', port=5000)