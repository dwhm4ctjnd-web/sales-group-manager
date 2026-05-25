from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User, Sales, Group, ShiftSchedule
from database import recommend_sales, get_sales_with_load, init_db, get_week_schedule, get_unassigned_groups
from auth import role_required
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///sales_groups.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


@app.route('/')
@login_required
def index():
    if current_user.is_sales():
        sales = Sales.query.filter_by(user_id=current_user.id).first()
        if sales:
            groups = Group.query.filter_by(sales_id=sales.id).all()
            return render_template('my_groups.html', sales=sales, groups=groups)
        return render_template('my_groups.html', sales=None, groups=[])

    sales_list = get_sales_with_load()
    recommended = recommend_sales()
    return render_template('index.html', sales_list=sales_list, recommended=recommended)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('index'))
        flash('用户名或密码错误')
    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role', 'sales')

        if User.query.filter_by(username=username).first():
            flash('用户名已存在')
            return redirect(url_for('register'))

        user = User(username=username, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        # 如果是销售，自动创建对应的销售档案
        if role == 'sales':
            sales = Sales(name=username, user_id=user.id)
            db.session.add(sales)
            db.session.commit()

        flash('注册成功，请登录')
        return redirect(url_for('login'))
    return render_template('register.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))


@app.route('/sales')
@login_required
def sales():
    if current_user.is_sales():
        return redirect(url_for('index'))

    all_sales = Sales.query.all()
    return render_template('sales.html', sales=all_sales)


@app.route('/sales/delete/<int:id>')
@login_required
@role_required('admin')
def delete_sales(id):
    sales = Sales.query.get_or_404(id)
    db.session.delete(sales)
    db.session.commit()
    return redirect(url_for('sales'))


@app.route('/sales/import', methods=['POST'])
@login_required
@role_required('admin', 'operator')
def import_sales():
    if 'file' not in request.files:
        return redirect(url_for('sales'))

    file = request.files['file']
    if file.filename == '':
        return redirect(url_for('sales'))

    lines = file.read().decode('utf-8').strip().split('\n')
    imported = 0
    for line in lines:
        line = line.strip()
        if not line:
            continue
        parts = line.split(',')
        if len(parts) >= 2:
            name = parts[0].strip()
            if name:
                existing = Sales.query.filter_by(name=name).first()
                if not existing:
                    sales = Sales(name=name)
                    db.session.add(sales)
                    imported += 1

    db.session.commit()
    return redirect(url_for('sales'))


@app.route('/schedule', methods=['GET', 'POST'])
@login_required
def schedule():
    week_offset = int(request.args.get('week', 0))
    schedule_data, dates = get_week_schedule(week_offset)

    if current_user.is_sales():
        sales = Sales.query.filter_by(user_id=current_user.id).first()
        if sales:
            schedule_data = [r for r in schedule_data if r['sales'].id == sales.id]
        else:
            schedule_data = []

    if request.method == 'POST' and not current_user.is_sales():
        if 'file' in request.files:
            file = request.files['file']
            if file.filename:
                lines = file.read().decode('utf-8').strip().split('\n')
                for line in lines:
                    line = line.strip()
                    if not line:
                        continue
                    parts = line.split(',')
                    if len(parts) >= 3:
                        name = parts[0].strip()
                        date_str = parts[1].strip()
                        shift_type = parts[2].strip()

                        shift_type_map = {'早班': 'morning', '晚班': 'evening', '调休': 'adjust'}
                        shift_type = shift_type_map.get(shift_type, shift_type)

                        try:
                            shift_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                        except:
                            continue

                        if name and shift_type in ('morning', 'adjust', 'evening'):
                            sales = Sales.query.filter_by(name=name).first()
                            if not sales:
                                sales = Sales(name=name)
                                db.session.add(sales)
                                db.session.flush()
                            existing = ShiftSchedule.query.filter_by(
                                sales_id=sales.id, shift_date=shift_date
                            ).first()
                            if existing:
                                existing.shift_type = shift_type
                            else:
                                schedule = ShiftSchedule(
                                    sales_id=sales.id,
                                    shift_date=shift_date,
                                    shift_type=shift_type
                                )
                                db.session.add(schedule)
                db.session.commit()
                return redirect(url_for('schedule', week=week_offset))

        name = request.form.get('name')
        date_str = request.form.get('date')
        shift_type = request.form.get('shift_type')

        if name and date_str and shift_type:
            sales = Sales.query.filter_by(name=name).first()
            if sales:
                shift_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                existing = ShiftSchedule.query.filter_by(
                    sales_id=sales.id, shift_date=shift_date
                ).first()
                if existing:
                    existing.shift_type = shift_type
                else:
                    schedule = ShiftSchedule(
                        sales_id=sales.id,
                        shift_date=shift_date,
                        shift_type=shift_type
                    )
                    db.session.add(schedule)
                db.session.commit()
        return redirect(url_for('schedule', week=week_offset))

    all_sales = Sales.query.all()
    return render_template('schedule.html', schedule_data=schedule_data, dates=dates, all_sales=all_sales, week_offset=week_offset)


@app.route('/groups', methods=['GET', 'POST'])
@login_required
def groups():
    if current_user.is_sales():
        sales = Sales.query.filter_by(user_id=current_user.id).first()
        if sales:
            all_groups = Group.query.filter_by(sales_id=sales.id).all()
        else:
            all_groups = []
        all_sales = []
        recommended = None
    else:
        all_groups = Group.query.order_by(Group.created_at.desc()).all()
        all_sales = Sales.query.all()
        recommended = recommend_sales()

        if request.method == 'POST':
            name = request.form.get('name')
            sales_id = request.form.get('sales_id')
            if name:
                group = Group(
                    name=name,
                    sales_id=sales_id if sales_id else None,
                    created_by=current_user.id
                )
                db.session.add(group)
                db.session.commit()
            return redirect(url_for('groups'))

    return render_template('groups.html', groups=all_groups, sales=all_sales, recommended=recommended)


@app.route('/groups/assign/<int:id>', methods=['POST'])
@login_required
@role_required('admin', 'operator')
def assign_group(id):
    sales_id = request.form.get('sales_id')
    group = Group.query.get_or_404(id)
    group.sales_id = sales_id if sales_id else None
    db.session.commit()
    return redirect(url_for('groups'))


@app.route('/groups/end/<int:id>')
@login_required
@role_required('admin', 'operator')
def end_group(id):
    group = Group.query.get_or_404(id)
    group.status = 'ended'
    db.session.commit()
    return redirect(url_for('groups'))


@app.route('/operator', methods=['GET', 'POST'])
@login_required
@role_required('admin', 'operator')
def operator():
    all_groups = Group.query.order_by(Group.created_at.desc()).all()
    all_sales = Sales.query.all()
    recommended = recommend_sales()
    unassigned_groups = Group.query.filter_by(sales_id=None, status='active').all()

    sales_with_load = []
    for s in all_sales:
        sales_with_load.append({
            'id': s.id,
            'name': s.name,
            'group_count': s.get_active_group_count(),
            'latest_group_id': None
        })

    if request.method == 'POST':
        name = request.form.get('name')
        sales_id = request.form.get('sales_id')
        if name:
            group = Group(
                name=name,
                sales_id=sales_id if sales_id else None,
                created_by=current_user.id
            )
            db.session.add(group)
            db.session.commit()
        return redirect(url_for('operator'))

    return render_template('operator.html', groups=all_groups, sales=all_sales, recommended=recommended, unassigned_groups=unassigned_groups, all_sales=sales_with_load)


@app.route('/admin/users')
@login_required
@role_required('admin')
def admin_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template('admin_users.html', users=users)


@app.route('/admin/users/delete/<int:id>')
@login_required
@role_required('admin')
def delete_user(id):
    user = User.query.get_or_404(id)
    if user.id != current_user.id:
        db.session.delete(user)
        db.session.commit()
    return redirect(url_for('admin_users'))


if __name__ == '__main__':
    init_db(app)

    with app.app_context():
        # 创建默认管理员
        if not User.query.filter_by(username='admin').first():
            admin = User(username='admin', role='admin')
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()

    app.run(debug=False, host='0.0.0.0', port=5000)