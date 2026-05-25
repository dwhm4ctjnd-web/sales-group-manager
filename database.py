from datetime import datetime, timedelta
from pytz import timezone
from models import db, Sales, Group, ShiftSchedule

BEIJING_TZ = timezone('Asia/Shanghai')


def now_beijing():
    return datetime.now(BEIJING_TZ)


def init_db(app):
    with app.app_context():
        db.create_all()


def is_on_shift(sales_obj, current_hour, current_date):
    schedule = ShiftSchedule.query.filter_by(sales_id=sales_obj.id, shift_date=current_date).first()
    if schedule:
        shift_type = schedule.shift_type
    else:
        return False

    if shift_type == 'morning':
        return 9 <= current_hour <= 18
    elif shift_type == 'evening':
        return 14 <= current_hour <= 22
    # adjust（调休）不算在班
    return False


def recommend_sales():
    now = now_beijing()
    current_hour = now.hour
    current_date = now.date()

    all_sales = Sales.query.all()
    available_sales = [s for s in all_sales if is_on_shift(s, current_hour, current_date)]

    if not available_sales:
        return None

    sorted_sales = sorted(available_sales, key=lambda s: s.get_active_group_count())
    return sorted_sales[0] if sorted_sales else None


def get_sales_with_load():
    all_sales = Sales.query.all()
    now = now_beijing()
    current_hour = now.hour
    current_date = now.date()

    result = []
    for s in all_sales:
        schedule = ShiftSchedule.query.filter_by(sales_id=s.id, shift_date=current_date).first()
        if schedule:
            shift_type = schedule.shift_type
            shift_display = {'morning': '早班', 'adjust': '调休', 'evening': '晚班'}.get(shift_type, shift_type)
        else:
            shift_type = None
            shift_display = '休息'

        groups = Group.query.filter_by(sales_id=s.id, status='active').all()
        red_count = len([g for g in groups if g.group_type == 'red'])
        course_count = len([g for g in groups if g.group_type == 'course'])
        operation_count = len([g for g in groups if g.group_type == 'operation'])
        total_count = len(groups)

        result.append({
            'id': s.id,
            'name': s.name,
            'shift_type': shift_type,
            'shift_display': shift_display,
            'group_count': total_count,
            'red_count': red_count,
            'course_count': course_count,
            'operation_count': operation_count,
            'on_shift': is_on_shift(s, current_hour, current_date)
        })
    return sorted(result, key=lambda x: x['group_count'])


def get_unassigned_groups():
    return Group.query.filter_by(sales_id=None, status='active').all()


def get_week_schedule(week_offset=0):
    today = now_beijing().date()
    start_of_week = today - timedelta(days=today.weekday()) + timedelta(weeks=week_offset)
    dates = [start_of_week + timedelta(days=i) for i in range(7)]

    all_sales = Sales.query.all()
    schedules = ShiftSchedule.query.filter(
        ShiftSchedule.shift_date.in_(dates)
    ).all()

    schedule_map = {}
    for sc in schedules:
        key = (sc.sales_id, sc.shift_date)
        schedule_map[key] = sc.shift_type

    result = []
    for s in all_sales:
        row = {'sales': s, 'shifts': {}}
        for d in dates:
            key = (s.id, d)
            row['shifts'][d] = schedule_map.get(key)
        result.append(row)

    return result, dates