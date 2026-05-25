import os
from flask import Blueprint, render_template, session, redirect, url_for, request, flash, jsonify
from app.models import User, Quiz, Attempt, Question, Option, Notice, AttendanceSession, AttendanceRecord, AttemptAnswer, Assignment, Submission, Message
from app import db
from datetime import datetime
from app.utils.security import login_required
from app.utils.logic import fisher_yates_shuffle
from werkzeug.utils import secure_filename

bp = Blueprint('student', __name__)

@bp.route('/dashboard')
@login_required(roles=['student'])
def dashboard():
    student = User.query.get(session['user_id'])
    
    # Matching quizzes: their standard AND (their division OR BOTH)
    quizzes = Quiz.query.filter(
        Quiz.standard == student.standard,
        Quiz.division.in_([student.division, 'BOTH'])
    ).all()
    
    # Get previous attempts
    attempts = Attempt.query.filter_by(user_id=student.id).all()
    attempted_quiz_ids = [a.quiz_id for a in attempts]
    
    return render_template('student/dashboard.html', quizzes=quizzes, attempted_quiz_ids=attempted_quiz_ids, student=student)

@bp.route('/quiz/<int:quiz_id>/attempt')
@login_required(roles=['student'])
def attempt_quiz(quiz_id):
    student = User.query.get(session['user_id'])
    quiz = Quiz.query.get_or_404(quiz_id)
    
    # Check eligibility
    if quiz.standard != student.standard or quiz.division not in [student.division, 'BOTH']:
        flash('You are not eligible for this quiz.', 'error')
        return redirect(url_for('student.dashboard'))
        
    # Check if already attempted
    existing_attempt = Attempt.query.filter_by(user_id=student.id, quiz_id=quiz_id).first()
    if existing_attempt:
        flash('You have already attempted this quiz.', 'error')
        return redirect(url_for('student.dashboard'))
        
    # Fisher-Yates shuffle Implementation for Questions
    questions = fisher_yates_shuffle(quiz.questions)
    
    # Shuffle options for each question
    shuffled_qs = []
    for q in questions:
        shuffled_options = fisher_yates_shuffle(q.options)
        shuffled_qs.append({'question': q, 'options': shuffled_options})
        
    return render_template('student/attempt_quiz.html', quiz=quiz, questions=shuffled_qs)

@bp.route('/quiz/<int:quiz_id>/submit', methods=['POST'])
@login_required(roles=['student'])
def submit_quiz(quiz_id):
    student = User.query.get(session['user_id'])
    quiz = Quiz.query.get_or_404(quiz_id)
    
    existing_attempt = Attempt.query.filter_by(user_id=student.id, quiz_id=quiz_id).first()
    if existing_attempt:
        flash('Already submitted.', 'error')
        return redirect(url_for('student.dashboard'))
        
    score = 0
    attempt_answers = []
    for question in quiz.questions:
        selected_option_id = request.form.get(f'question_{question.id}')
        if selected_option_id:
            option_id = int(selected_option_id)
            option = Option.query.get(option_id)
            if option and option.is_correct:
                score += 1
            attempt_answers.append(AttemptAnswer(question_id=question.id, selected_option_id=option_id))
        else:
            attempt_answers.append(AttemptAnswer(question_id=question.id, selected_option_id=None))
                
    attempt = Attempt(user_id=student.id, quiz_id=quiz.id, score=score, submitted_at=datetime.utcnow())
    db.session.add(attempt)
    db.session.flush() # Get attempt.id
    
    for ans in attempt_answers:
        ans.attempt_id = attempt.id
        db.session.add(ans)

    db.session.commit()
    
    return redirect(url_for('student.result', quiz_id=quiz.id))

@bp.route('/quiz/<int:quiz_id>/result')
@login_required(roles=['student'])
def result(quiz_id):
    student = User.query.get(session['user_id'])
    quiz = Quiz.query.get_or_404(quiz_id)
    attempt = Attempt.query.filter_by(user_id=student.id, quiz_id=quiz.id).first_or_404()
    
    return render_template('student/result.html', quiz=quiz, attempt=attempt)

