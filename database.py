import mysql.connector
from werkzeug.security import generate_password_hash

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "Domesh@#2005",  # Change this
    "database": "feedback_system"
}

def get_connection():
    return mysql.connector.connect(**DB_CONFIG)

def fetch_all(query, params=()):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(query, params)
    result = cursor.fetchall()
    cursor.close()
    conn.close()
    return result

def fetch_one(query, params=()):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(query, params)
    result = cursor.fetchone()
    cursor.close()
    conn.close()
    return result

def execute_query(query, params=()):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(query, params)
    conn.commit()
    last_id = cursor.lastrowid
    cursor.close()
    conn.close()
    return last_id

# ─── Auth ────────────────────────────────────────────
def get_user_by_email(email):
    return fetch_one("SELECT * FROM users WHERE email = %s", (email,))

def get_user_by_id(user_id):
    return fetch_one("SELECT * FROM users WHERE id = %s", (user_id,))

# ─── Admin: Users ─────────────────────────────────────
def get_all_users():
    return fetch_all("SELECT * FROM users ORDER BY role, name")

def get_users_by_role(role):
    return fetch_all("SELECT * FROM users WHERE role = %s ORDER BY name", (role,))

def create_user(name, email, password, role):
    hashed = generate_password_hash(password)
    return execute_query(
        "INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, %s)",
        (name, email, hashed, role)
    )

def delete_user(user_id):
    execute_query("DELETE FROM users WHERE id = %s", (user_id,))

# ─── Admin: Courses ────────────────────────────────────
def get_all_courses():
    return fetch_all("""
        SELECT c.*, u.name AS creator_name
        FROM courses c
        LEFT JOIN users u ON c.created_by = u.id
        ORDER BY c.name
    """)

def create_course(name, created_by):
    return execute_query(
        "INSERT INTO courses (name, created_by) VALUES (%s, %s)",
        (name, created_by)
    )

def delete_course(course_id):
    execute_query("DELETE FROM courses WHERE id = %s", (course_id,))

# ─── Admin: Assign ─────────────────────────────────────
def assign_teacher_to_course(teacher_id, course_id):
    existing = fetch_one(
        "SELECT id FROM teacher_courses WHERE teacher_id=%s AND course_id=%s",
        (teacher_id, course_id)
    )
    if not existing:
        execute_query(
            "INSERT INTO teacher_courses (teacher_id, course_id) VALUES (%s, %s)",
            (teacher_id, course_id)
        )

def enroll_student(student_id, course_id):
    existing = fetch_one(
        "SELECT id FROM enrollments WHERE student_id=%s AND course_id=%s",
        (student_id, course_id)
    )
    if not existing:
        execute_query(
            "INSERT INTO enrollments (student_id, course_id) VALUES (%s, %s)",
            (student_id, course_id)
        )

def get_assignments():
    return fetch_all("""
        SELECT tc.id, c.name AS course_name, u.name AS teacher_name,
               tc.teacher_id, tc.course_id
        FROM teacher_courses tc
        JOIN courses c ON tc.course_id = c.id
        JOIN users u ON tc.teacher_id = u.id
        ORDER BY c.name
    """)

def get_enrollments():
    return fetch_all("""
        SELECT e.id, c.name AS course_name, u.name AS student_name,
               e.student_id, e.course_id
        FROM enrollments e
        JOIN courses c ON e.course_id = c.id
        JOIN users u ON e.student_id = u.id
        ORDER BY c.name
    """)

# ─── Student ──────────────────────────────────────────
def get_student_courses(student_id):
    return fetch_all("""
        SELECT c.id AS course_id, c.name AS course_name,
               u.id AS teacher_id, u.name AS teacher_name
        FROM enrollments e
        JOIN courses c ON e.course_id = c.id
        JOIN teacher_courses tc ON tc.course_id = c.id
        JOIN users u ON tc.teacher_id = u.id
        WHERE e.student_id = %s
        ORDER BY c.name
    """, (student_id,))

def has_submitted_feedback(student_id, teacher_id, course_id):
    result = fetch_one("""
        SELECT id FROM feedback_sessions
        WHERE student_id=%s AND teacher_id=%s AND course_id=%s
    """, (student_id, teacher_id, course_id))
    return result is not None

def submit_feedback(student_id, teacher_id, course_id, comment, ratings):
    # ratings = dict {category_id: rating}
    session_id = execute_query("""
        INSERT INTO feedback_sessions (student_id, teacher_id, course_id, comment)
        VALUES (%s, %s, %s, %s)
    """, (student_id, teacher_id, course_id, comment))

    for cat_id, rating in ratings.items():
        execute_query("""
            INSERT INTO feedback_ratings (session_id, category_id, rating)
            VALUES (%s, %s, %s)
        """, (session_id, cat_id, rating))

