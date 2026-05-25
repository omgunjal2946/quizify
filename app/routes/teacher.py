import os
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from app.models import User, Quiz, Question, Option, Attempt, Notice, AttendanceSession, AttendanceRecord, Assignment, Submission, Message
from app import db
from app.utils.security import login_required
from werkzeug.utils import secure_filename

bp = Blueprint('teacher', __name__)

@bp.route('/dashboard')
@login_required(roles=['teacher'])
def dashboard():
    teacher_id = session['user_id']
    quizzes = Quiz.query.filter_by(created_by=teacher_id).all()
    return render_template('teacher/dashboard.html', quizzes=quizzes)

@bp.route('/quiz/create', methods=['GET', 'POST'])
@login_required(roles=['teacher'])
def create_quiz():
    if request.method == 'POST':
        title = request.form.get('title')
        category = request.form.get('category')
        duration = request.form.get('duration', type=int)
        standard = request.form.get('standard')
        division = request.form.get('division')
        deadline_str = request.form.get('deadline')
        deadline = datetime.strptime(deadline_str, '%Y-%m-%dT%H:%M') if deadline_str else None
        
        quiz = Quiz(
            title=title, category=category, duration=duration,
            created_by=session['user_id'], standard=standard, division=division,
            deadline=deadline
        )
        db.session.add(quiz)
        db.session.flush() # get quiz.id
        
        # Process questions
        q_index = 1
        while f'q{q_index}_text' in request.form:
            q_text = request.form.get(f'q{q_index}_text')
            question = Question(quiz_id=quiz.id, question_text=q_text)
            db.session.add(question)
            db.session.flush()
            
            # Identify correct option (radio button value)
            correct_opt = request.form.get(f'q{q_index}_correct')
            
            # Process up to 4 options
            for opt_idx in range(1, 5):
                opt_text = request.form.get(f'q{q_index}_opt{opt_idx}')
                if opt_text:
                    is_correct = (str(opt_idx) == correct_opt)
                    option = Option(question_id=question.id, option_text=opt_text, is_correct=is_correct)
                    db.session.add(option)
            
            q_index += 1
            
        db.session.commit()
        flash('Quiz created successfully.', 'success')
        return redirect(url_for('teacher.dashboard'))
        
    return render_template('teacher/create_quiz.html')

@bp.route('/quiz/edit/<int:quiz_id>', methods=['GET', 'POST'])
@login_required(roles=['teacher'])
def edit_quiz(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)
    if quiz.created_by != session['user_id']:
        flash('Unauthorized.', 'error')
        return redirect(url_for('teacher.dashboard'))

    if request.method == 'POST':
        quiz.title    = request.form.get('title')
        quiz.category = request.form.get('category')
        quiz.duration = request.form.get('duration', type=int)
        quiz.standard = request.form.get('standard')
        quiz.division = request.form.get('division')
        deadline_str = request.form.get('deadline')
        quiz.deadline = datetime.strptime(deadline_str, '%Y-%m-%dT%H:%M') if deadline_str else None

        # Remove old questions (cascade deletes options)
        for q in quiz.questions:
            db.session.delete(q)
        db.session.flush()

        # Re-create questions + options
        q_index = 1
        while f'q{q_index}_text' in request.form:
            q_text   = request.form.get(f'q{q_index}_text')
            question = Question(quiz_id=quiz.id, question_text=q_text)
            db.session.add(question)
            db.session.flush()

            correct_opt = request.form.get(f'q{q_index}_correct')
            for opt_idx in range(1, 5):
                opt_text = request.form.get(f'q{q_index}_opt{opt_idx}')
                if opt_text:
                    is_correct = (str(opt_idx) == correct_opt)
                    option = Option(question_id=question.id, option_text=opt_text, is_correct=is_correct)
                    db.session.add(option)
            q_index += 1

        db.session.commit()
        flash('Quiz updated successfully.', 'success')
        return redirect(url_for('teacher.dashboard'))

    return render_template('teacher/edit_quiz.html', quiz=quiz)

@bp.route('/quiz/delete/<int:quiz_id>', methods=['POST'])
@login_required(roles=['teacher'])
def delete_quiz(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)
    if quiz.created_by == session['user_id']:
        db.session.delete(quiz)
        db.session.commit()
        flash('Quiz deleted.', 'success')
    return redirect(url_for('teacher.dashboard'))

@bp.route('/students')
@login_required(roles=['teacher'])
def view_students():
    search = request.args.get('search', '')
    standard = request.args.get('standard', '')
    division = request.args.get('division', '')
    sort_by = request.args.get('sort_by', 'name')
    
    query = User.query.filter_by(role='student')
    
    if search:
        query = query.filter((User.name.ilike(f'%{search}%')) | (User.email.ilike(f'%{search}%')))
    if standard:
        query = query.filter_by(standard=standard)
    if division:
        query = query.filter_by(division=division)
        
    if sort_by == 'name':
        query = query.order_by(User.name.asc())
        
    students = query.all()
    
    # Augment with total score
    for student in students:
        attempts = Attempt.query.filter_by(user_id=student.id).all()
        student.total_score = sum(a.score for a in attempts)
        
    if sort_by == 'score':
        students = sorted(students, key=lambda x: getattr(x, 'total_score', 0), reverse=True)
        
    return render_template('teacher/view_students.html', students=students)

