from flask import Flask, render_template, request, redirect, url_for
from datetime import datetime
from models import db, Sales, Group, ShiftSchedule
from database import recommend_sales, get_sales_with_load, init_db, get_week_schedule

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///sales_groups.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)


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


@app.route('/sales/import', methods=['POST'])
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
def schedule():
    week_offset = int(request.args.get('week', 0))
    schedule_data, dates = get_week_schedule(week_offset)

    if request.method == 'POST':
        if 'file' in request.files:
            file = request.files['file']
            if file.filename:
                lines = file.read().decode('utf-8').strip().split('\n')
                print(f"[DEBUG] Total lines: {len(lines)}")
                for line in lines:
                    line = line.strip()
                    if not line:
                        continue
                    parts = line.split(',')
                    print(f"[DEBUG] parts: {parts}")
                    if len(parts) >= 3:
                        name = parts[0].strip()
                        date_str = parts[1].strip()
                        shift_type = parts[2].strip().lower()

                        try:
                            shift_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                        except:
                            continue

                        shift_type_map = {'早班': 'morning', '晚班': 'evening', '调休': 'adjust'}
                        shift_type = shift_type_map.get(shift_type, shift_type)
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
    if request.method == 'POST':
        name = request.form.get('name')
        sales_id = request.form.get('sales_id')
        if name:
            group = Group(name=name, sales_id=sales_id if sales_id else None)
            db.session.add(group)
            db.session.commit()
        return redirect(url_for('groups'))

    all_groups = Group.query.order_by(Group.created_at.desc()).all()
    all_sales = Sales.query.all()
    recommended = recommend_sales()
    return render_template('groups.html', groups=all_groups, sales=all_sales, recommended=recommended)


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
    app.run(debug=True, port=5000)