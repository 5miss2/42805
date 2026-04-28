from datetime import datetime
from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.main import main
from app.models import Exam, ExamRecord, ExamRecordStatus
from app import db

@main.route('/')
def index():
    if current_user.is_authenticated:
        if current_user.is_administrator() or current_user.is_teacher():
            return redirect(url_for('teacher.dashboard'))
        else:
            return redirect(url_for('student.dashboard'))
    return render_template('index.html')

@main.route('/dashboard')
@login_required
def dashboard():
    if current_user.is_administrator() or current_user.is_teacher():
        return redirect(url_for('teacher.dashboard'))
    return redirect(url_for('student.dashboard'))

@main.app_context_processor
def inject_now():
    return {'now': datetime.utcnow()}

@main.app_context_processor
def inject_permissions():
    from app.models import Permission
    return {'Permission': Permission}