# ─── Notices ──────────────────────────────────────────────────────────────────

STANDARDS = ['FE', 'SE', 'TE', 'BE']
DIVISIONS  = ['A', 'B', 'BOTH']

@bp.route('/notices')
@login_required(roles=['teacher'])
def notices():
    teacher_id = session['user_id']
    all_notices = (Notice.query
                   .filter_by(created_by=teacher_id)
                   .order_by(Notice.created_at.desc())
                   .all())
    return render_template('teacher/notices.html',
                           notices=all_notices,
                           standards=STANDARDS, divisions=DIVISIONS)

@bp.route('/notices/create', methods=['POST'])
@login_required(roles=['teacher'])
def create_notice():
    notice = Notice(
        title=request.form.get('title'),
        message=request.form.get('message'),
        standard=request.form.get('standard', ''),
        division=request.form.get('division', ''),
        created_by=session['user_id']
    )
    db.session.add(notice)
    db.session.commit()
    flash('Notice posted successfully.', 'success')
    return redirect(url_for('teacher.notices'))

@bp.route('/notices/delete/<int:notice_id>', methods=['POST'])
@login_required(roles=['teacher'])
def delete_notice(notice_id):
    notice = Notice.query.get_or_404(notice_id)
    if notice.created_by == session['user_id']:
        db.session.delete(notice)
        db.session.commit()
        flash('Notice deleted.', 'success')
    return redirect(url_for('teacher.notices'))

# ─── Attendance ────────────────────────────────────────────────────────────

from datetime import date as date_type

@bp.route('/attendance')
@login_required(roles=['teacher'])
def attendance():
    sessions = (AttendanceSession.query
                .filter_by(teacher_id=session['user_id'])
                .order_by(AttendanceSession.date.desc())
                .all())
    # Compute totals for each session
    for s in sessions:
        s.total   = len(s.records)
        s.present = sum(1 for r in s.records if r.status == 'present')
    return render_template('teacher/attendance.html',
                           sessions=sessions,
                           standards=STANDARDS,
                           divisions=['A', 'B'],
                           today=date_type.today().isoformat())

@bp.route('/attendance/take', methods=['GET', 'POST'])
@login_required(roles=['teacher'])
def take_attendance():
    if request.method == 'POST':
        std   = request.form.get('standard')
        div   = request.form.get('division')
        att_date_str = request.form.get('date')
        from datetime import datetime as dt
        att_date = dt.strptime(att_date_str, '%Y-%m-%d').date()

        # Prevent duplicate session for same class + date
        existing = AttendanceSession.query.filter_by(
            teacher_id=session['user_id'], standard=std,
            division=div, date=att_date).first()
        if existing:
            flash('Attendance for this class and date already exists. You can edit it below.', 'error')
            return redirect(url_for('teacher.view_session', session_id=existing.id))

        att_session = AttendanceSession(
            teacher_id=session['user_id'],
            standard=std, division=div, date=att_date
        )
        db.session.add(att_session)
        db.session.flush()

        students = User.query.filter_by(role='student', standard=std, division=div).all()
        for stu in students:
            status = request.form.get(f'student_{stu.id}', 'absent')
            record = AttendanceRecord(session_id=att_session.id,
                                      student_id=stu.id, status=status)
            db.session.add(record)

        db.session.commit()
        flash('Attendance saved successfully.', 'success')
        return redirect(url_for('teacher.attendance'))

    # GET: load students for chosen standard + division
    std = request.args.get('standard', '')
    div = request.args.get('division', '')
    students = []
    if std and div:
        students = User.query.filter_by(role='student', standard=std, division=div).order_by(User.name).all()
    return render_template('teacher/take_attendance.html',
                           students=students, standards=STANDARDS,
                           divisions=['A', 'B'],
                           sel_standard=std, sel_division=div,
                           today=date_type.today().isoformat())

@bp.route('/attendance/session/<int:session_id>')
@login_required(roles=['teacher'])
def view_session(session_id):
    att_session = AttendanceSession.query.get_or_404(session_id)
    if att_session.teacher_id != session['user_id']:
        flash('Unauthorized.', 'error')
        return redirect(url_for('teacher.attendance'))
    records = sorted(att_session.records, key=lambda r: r.student.name)
    present = sum(1 for r in records if r.status == 'present')
    return render_template('teacher/view_session.html',
                           att_session=att_session,
                           records=records, present=present)

@bp.route('/attendance/session/<int:session_id>/update', methods=['POST'])
@login_required(roles=['teacher'])
def update_session(session_id):
    att_session = AttendanceSession.query.get_or_404(session_id)
    if att_session.teacher_id != session['user_id']:
        flash('Unauthorized.', 'error')
        return redirect(url_for('teacher.attendance'))
    for record in att_session.records:
        status = request.form.get(f'student_{record.student_id}', 'absent')
        record.status = status
    db.session.commit()
    flash('Attendance updated.', 'success')
    return redirect(url_for('teacher.view_session', session_id=session_id))

