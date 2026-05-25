from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # admin/operator/sales
    created_at = db.Column(db.DateTime, default=db.func.now())

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def is_admin(self):
        return self.role == 'admin'

    def is_operator(self):
        return self.role == 'operator'

    def is_sales(self):
        return self.role == 'sales'


class Sales(db.Model):
    __tablename__ = 'sales'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # 关联登录用户
    created_at = db.Column(db.DateTime, default=db.func.now())

    schedules = db.relationship('ShiftSchedule', backref='sales', lazy=True)
    groups = db.relationship('Group', backref='sales', lazy=True)
    user = db.relationship('User', backref='sales', lazy=True)

    def get_active_group_count(self):
        return Group.query.filter_by(sales_id=self.id, status='active').count()


class ShiftSchedule(db.Model):
    __tablename__ = 'shift_schedules'

    id = db.Column(db.Integer, primary_key=True)
    sales_id = db.Column(db.Integer, db.ForeignKey('sales.id'), nullable=False)
    shift_date = db.Column(db.Date, nullable=False)
    shift_type = db.Column(db.String(20), nullable=False)  # morning/evening/adjust

    __table_args__ = (db.UniqueConstraint('sales_id', 'shift_date'),)


class Group(db.Model):
    __tablename__ = 'groups'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    sales_id = db.Column(db.Integer, db.ForeignKey('sales.id'), nullable=True)
    status = db.Column(db.String(20), default='active')  # active/ended
    created_at = db.Column(db.DateTime, default=db.func.now())
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # 创建人