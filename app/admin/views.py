from datetime import datetime
from flask import render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from app.admin import admin
from app.decorators import admin_required
from app.forms import UserEditForm
from app.models import User, Role, Exam, ExamRecord, Question, Paper
from app import db

@admin.route('/dashboard')
@login_required
@admin_required
def dashboard():
    user_count = User.query.count()
    exam_count = Exam.query.count()
    question_count = Question.query.count()
    paper_count = Paper.query.count()
    
    recent_exams = Exam.query.order_by(Exam.created_at.desc()).limit(5).all()
    recent_users = User.query.order_by(User.created_at.desc()).limit(10).all()
    
    return render_template('admin/dashboard.html',
                         user_count=user_count,
                         exam_count=exam_count,
                         question_count=question_count,
                         paper_count=paper_count,
                         recent_exams=recent_exams,
                         recent_users=recent_users)

@admin.route('/users')
@login_required
@admin_required
def users():
    page = request.args.get('page', 1, type=int)
    role_filter = request.args.get('role', '')
    
    query = User.query
    if role_filter:
        role = Role.query.filter_by(name=role_filter).first()
        if role:
            query = query.filter_by(role_id=role.id)
    
    pagination = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    users = pagination.items
    
    roles = Role.query.order_by(Role.name).all()
    
    return render_template('admin/users.html',
                         users=users,
                         pagination=pagination,
                         roles=roles,
                         current_filter=role_filter)

@admin.route('/user/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_user(id):
    user = User.query.get_or_404(id)
    form = UserEditForm(
        original_username=user.username,
        original_email=user.email,
        original_student_id=user.student_id,
        obj=user
    )
    
    if form.validate_on_submit():
        user.username = form.username.data
        user.email = form.email.data
        user.student_id = form.student_id.data
        user.real_name = form.real_name.data
        user.active = form.active.data
        role = Role.query.get(form.role.data)
        if role:
            user.role = role
        db.session.commit()
        flash('用户信息已更新。', 'success')
        return redirect(url_for('admin.edit_user', id=user.id))
    
    form.role.data = user.role_id
    return render_template('admin/edit_user.html', form=form, user=user)

@admin.route('/user/<int:id>/toggle_active')
@login_required
@admin_required
def toggle_user_active(id):
    user = User.query.get_or_404(id)
    if user == current_user:
        flash('您不能禁用自己的账户。', 'danger')
        return redirect(url_for('admin.users'))
    
    user.active = not user.active
    db.session.commit()
    status = '已激活' if user.active else '已禁用'
    flash(f'用户 {user.username} {status}。', 'success')
    return redirect(url_for('admin.users'))

@admin.route('/exams')
@login_required
@admin_required
def exams():
    page = request.args.get('page', 1, type=int)
    pagination = Exam.query.order_by(Exam.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    exams = pagination.items
    return render_template('admin/exams.html', exams=exams, pagination=pagination)

@admin.route('/exam/<int:id>/records')
@login_required
@admin_required
def exam_records(id):
    exam = Exam.query.get_or_404(id)
    page = request.args.get('page', 1, type=int)
    pagination = ExamRecord.query.filter_by(exam_id=id).order_by(
        ExamRecord.created_at.desc()
    ).paginate(page=page, per_page=20, error_out=False)
    records = pagination.items
    
    return render_template('admin/exam_records.html',
                         exam=exam,
                         records=records,
                         pagination=pagination)

@admin.route('/system_settings')
@login_required
@admin_required
def system_settings():
    return render_template('admin/system_settings.html')
