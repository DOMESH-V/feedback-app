# 📚 Student Feedback System

A full-stack web application for collecting and analyzing student feedback on teachers.

**Tech Stack:** Python (Flask) · HTML · CSS · JavaScript · MySQL · Chart.js

---

## 🚀 Setup Instructions

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Setup MySQL Database
```bash
# Login to MySQL and run the schema
mysql -u root -p < schema.sql
```

### 3. Configure Database Connection
Edit `database.py` and update:
```python
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "YOUR_PASSWORD",  # ← Change this
    "database": "feedback_system"
}
```

### 4. Create Admin User
```bash
python create_admin.py
```
This creates: `admin@school.com` / `admin123`

### 5. Run the App
```bash
python app.py
```
Visit: http://localhost:5000

---

## 👥 Roles

| Role    | Access |
|---------|--------|
| Admin   | Manage users, courses, assignments. View all analytics. |
| Teacher | View their own course feedback and student comments only. |
| Student | Submit 7-category feedback for teachers of enrolled courses. |

## 📊 Feedback Categories
1. Punctuality
2. Subject Knowledge
3. Teaching Clarity
4. Student Engagement
5. Approachability
6. Assignment & Assessment Quality
7. Overall Satisfaction

## 📁 Project Structure
```
student-feedback-system/
├── app.py              # Flask routes
├── database.py         # MySQL queries
├── schema.sql          # Database setup
├── create_admin.py     # Admin seed script
├── requirements.txt
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── student/        # dashboard, give_feedback, my_feedbacks
│   ├── teacher/        # dashboard, course_report
│   └── admin/          # dashboard, users, courses, assign, analytics
└── static/
    ├── css/style.css
    └── js/charts.js
```
