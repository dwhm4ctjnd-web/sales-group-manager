from flask import Flask, render_template, request, redirect, url_for, session
from models import db, Sales, Group, ShiftSchedule
from database import recommend_sales, get_sales_with_load, init_db, get_week_schedule, get_unassigned_groups
from datetime import datetime, timedelta
from pytz import timezone

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///sales_groups.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

# 北京时区
BEIJING_TZ = timezone('Asia/Shanghai')


def now_beijing():
    return datetime.now(BEIJING_TZ)


@app.route('/')
def index():
    sales_list = get_sales_with_load()
    recommended = recommend_sales()
    return render_template('index.html', sales_list=sales_list, recommended=recommended)


@app.route('/sales', methods=['GET', 'POST'])
def sales():
    if request.method == 'POST':
        name = request.form.get('name')
        if name:
            sales = Sales(name=name)
            db.session.add(sales)
            db.session.commit()
        return redirect(url_for('sales'))

    all_sales = Sales.query.all()
    return render_template('sales.html', sales=all_sales)


@app.route('/sales/delete/<int:id>')
def delete_sales(id):
    sales = Sales.query.get_or_404(id)
    db.session.delete(sales)
    db.session.commit()
    return redirect(url_for('sales'))


@app.route('/schedule', methods=['GET', 'POST'])
def schedule():
    week_offset = int(request.args.get('week', 0))
    schedule_data, dates = get_week_schedule(week_offset)

    if request.method == 'POST':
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
def groups():
    all_groups = Group.query.order_by(Group.created_at.desc()).all()
    all_sales = Sales.query.all()

    # 计算每个销售的各类型群数量
    sales_with_load = []
    for s in all_sales:
        groups = Group.query.filter_by(sales_id=s.id, status='active').all()
        red_count = len([g for g in groups if g.group_type == 'red'])
        course_count = len([g for g in groups if g.group_type == 'course'])
        operation_count = len([g for g in groups if g.group_type == 'operation'])
        total_count = len(groups)
        sales_with_load.append({
            'id': s.id,
            'name': s.name,
            'group_count': total_count,
            'red_count': red_count,
            'course_count': course_count,
            'operation_count': operation_count
        })

    recommended = recommend_sales()

    # 获取上次选择的群类型
    last_group_type = session.get('last_group_type', 'red')

    if request.method == 'POST':
        name = request.form.get('name')
        group_type = request.form.get('group_type', 'operation')
        created_time = request.form.get('created_time')

        # 保存选择的群类型到 session
        session['last_group_type'] = group_type

        sales_id = request.form.get('sales_id')
        if sales_id:
            pass
        else:
            recommended_sales = recommend_sales()
            sales_id = recommended_sales.id if recommended_sales else None

        # 解析创建时间，默认为当前北京时间
        if created_time:
            created_at = datetime.strptime(created_time, '%Y-%m-%dT%H:%M')
        else:
            created_at = now_beijing()

        if name:
            group = Group(
                name=name,
                group_type=group_type,
                sales_id=sales_id if sales_id else None,
                created_at=created_at
            )
            db.session.add(group)
            db.session.commit()
        return redirect(url_for('groups'))

    # 自动将超过30分钟的活跃群标记为已结束（使用北京时间）
    # 将阈值转换为无时区时间以便和数据库时间比较
    threshold = now_beijing() - timedelta(minutes=30)
    threshold_naive = threshold.replace(tzinfo=None)
    for g in all_groups:
        if g.status == 'active' and g.created_at < threshold_naive:
            g.status = 'ended'
    db.session.commit()

    return render_template('groups.html', groups=all_groups, sales=sales_with_load, recommended=recommended, last_group_type=last_group_type)


@app.route('/groups/delete/<int:id>')
def delete_group(id):
    group = Group.query.get_or_404(id)
    db.session.delete(group)
    db.session.commit()
    return redirect(url_for('groups'))


@app.route('/groups/assign/<int:id>', methods=['POST'])
def assign_group(id):
    sales_id = request.form.get('sales_id')
    group = Group.query.get_or_404(id)
    group.sales_id = sales_id if sales_id else None
    db.session.commit()
    return redirect(url_for('groups'))


@app.route('/groups/end/<int:id>')
def end_group(id):
    group = Group.query.get_or_404(id)
    group.status = 'ended'
    db.session.commit()
    return redirect(url_for('groups'))


if __name__ == '__main__':
    init_db(app)
    import sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
    app.run(debug=False, host='0.0.0.0', port=port)