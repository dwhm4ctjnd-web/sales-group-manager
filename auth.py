from functools import wraps
from flask import redirect, url_for, flash
from flask_login import current_user


def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('login'))
        return func(*args, **kwargs)
    return wrapper


def role_required(*roles):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('login'))
            if current_user.role not in roles:
                flash('您没有权限访问此页面')
                return redirect(url_for('index'))
            return func(*args, **kwargs)
        return wrapper
    return decorator


def admin_required(func):
    return role_required('admin')(func)


def operator_required(func):
    return role_required('admin', 'operator')(func)


def sales_accessible(func):
    return role_required('admin', 'operator', 'sales')(func)