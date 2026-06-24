from flask import Flask, render_template, request, redirect, session, url_for, jsonify, flash
from werkzeug.security import check_password_hash
from functools import wraps
import database as db

app = Flask(__name__)
app.secret_key = "your-secret-key-change-this"

# ─── Decorators ───────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def role_required(role):
    def wrapper(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if session.get('role') != role:
                return redirect(url_for('login'))
            return f(*args, **kwargs)
        return decorated
    return wrapper

# ─── Auth ─────────────────────────────────────────────
@app.route('/', methods=['GET', 'POST'])
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for(f"{session['role']}_dashboard"))

    error = None
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = db.get_user_by_email(email)

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['role'] = user['role']
            return redirect(url_for(f"{user['role']}_dashboard"))
        else:
            error = "Invalid email or password."

    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ─── Student ──────────────────────────────────────────
@app.route('/student/dashboard')
@login_required
@role_required('student')
def student_dashboard():
    courses = db.get_student_courses(session['user_id'])
    for c in courses:
        c['submitted'] = db.has_submitted_feedback(
            session['user_id'], c['teacher_id'], c['course_id']
        )
    return render_template('student/dashboard.html', courses=courses)

@app.route('/student/feedback/<int:teacher_id>/<int:course_id>', methods=['GET', 'POST'])
@login_required
@role_required('student')
def give_feedback(teacher_id, course_id):
    if db.has_submitted_feedback(session['user_id'], teacher_id, course_id):
        flash('You have already submitted feedback for this teacher.', 'warning')
        return redirect(url_for('student_dashboard'))

    categories = db.get_all_categories()
    teacher = db.get_user_by_id(teacher_id)
    course = db.fetch_one("SELECT * FROM courses WHERE id=%s", (course_id,))

    if request.method == 'POST':
        comment = request.form.get('comment', '')
        ratings = {}
        for cat in categories:
            val = request.form.get(f"rating_{cat['id']}")
            if val:
                ratings[cat['id']] = int(val)

        if len(ratings) != len(categories):
            flash('Please rate all categories.', 'error')
        else:
            db.submit_feedback(session['user_id'], teacher_id, course_id, comment, ratings)
            flash('Feedback submitted successfully!', 'success')
            return redirect(url_for('student_dashboard'))

    return render_template('student/give_feedback.html',
                           categories=categories, teacher=teacher, course=course)

@app.route('/student/my-feedbacks')
@login_required
@role_required('student')
def my_feedbacks():
    feedbacks = db.get_student_feedbacks(session['user_id'])
    return render_template('student/my_feedbacks.html', feedbacks=feedbacks)

# ─── Teacher ──────────────────────────────────────────
@app.route('/teacher/dashboard')
@login_required
@role_required('teacher')
def teacher_dashboard():
    courses = db.get_teacher_courses(session['user_id'])
    return render_template('teacher/dashboard.html', courses=courses)

@app.route('/teacher/report/<int:course_id>')
@login_required
@role_required('teacher')
def teacher_report(course_id):
    categories, comments, overall = db.get_course_report(session['user_id'], course_id)
    course = db.fetch_one("SELECT * FROM courses WHERE id=%s", (course_id,))
    return render_template('teacher/course_report.html',
                           categories=categories, comments=comments,
                           overall=overall, course=course)

# ─── Admin ────────────────────────────────────────────
@app.route('/admin/dashboard')
@login_required
@role_required('admin')
def admin_dashboard():
    stats = db.get_admin_stats()
    top_teachers = db.get_teacher_overall_avgs()[:5]
    return render_template('admin/dashboard.html', stats=stats, top_teachers=top_teachers)

@app.route('/admin/users', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def admin_users():
    if request.method == 'POST':
        db.create_user(
            request.form['name'],
            request.form['email'],
            request.form['password'],
            request.form['role']
        )
        flash('User created successfully!', 'success')
        return redirect(url_for('admin_users'))

    users = db.get_all_users()
    return render_template('admin/manage_users.html', users=users)

@app.route('/admin/users/delete/<int:user_id>', methods=['POST'])
@login_required
@role_required('admin')
def delete_user(user_id):
    db.delete_user(user_id)
    flash('User deleted.', 'success')
    return redirect(url_for('admin_users'))

@app.route('/admin/courses', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def admin_courses():
    if request.method == 'POST':
        db.create_course(request.form['name'], session['user_id'])
        flash('Course created!', 'success')
        return redirect(url_for('admin_courses'))

    courses = db.get_all_courses()
    return render_template('admin/manage_courses.html', courses=courses)

@app.route('/admin/courses/delete/<int:course_id>', methods=['POST'])
@login_required
@role_required('admin')
def delete_course(course_id):
    db.delete_course(course_id)
    flash('Course deleted.', 'success')
    return redirect(url_for('admin_courses'))

@app.route('/admin/assign', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def admin_assign():
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'assign_teacher':
            db.assign_teacher_to_course(request.form['teacher_id'], request.form['course_id'])
            flash('Teacher assigned!', 'success')
        elif action == 'enroll_student':
            student_ids = request.form.getlist('student_ids')  # gets all checked boxes
            course_id = request.form['course_id']
            count = 0
            for student_id in student_ids:
                db.enroll_student(student_id, course_id)
                count += 1
            flash(f'{count} student(s) enrolled successfully!', 'success')
        return redirect(url_for('admin_assign'))

    teachers = db.get_users_by_role('teacher')
    students = db.get_users_by_role('student')
    courses = db.get_all_courses()
    assignments = db.get_assignments()
    enrollments = db.get_enrollments()
    return render_template('admin/assign.html',
                           teachers=teachers, students=students,
                           courses=courses, assignments=assignments,
                           enrollments=enrollments)

@app.route('/admin/analytics')
@login_required
@role_required('admin')
def admin_analytics():
    return render_template('admin/analytics.html')

@app.route('/admin/analytics/data')
@login_required
@role_required('admin')
def analytics_data():
    teacher_avgs = db.get_teacher_overall_avgs()
    category_avgs = db.get_teacher_category_avgs()
    over_time = db.get_feedback_over_time()
    distribution = db.get_rating_distribution()
    categories = db.get_all_categories()

    # Build radar data per teacher
    teachers_map = {}
    for row in category_avgs:
        t = row['teacher_name']
        if t not in teachers_map:
            teachers_map[t] = {}
        teachers_map[t][row['category_name']] = float(row['avg_rating'] or 0)

    return jsonify({
        'teacher_avgs': [{'name': r['teacher_name'], 'avg': float(r['avg_rating'] or 0),
                          'count': r['feedback_count']} for r in teacher_avgs],
        'radar': {
            'teachers': list(teachers_map.keys()),
            'categories': [c['category_name'] for c in categories],
            'data': teachers_map
        },
        'over_time': [{'date': str(r['date']), 'count': r['count']} for r in over_time],
        'distribution': [{'rating': r['rating'], 'count': r['count']} for r in distribution]
    })

if __name__ == '__main__':
    app.run(debug=True)