@bp.route('/leaderboard')
@login_required(roles=['student'])
def leaderboard():
    student = User.query.get(session['user_id'])
    
    # Get all attempts from students in same standard and division
    attempts = db.session.query(Attempt, User).join(User).filter(
        User.role == 'student',
        User.standard == student.standard,
        User.division == student.division
    ).all()
    
    # Organize by quiz
    quizzes_data = {}
    for attempt, user in attempts:
        quiz = Quiz.query.get(attempt.quiz_id)
        if quiz.id not in quizzes_data:
            quizzes_data[quiz.id] = {'quiz': quiz, 'entries': []}
        quizzes_data[quiz.id]['entries'].append({'user': user, 'score': attempt.score})
        
    for q_id in quizzes_data:
        quizzes_data[q_id]['entries'] = sorted(quizzes_data[q_id]['entries'], key=lambda x: x['score'], reverse=True)
        
    return render_template('student/leaderboard.html', quizzes_data=quizzes_data)

@bp.route('/notices')
@login_required(roles=['student'])
def notices():
    student = User.query.get(session['user_id'])
    # Show notice if:
    #   standard is blank (all) OR matches student's standard
    #   AND division is blank / 'BOTH' OR matches student's division
    all_notices = Notice.query.order_by(Notice.created_at.desc()).all()
    visible = []
    for n in all_notices:
        std_match = (n.standard == '' or n.standard == student.standard)
        div_match = (n.division == '' or n.division == 'BOTH' or n.division == student.division)
        if std_match and div_match:
            visible.append(n)
    return render_template('student/notices.html', notices=visible)

@bp.route('/attendance')
@login_required(roles=['student'])
def attendance():
    student_id = session['user_id']
    records = (AttendanceRecord.query
               .filter_by(student_id=student_id)
               .join(AttendanceSession)
               .order_by(AttendanceSession.date.desc())
               .all())
    
    total_sessions = len(records)
    present_count = sum(1 for r in records if r.status == 'present')
    percentage = (present_count / total_sessions * 100) if total_sessions > 0 else 0
    
    return render_template('student/attendance.html',
                           records=records,
                           total_sessions=total_sessions,
                           present_count=present_count,
                           percentage=round(percentage, 2))


# ─── Assignments ──────────────────────────────────────────────────────────────
ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg', 'doc', 'docx'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@bp.route('/assignments')
@login_required(roles=['student'])
def view_assignments():
    student = User.query.get(session['user_id'])
    
    # Get all assignments targeting this student's class
    assignments = Assignment.query.filter(
        Assignment.standard == student.standard,
        Assignment.division.in_([student.division, 'BOTH'])
    ).order_by(Assignment.deadline.desc()).all()
    
    # Map assignment submission status
    assignment_list = []
    for ass in assignments:
        sub = Submission.query.filter_by(assignment_id=ass.id, student_id=student.id).first()
        is_past_deadline = datetime.utcnow() > ass.deadline
        assignment_list.append({
            'assignment': ass,
            'submission': sub,
            'is_past_deadline': is_past_deadline
        })
        
    return render_template('student/assignments.html', assignments=assignment_list)

@bp.route('/assignment/<int:assignment_id>/submit', methods=['GET', 'POST'])
@login_required(roles=['student'])
def submit_assignment(assignment_id):
    student = User.query.get(session['user_id'])
    assignment = Assignment.query.get_or_404(assignment_id)
    
    # Check if student is eligible
    if assignment.standard != student.standard or assignment.division not in [student.division, 'BOTH']:
        flash('You are not eligible to submit this assignment.', 'error')
        return redirect(url_for('student.view_assignments'))
        
    # Check if already submitted
    existing_sub = Submission.query.filter_by(assignment_id=assignment_id, student_id=student.id).first()
    if existing_sub:
        flash('You have already submitted this assignment.', 'error')
        return redirect(url_for('student.view_assignments'))
        
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file selected.', 'error')
            return redirect(request.url)
        file = request.files['file']
        if file.filename == '':
            flash('No file selected.', 'error')
            return redirect(request.url)
            
        if file and allowed_file(file.filename):
            orig_filename = secure_filename(file.filename)
            timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S')
            filename = f"stu_{student.id}_ass_{assignment.id}_{timestamp}_{orig_filename}"
            
            # Ensure static/uploads/submissions path exists
            upload_dir = os.path.join(os.path.abspath(os.path.dirname(__file__)), '../static/uploads/submissions')
            os.makedirs(upload_dir, exist_ok=True)
            
            file_path = os.path.join(upload_dir, filename)
            file.save(file_path)
            
            # Save submission to DB
            is_late = datetime.utcnow() > assignment.deadline
            sub = Submission(
                assignment_id=assignment.id,
                student_id=student.id,
                file_path=f"uploads/submissions/{filename}",
                file_name=orig_filename,
                submitted_at=datetime.utcnow(),
                is_late=is_late
            )
            db.session.add(sub)
            db.session.commit()
            
            flash('Assignment submitted successfully!', 'success')
            return redirect(url_for('student.view_assignments'))
        else:
            flash('Invalid file format. Allowed formats: pdf, png, jpg, jpeg, doc, docx.', 'error')
            return redirect(request.url)
            
    return render_template('student/submit_assignment.html', assignment=assignment)


