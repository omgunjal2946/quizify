from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.models import User
from app import db
from app.utils.security import hash_password, check_password

bp = Blueprint('auth', __name__)

@bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.query.filter_by(email=email).first()
        if user and check_password(password, user.password):
            session['user_id'] = user.id
            session['user_role'] = user.role
            
            if user.role == 'student':
                return redirect(url_for('student.dashboard'))
            elif user.role == 'teacher':
                return redirect(url_for('teacher.dashboard'))
            elif user.role == 'admin':
                return redirect(url_for('admin.dashboard'))
        else:
            flash('Invalid email or password', 'error')
            
    return render_template('auth/login.html')

@bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@bp.route('/register/student', methods=['GET', 'POST'])
def register_student():
    if request.method == 'POST':
        # Retrieve form data
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        roll_number = request.form.get('roll_number')
        standard = request.form.get('standard')
        division = request.form.get('division')
        security_question = request.form.get('security_question')
        security_answer = request.form.get('security_answer')
        
        if not all([name, email, password, confirm_password, roll_number, standard, division, security_question, security_answer]):
            flash('All student fields are required.', 'error')
            return redirect(url_for('auth.register_student'))
            

        if password != confirm_password:
            flash('Passwords do not match', 'error')
            return redirect(url_for('auth.register_student'))
            
        if User.query.filter_by(email=email).first():
            flash('Email already registered', 'error')
            return redirect(url_for('auth.register_student'))
            
        hashed_pw = hash_password(password)
        hashed_seq = hash_password(security_answer)
        
        new_user = User(
            name=name, email=email, password=hashed_pw, role='student',
            roll_number=roll_number, standard=standard, division=division,
            security_question=security_question, security_answer=hashed_seq
        )
        db.session.add(new_user)
        db.session.commit()
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('auth.login'))
        
    return render_template('auth/register_student.html')

@bp.route('/register/teacher', methods=['GET', 'POST'])
def register_teacher():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        security_question = request.form.get('security_question')
        security_answer = request.form.get('security_answer')
        
        if request.form.get('roll_number') or request.form.get('standard') or request.form.get('division'):
            flash('Teacher registration should not contain student-specific fields.', 'error')
            return redirect(url_for('auth.register_teacher'))
            
        if not all([name, email, password, confirm_password, security_question, security_answer]):
            flash('All fields are required for teacher registration.', 'error')
            return redirect(url_for('auth.register_teacher'))
            

        if password != confirm_password:
            flash('Passwords do not match', 'error')
            return redirect(url_for('auth.register_teacher'))
            
        if User.query.filter_by(email=email).first():
            flash('Email already registered', 'error')
            return redirect(url_for('auth.register_teacher'))
            
        hashed_pw = hash_password(password)
        hashed_seq = hash_password(security_answer)
        
        new_user = User(
            name=name, email=email, password=hashed_pw, role='teacher',
            security_question=security_question, security_answer=hashed_seq
        )
        db.session.add(new_user)
        db.session.commit()
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('auth.login'))
        
    return render_template('auth/register_teacher.html')