def get_student_feedbacks(student_id):
    sessions = fetch_all("""
        SELECT fs.id, fs.comment, fs.submitted_at,
               u.name AS teacher_name, c.name AS course_name
        FROM feedback_sessions fs
        JOIN users u ON fs.teacher_id = u.id
        JOIN courses c ON fs.course_id = c.id
        WHERE fs.student_id = %s
        ORDER BY fs.submitted_at DESC
    """, (student_id,))

    for s in sessions:
        s['ratings'] = fetch_all("""
            SELECT fc.category_name, fr.rating
            FROM feedback_ratings fr
            JOIN feedback_categories fc ON fr.category_id = fc.id
            WHERE fr.session_id = %s
            ORDER BY fc.id
        """, (s['id'],))
    return sessions

# ─── Teacher ──────────────────────────────────────────
def get_teacher_courses(teacher_id):
    return fetch_all("""
        SELECT c.id, c.name,
               ROUND(AVG(fr.rating), 1) AS avg_rating,
               COUNT(DISTINCT fs.id) AS feedback_count
        FROM teacher_courses tc
        JOIN courses c ON tc.course_id = c.id
        LEFT JOIN feedback_sessions fs ON fs.course_id = c.id AND fs.teacher_id = tc.teacher_id
        LEFT JOIN feedback_ratings fr ON fr.session_id = fs.id
        WHERE tc.teacher_id = %s
        GROUP BY c.id, c.name
    """, (teacher_id,))

def get_course_report(teacher_id, course_id):
    categories = fetch_all("""
        SELECT fc.category_name,
               ROUND(AVG(fr.rating), 2) AS avg_rating,
               COUNT(fr.id) AS count
        FROM feedback_categories fc
        LEFT JOIN feedback_ratings fr ON fr.category_id = fc.id
        LEFT JOIN feedback_sessions fs ON fr.session_id = fs.id
            AND fs.teacher_id = %s AND fs.course_id = %s
        GROUP BY fc.id, fc.category_name
        ORDER BY fc.id
    """, (teacher_id, course_id))

    comments = fetch_all("""
        SELECT fs.comment, fs.submitted_at
        FROM feedback_sessions fs
        WHERE fs.teacher_id = %s AND fs.course_id = %s
          AND fs.comment IS NOT NULL AND fs.comment != ''
        ORDER BY fs.submitted_at DESC
    """, (teacher_id, course_id))

    overall = fetch_one("""
        SELECT ROUND(AVG(fr.rating), 2) AS overall_avg,
               COUNT(DISTINCT fs.id) AS total_students
        FROM feedback_sessions fs
        JOIN feedback_ratings fr ON fr.session_id = fs.id
        WHERE fs.teacher_id = %s AND fs.course_id = %s
    """, (teacher_id, course_id))

    return categories, comments, overall

# ─── Admin Analytics ──────────────────────────────────
def get_all_categories():
    return fetch_all("SELECT * FROM feedback_categories ORDER BY id")

def get_admin_stats():
    return {
        'students': fetch_one("SELECT COUNT(*) AS c FROM users WHERE role='student'")['c'],
        'teachers': fetch_one("SELECT COUNT(*) AS c FROM users WHERE role='teacher'")['c'],
        'courses':  fetch_one("SELECT COUNT(*) AS c FROM courses")['c'],
        'feedbacks':fetch_one("SELECT COUNT(*) AS c FROM feedback_sessions")['c'],
    }

def get_teacher_overall_avgs():
    return fetch_all("""
        SELECT u.name AS teacher_name,
               ROUND(AVG(fr.rating), 2) AS avg_rating,
               COUNT(DISTINCT fs.id) AS feedback_count
        FROM users u
        JOIN feedback_sessions fs ON fs.teacher_id = u.id
        JOIN feedback_ratings fr ON fr.session_id = fs.id
        WHERE u.role = 'teacher'
        GROUP BY u.id, u.name
        ORDER BY avg_rating DESC
    """)

def get_teacher_category_avgs():
    return fetch_all("""
        SELECT u.name AS teacher_name, fc.category_name,
               ROUND(AVG(fr.rating), 2) AS avg_rating
        FROM users u
        JOIN feedback_sessions fs ON fs.teacher_id = u.id
        JOIN feedback_ratings fr ON fr.session_id = fs.id
        JOIN feedback_categories fc ON fr.category_id = fc.id
        WHERE u.role = 'teacher'
        GROUP BY u.id, u.name, fc.id, fc.category_name
        ORDER BY u.name, fc.id
    """)

def get_feedback_over_time():
    return fetch_all("""
        SELECT DATE(submitted_at) AS date, COUNT(*) AS count
        FROM feedback_sessions
        GROUP BY DATE(submitted_at)
        ORDER BY date
    """)

def get_rating_distribution():
    return fetch_all("""
        SELECT rating, COUNT(*) AS count
        FROM feedback_ratings
        GROUP BY rating
        ORDER BY rating
    """)
