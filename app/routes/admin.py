from flask import Blueprint, render_template, redirect, url_for, flash
from app.models import User, Quiz
from app import db
from app.utils.security import login_required

bp = Blueprint('admin', __name__)

@bp.route('/dashboard')
@login_required(roles=['admin'])
def dashboard():
    students_count = User.query.filter_by(role='student').count()
    teachers_count = User.query.filter_by(role='teacher').count()
    quizzes_count = Quiz.query.count()
    return render_template('admin/dashboard.html', 
                           students_count=students_count, 
                           teachers_count=teachers_count, 
                           quizzes_count=quizzes_count)