@bp.route('/attendance/session/<int:session_id>/delete', methods=['POST'])
@login_required(roles=['teacher'])
def delete_session(session_id):
    att_session = AttendanceSession.query.get_or_404(session_id)
    if att_session.teacher_id == session['user_id']:
        db.session.delete(att_session)
        db.session.commit()
        flash('Attendance session deleted.', 'success')
    return redirect(url_for('teacher.attendance'))


# ─── Assignment Management ───────────────────────────────────────────────────

ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg', 'doc', 'docx'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@bp.route('/assignments')
@login_required(roles=['teacher'])
def view_assignments():
    teacher_id = session['user_id']
    assignments = Assignment.query.filter_by(created_by=teacher_id).order_by(Assignment.created_at.desc()).all()
    return render_template('teacher/assignments.html', assignments=assignments)

@bp.route('/assignment/create', methods=['GET', 'POST'])
@login_required(roles=['teacher'])
def create_assignment():
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        max_marks = request.form.get('max_marks', type=int)
        standard = request.form.get('standard')
        division = request.form.get('division')
        deadline_str = request.form.get('deadline')
        
        deadline = datetime.strptime(deadline_str, '%Y-%m-%dT%H:%M')
        
        # File handling
        file_path = None
        if 'file' in request.files:
            file = request.files['file']
            if file and file.filename != '':
                if allowed_file(file.filename):
                    orig_filename = secure_filename(file.filename)
                    timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S')
                    filename = f"teach_{session['user_id']}_ass_{timestamp}_{orig_filename}"
                    
                    upload_dir = os.path.join(os.path.abspath(os.path.dirname(__file__)), '../static/uploads/assignments')
                    os.makedirs(upload_dir, exist_ok=True)
                    
                    file.save(os.path.join(upload_dir, filename))
                    file_path = f"uploads/assignments/{filename}"
                else:
                    flash('Invalid file format. Allowed formats: pdf, png, jpg, jpeg, doc, docx.', 'error')
                    return redirect(request.url)
                    
        assignment = Assignment(
            title=title,
            description=description,
            file_path=file_path,
            deadline=deadline,
            max_marks=max_marks,
            standard=standard,
            division=division,
            created_by=session['user_id']
        )
        db.session.add(assignment)
        db.session.commit()
        
        flash('Assignment posted successfully.', 'success')
        return redirect(url_for('teacher.view_assignments'))
        
    return render_template('teacher/create_assignment.html', standards=STANDARDS, divisions=DIVISIONS)

@bp.route('/assignment/<int:assignment_id>')
@login_required(roles=['teacher'])
def assignment_details(assignment_id):
    assignment = Assignment.query.get_or_404(assignment_id)
    if assignment.created_by != session['user_id']:
        flash('Unauthorized.', 'error')
        return redirect(url_for('teacher.view_assignments'))
        
    # Get all submissions
    submissions = Submission.query.filter_by(assignment_id=assignment_id).order_by(Submission.submitted_at.desc()).all()
    return render_template('teacher/assignment_details.html', assignment=assignment, submissions=submissions)

@bp.route('/submission/<int:submission_id>/grade', methods=['POST'])
@login_required(roles=['teacher'])
def grade_submission(submission_id):
    submission = Submission.query.get_or_404(submission_id)
    if submission.assignment.created_by != session['user_id']:
        flash('Unauthorized.', 'error')
        return redirect(url_for('teacher.view_assignments'))
        
    marks = request.form.get('marks', type=int)
    feedback = request.form.get('feedback', '')
    
    if marks is not None:
        if marks < 0 or marks > submission.assignment.max_marks:
            flash(f'Marks must be between 0 and {submission.assignment.max_marks}.', 'error')
            return redirect(url_for('teacher.assignment_details', assignment_id=submission.assignment_id))
            
    submission.marks = marks
    submission.feedback = feedback
    db.session.commit()
    
    flash('Submission graded successfully.', 'success')
    return redirect(url_for('teacher.assignment_details', assignment_id=submission.assignment_id))


# ─── Chat ─────────────────────────────────────────────────────────────────────

@bp.route('/chat')
@login_required(roles=['teacher'])
def chat():
    teacher = User.query.get(session['user_id'])
    # Get all students
    students = User.query.filter_by(role='student').order_by(User.name).all()
    return render_template('teacher/chat.html', students=students, current_user=teacher)

@bp.route('/chat/history/<int:student_id>')
@login_required(roles=['teacher'])
def chat_history(student_id):
    teacher_id = session['user_id']
    messages = Message.query.filter(
        ((Message.sender_id == teacher_id) & (Message.recipient_id == student_id)) |
        ((Message.sender_id == student_id) & (Message.recipient_id == teacher_id))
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
