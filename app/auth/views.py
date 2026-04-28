from datetime import datetime
from flask import render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app.auth import auth
from app.forms import LoginForm, RegistrationForm, PasswordChangeForm
from app.models import User, Role
from app import db

@auth.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user is None:
            user = User.query.filter_by(email=form.username.data).first()
        
        if user is not None and user.verify_password(form.password.data):
            if not user.active:
                flash('您的账户已被禁用，请联系管理员。', 'danger')
                return redirect(url_for('auth.login'))
            
            login_user(user, form.remember_me.data)
            user.last_login = datetime.utcnow()
            db.session.commit()
            flash('登录成功！', 'success')
            next_page = request.args.get('next')
            if next_page is None or not next_page.startswith('/'):
                next_page = url_for('main.index')
            return redirect(next_page)
        
        flash('无效的用户名或密码。', 'danger')
    return render_template('auth/login.html', form=form)

@auth.route('/logout')
@login_required
def logout():
    logout_user()
    flash('您已成功退出登录。', 'info')
    return redirect(url_for('main.index'))

@auth.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(
            username=form.username.data,
            email=form.email.data,
            student_id=form.student_id.data,
            real_name=form.real_name.data,
            password=form.password.data
        )
        db.session.add(user)
        db.session.commit()
        flash('注册成功！您现在可以登录了。', 'success')
        return redirect(url_for('auth.login'))
    return render_template('auth/register.html', form=form)

@auth.route('/change_password', methods=['GET', 'POST'])
@login_required
def change_password():
    form = PasswordChangeForm()
    if form.validate_on_submit():
        if current_user.verify_password(form.old_password.data):
            current_user.password = form.new_password.data
            db.session.commit()
            flash('密码已成功更新。', 'success')
            return redirect(url_for('main.index'))
        else:
            flash('原密码错误。', 'danger')
    return render_template('auth/change_password.html', form=form)

@auth.route('/profile')
@login_required
def profile():
    return render_template('auth/profile.html')
