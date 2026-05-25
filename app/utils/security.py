import bcrypt
from functools import wraps
from flask import session, redirect, url_for, flash
from app.models import User

def hash_password(password):
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def check_password(password, hashed):
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def login_required(roles=None):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please log in to access this page.', 'error')
                return redirect(url_for('auth.login'))
            
            user = User.query.get(session['user_id'])
            if not user or user.status != 'active':
                session.clear()
                flash('Account unavailable.', 'error')
                return redirect(url_for('auth.login'))
                
            if roles and user.role not in roles:
                flash('Unauthorized access.', 'error')
                if user.role == 'student':
                    return redirect(url_for('student.dashboard'))
                elif user.role == 'teacher':
                    return redirect(url_for('teacher.dashboard'))
                elif user.role == 'admin':
                    return redirect(url_for('admin.dashboard'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator
