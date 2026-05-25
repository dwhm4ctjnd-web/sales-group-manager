from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Sales(db.Model):
    __tablename__ = 'sales'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=db.func.now())

    schedules = db.relationship('ShiftSchedule', backref='sales', lazy=True)
    groups = db.relationship('Group', backref='sales', lazy=True)

    def get_active_group_count(self):
        return Group.query.filter_by(sales_id=self.id, status='active').count()


class Operator(db.Model):
    __tablename__ = 'operators'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=db.func.now())

    groups = db.relationship('Group', foreign_keys='Group.operator_id', backref='operator', lazy=True)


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
    group_type = db.Column(db.String(20), default='operation')  # red/course/operation
    sales_id = db.Column(db.Integer, db.ForeignKey('sales.id'), nullable=True)
    operator_id = db.Column(db.Integer, db.ForeignKey('operators.id'), nullable=True)
    status = db.Column(db.String(20), default='active')  # active/ended
    created_at = db.Column(db.DateTime, default=db.func.now())
    created_by = db.Column(db.Integer, db.ForeignKey('operators.id'), nullable=True)  # 创建者用户运营