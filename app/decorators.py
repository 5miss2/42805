from functools import wraps
from flask import abort, flash, redirect, url_for, request
from flask_login import current_user
from app.models import Permission

def permission_required(permission):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.can(permission):
                abort(403)
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def admin_required(f):
    return permission_required(Permission.ADMINISTER)(f)

def teacher_required(f):
    return permission_required(Permission.MANAGE_QUESTIONS)(f)

def student_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('请先登录后再访问此页面。', 'warning')
            return redirect(url_for('auth.login', next=request.url))
        if not current_user.is_student():
            flash('此功能仅对学生开放', 'warning')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function
