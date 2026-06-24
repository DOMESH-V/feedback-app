"""
Run this script once to create the admin user:
    python create_admin.py
"""
import database as db

def setup():
    # Create admin
    try:
        db.create_user('Admin', 'admin@school.com', 'admin123', 'admin')
        print("✅ Admin created → email: admin@school.com | password: admin123")
    except Exception as e:
        print(f"Admin may already exist: {e}")

if __name__ == '__main__':
    setup()