# ─── Chat ─────────────────────────────────────────────────────────────────────

@bp.route('/chat')
@login_required(roles=['student'])
def chat():
    student = User.query.get(session['user_id'])
    # Get all teachers
    teachers = User.query.filter_by(role='teacher').all()
    return render_template('student/chat.html', teachers=teachers, current_user=student)

@bp.route('/chat/history/<int:teacher_id>')
@login_required(roles=['student'])
def chat_history(teacher_id):
    student_id = session['user_id']
    messages = Message.query.filter(
        ((Message.sender_id == student_id) & (Message.recipient_id == teacher_id)) |
        ((Message.sender_id == teacher_id) & (Message.recipient_id == student_id))
    ).order_by(Message.timestamp.asc()).all()
    
    msgs_data = []
    for m in messages:
        msgs_data.append({
            'id': m.id,
            'sender_id': m.sender_id,
            'recipient_id': m.recipient_id,
            'content': m.content,
            'timestamp': m.timestamp.strftime('%I:%M %p')
        })
    return jsonify(msgs_data)


# ─── Calendar ─────────────────────────────────────────────────────────────────

@bp.route('/calendar')
@login_required(roles=['student'])
def calendar():
    student = User.query.get(session['user_id'])
    
    # 1. Fetch Quizzes targeting student (upcoming or recently completed)
    quizzes = Quiz.query.filter(
        Quiz.standard == student.standard,
        Quiz.division.in_([student.division, 'BOTH'])
    ).all()
    
    # 2. Fetch Assignments targeting student
    assignments = Assignment.query.filter(
        Assignment.standard == student.standard,
        Assignment.division.in_([student.division, 'BOTH'])
    ).all()
    
    # 3. Fetch Notices targeting student
    all_notices = Notice.query.all()
    notices = []
    for n in all_notices:
        std_match = (n.standard == '' or n.standard == student.standard)
        div_match = (n.division == '' or n.division == 'BOTH' or n.division == student.division)
        if std_match and div_match:
            notices.append(n)
            
    # 4. Fetch Attendance Sessions for class
    attendance_records = AttendanceRecord.query.filter_by(student_id=student.id).all()
    
    # Compile events array
    events = []
    
    # Add Quizzes to events
    for q in quizzes:
        if q.deadline:
            events.append({
                'title': f"📝 Quiz Due: {q.title}",
                'date': q.deadline.strftime('%Y-%m-%d'),
                'type': 'quiz',
                'color': '#4a90e2',
                'description': f"Category: {q.category} | Duration: {q.duration} min"
            })
            
    # Add Assignments to events
    for a in assignments:
        events.append({
            'title': f"📂 Assignment Due: {a.title}",
            'date': a.deadline.strftime('%Y-%m-%d'),
            'type': 'assignment',
            'color': '#f39c12',
            'description': f"Max Marks: {a.max_marks}"
        })
        
    # Add Notices to events
    for n in notices:
        events.append({
            'title': f"📢 Notice: {n.title}",
            'date': n.created_at.strftime('%Y-%m-%d'),
            'type': 'notice',
            'color': '#2ecc71',
            'description': n.message[:100] + '...' if len(n.message) > 100 else n.message
        })
        
    # Add Attendance records to events
    for r in attendance_records:
        session_info = r.session
        events.append({
            'title': f"📅 Attendance: {r.status.upper()}",
            'date': session_info.date.strftime('%Y-%m-%d'),
            'type': 'attendance',
            'color': '#e74c3c' if r.status == 'absent' else '#1abc9c',
            'description': f"Taken by {session_info.teacher.name}"
        })
        
    return render_template('student/calendar.html', events_json=events)
