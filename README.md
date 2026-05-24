# Faculty Invigilation System

A web-based application built with Flask for managing and scheduling faculty invigilation duties for examinations.

## Features
- **Faculty Management:** Add, update, and track available faculty and their invigilation duties.
- **Exam Halls Management:** Maintain a list of available exam halls and their capacities.
- **Exam Scheduling:** Schedule exams (Mid Term, End Sem, etc.) and specify required resources.
- **Invigilation Assignments:** Assign faculty to exams based on their availability, remaining duties, and designation requirements.
- **Reporting:** Generate and view detailed reports of faculty workloads and exam assignments.
- **Export Functionality:** Download scheduling data in CSV format.
- **Authentication:** Secure login system for administrators.

## Technologies Used
- Python 3.x
- Flask (Web Framework)
- SQLite3 (Database)
- HTML/CSS (Templates)

## Setup Instructions

1. **Create a Virtual Environment** (optional but recommended)
   ```bash
   python -m venv .venv
   # On Windows:
   .venv\Scripts\activate
   # On macOS/Linux:
   source .venv/bin/activate
   ```

2. **Install Dependencies**
   Ensure Flask is installed:
   ```bash
   pip install Flask
   ```

3. **Initialize and Run the Application**
   The application will automatically initialize the database `seating.db` on startup and create a default admin user.
   ```bash
   python app.py
   ```

4. **Access the Application**
   Open a web browser and navigate to `http://localhost:5000`

   **Default Admin Credentials:**
   - Username: `admin`
   - Password: `admin123`

## Directory Structure
- `app.py`: Main application logic and routing.
- `init_db.py`: Database initialization script.
- `debug.py`: Debugging utilities.
- `templates/`: HTML templates for the frontend.
- `.venv/`: Virtual environment directory (ignored by git).
