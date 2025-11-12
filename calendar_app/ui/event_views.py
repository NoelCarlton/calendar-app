"""事件管理相关的UI视图函数"""

from flask import render_template, redirect, url_for, request, flash, jsonify
from calendar_app.ui import ui_bp
from calendar_app.ui.forms import EventForm, SearchForm
from calendar_app.ui.utils import (
    api_request, login_required, handle_api_response, format_datetime,
    flash_with_categories, error_handling_decorator, NotFoundError, AuthorizationError
)
import logging

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
from datetime import datetime, date, timedelta

@ui_bp.route('/events_list')
@login_required
@error_handling_decorator
def events_list():
    """事件列表页面"""
    # 初始化搜索表单
    search_form = SearchForm()
    
    # 获取查询参数
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    keyword = request.args.get('keyword', '')
    priority = request.args.get('priority', '')
    status = request.args.get('status', '')
    start_date_from = request.args.get('start_date_from', '')
    start_date_to = request.args.get('start_date_to', '')
    
    # 设置表单初始值
    search_form.keyword.data = keyword
    search_form.priority.data = priority
    search_form.status.data = status
    if start_date_from:
        try:
            search_form.start_date_from.data = datetime.strptime(start_date_from, '%Y-%m-%d').date()
        except ValueError:
            pass
    if start_date_to:
        try:
            search_form.start_date_to.data = datetime.strptime(start_date_to, '%Y-%m-%d').date()
        except ValueError:
            pass
    
    # 构建查询参数
    params = {
        'page': page,
        'per_page': per_page
    }
    
    if keyword:
        params['keyword'] = keyword
    if priority:
        params['priority'] = priority
    if status:
        params['status'] = status
    if start_date_from:
        params['start_date_from'] = start_date_from
    if start_date_to:
        params['start_date_to'] = start_date_to
    
    # 调用API获取事件列表
    try:
        response = api_request('/events', params=params)
        
        if response and 'events' in response:
            events = response['events']
            # 格式化时间
            for event in events:
                event['start_time_formatted'] = format_datetime(event.get('start_time'))
                event['end_time_formatted'] = format_datetime(event.get('end_time'))
            
            pagination = {
                'total': response.get('total', 0),
                'pages': response.get('pages', 0),
                'current_page': response.get('current_page', 1),
                'per_page': response.get('per_page', 10)
            }
        else:
            flash_with_categories(response.get('error', '获取事件列表失败') if response else '获取事件列表失败', 'error')
            events = []
            pagination = {}
        
        return render_template('events/list.html', events=events, pagination=pagination, search_form=search_form)
    except Exception as e:
            # 错误处理已由装饰器处理
            raise
    # return render_template('events/list.html', events=[], pagination={}, search_form=search_form)


@ui_bp.route('/events/search', methods=['POST'])
@login_required
@error_handling_decorator
def search_events():
    """搜索事件"""
    search_form = SearchForm()
    
    if search_form.validate_on_submit():
        # 构建查询参数
        params = {}
        if search_form.keyword.data:
            params['keyword'] = search_form.keyword.data
        if search_form.priority.data:
            params['priority'] = search_form.priority.data
        if search_form.status.data:
            params['status'] = search_form.status.data
        if search_form.start_date_from.data:
            params['start_date_from'] = search_form.start_date_from.data.strftime('%Y-%m-%d')
        if search_form.start_date_to.data:
            params['start_date_to'] = search_form.start_date_to.data.strftime('%Y-%m-%d')
        
        # 重定向到带有搜索参数的事件列表页面
        return redirect(url_for('ui.events_list', **params))
    
    # 如果表单验证失败，重定向回事件列表
    return redirect(url_for('ui.events_list'))

@ui_bp.route('/events/create', methods=['GET', 'POST'])
@login_required
@error_handling_decorator
def create_event():
    """创建事件页面"""
    form = EventForm()
    
    # 从URL参数中获取日期（用于日历视图快速创建）
    date_param = request.args.get('date')
    if date_param:
        try:
            event_date = datetime.strptime(date_param, '%Y-%m-%d').date()
            form.start_date.data = event_date
            form.end_date.data = event_date  # 默认结束日期与开始日期相同
        except ValueError:
            pass
    
    if form.validate_on_submit():
        # 准备事件数据
        event_data = {
            'title': form.title.data,
            'start_time': f"{form.start_date.data}T{form.start_time.data}",
            'priority': form.priority.data,
            'status': form.status.data,
            'location': form.location.data or None,
            'description': form.description.data or None,
            'is_recurring': form.is_recurring.data
        }
        
        # 添加结束时间（如果提供）
        if form.end_date.data and form.end_time.data:
            event_data['end_time'] = f"{form.end_date.data}T{form.end_time.data}"
        
        # 添加重复事件相关字段
        if form.is_recurring.data:
            event_data['recurrence_type'] = form.recurrence_type.data
            event_data['recurrence_interval'] = form.recurrence_interval.data
            if form.recurrence_end_date.data:
                event_data['recurrence_end_date'] = form.recurrence_end_date.data.isoformat()
        
        # 调用API创建事件
        try:
            response = api_request('/events', method='POST', data=event_data)
            success, message = handle_api_response(response, success_message='事件创建成功')
            
            if success:
                flash_with_categories(message, 'success')
                return redirect(url_for('ui.events_list'))
            else:
                flash_with_categories(message or '创建事件失败', 'error')
        except Exception as e:
            # 错误处理已由装饰器处理
            raise
    
    # 处理表单错误
    elif form.errors and request.method == 'POST':
        error_messages = []
        for field, errors in form.errors.items():
            for error in errors:
                field_label = form._fields[field].label.text
                error_messages.append(f'{field_label}：{error}')
        flash_with_categories(error_messages, 'error')
    
    return render_template('events/create.html', form=form)

@ui_bp.route('/events/<int:event_id>')
@login_required
@error_handling_decorator
def event_detail(event_id):
    """事件详情页面"""
    # 调用API获取事件详情
    try:
        response = api_request(f'/events/{event_id}')
        
        if response and 'event' in response:
            event = response['event']
            # 格式化时间
            event['start_time_formatted'] = format_datetime(event.get('start_time'))
            event['end_time_formatted'] = format_datetime(event.get('end_time'))
            event['created_at_formatted'] = format_datetime(event.get('created_at'))
            event['updated_at_formatted'] = format_datetime(event.get('updated_at'))
            
            # 获取事件附件
            attachments_response = api_request(f'/events/{event_id}/attachments')
            attachments = attachments_response.get('attachments', []) if attachments_response else []
            
            return render_template('events/detail.html', event=event, attachments=attachments)
        else:
            if 'error' in response:
                raise NotFoundError(response['error'])
            raise NotFoundError('获取事件详情失败')
    except NotFoundError:
        # 保持原有逻辑，重新抛出其他异常由装饰器处理
        raise
    except Exception as e:
        # 错误处理已由装饰器处理
        raise

@ui_bp.route('/events/<int:event_id>/edit', methods=['GET', 'POST'])
@login_required
@error_handling_decorator
def edit_event(event_id):
    """编辑事件页面"""
    # 初始化表单
    form = EventForm()
    
    # 首先获取事件详情
    try:
        response = api_request(f'/events/{event_id}')
        
        if not response or 'event' not in response:
            if response and 'error' in response:
                raise NotFoundError(response['error'])
            raise NotFoundError('获取事件详情失败')
        
        event = response['event']
        
        # 如果是GET请求，填充表单数据
        if request.method == 'GET':
            # 解析事件时间
            try:
                start_time = datetime.fromisoformat(event['start_time'].replace('Z', '+00:00'))
                form.title.data = event['title']
                form.start_date.data = start_time.date()
                form.start_time.data = start_time.time()
                
                if event.get('end_time'):
                    end_time = datetime.fromisoformat(event['end_time'].replace('Z', '+00:00'))
                    form.end_date.data = end_time.date()
                    form.end_time.data = end_time.time()
                
                form.priority.data = event['priority']
                form.status.data = event.get('status', 'pending')
                form.location.data = event.get('location', '')
                form.description.data = event.get('description', '')
                form.is_recurring.data = event.get('is_recurring', False)
                form.recurrence_type.data = event.get('recurrence_type', 'weekly')
                form.recurrence_interval.data = event.get('recurrence_interval', 1)
                
                if event.get('recurrence_end_date'):
                    form.recurrence_end_date.data = datetime.fromisoformat(event['recurrence_end_date'].replace('Z', '+00:00')).date()
            except ValueError:
                flash_with_categories('事件时间格式解析错误', 'error')
        
        # 处理表单提交
        elif form.validate_on_submit():
            # 准备更新数据
            update_data = {
                'title': form.title.data,
                'start_time': f"{form.start_date.data}T{form.start_time.data}",
                'priority': form.priority.data,
                'status': form.status.data,
                'location': form.location.data or None,
                'description': form.description.data or None,
                'is_recurring': form.is_recurring.data
            }
            
            # 添加结束时间（如果提供）
            if form.end_date.data and form.end_time.data:
                update_data['end_time'] = f"{form.end_date.data}T{form.end_time.data}"
            
            # 添加重复事件相关字段
            if form.is_recurring.data:
                update_data['recurrence_type'] = form.recurrence_type.data
                update_data['recurrence_interval'] = form.recurrence_interval.data
                if form.recurrence_end_date.data:
                    update_data['recurrence_end_date'] = form.recurrence_end_date.data.isoformat()
            
            # 调用API更新事件
            response = api_request(f'/events/{event_id}', method='PUT', data=update_data)
            success, message = handle_api_response(response, success_message='事件更新成功')
            
            if success:
                flash_with_categories(message, 'success')
                return redirect(url_for('ui.event_detail', event_id=event_id))
            else:
                flash_with_categories(message or '更新事件失败', 'error')
    except NotFoundError:
        # 保持原有逻辑，重新抛出其他异常由装饰器处理
        raise
    except Exception as e:
        # 错误处理已由装饰器处理
        raise
    
    # 处理表单错误
    if form.errors and request.method == 'POST':
        error_messages = []
        for field, errors in form.errors.items():
            for error in errors:
                field_label = form._fields[field].label.text
                error_messages.append(f'{field_label}：{error}')
        flash_with_categories(error_messages, 'error')
    
    return render_template('events/edit.html', form=form)

@ui_bp.route('/events/<int:event_id>/delete', methods=['POST'])
@login_required
@error_handling_decorator
def delete_event(event_id):
    """删除事件"""
    # 调用API删除事件
    try:
        response = api_request(f'/events/{event_id}', method='DELETE')
        success, message = handle_api_response(response, success_message='事件删除成功')
        
        if success:
                flash_with_categories(message, 'success')
        else:
                flash_with_categories(message or '删除事件失败', 'error')
    except Exception as e:
            # 错误处理已由装饰器处理
            raise
    
    return redirect(url_for('ui.events_list'))

@ui_bp.route('/calendar')
@login_required
@error_handling_decorator
def calendar_view():
    """日历视图页面"""
    # 获取视图类型（月、周、日）
    view_type = request.args.get('view', 'month')
    # 获取日期参数
    date_param = request.args.get('date')
    
    # 确定当前日期
    if date_param:
        try:
            current_date = datetime.strptime(date_param, '%Y-%m-%d')
        except ValueError:
            current_date = datetime.now()
    else:
        current_date = datetime.now()
    
    # 准备API请求参数
    params = {
        'view': view_type,
        'date': current_date.strftime('%Y-%m-%d')
    }
    
    # 调用API获取日历数据
    try:
        response = api_request('/api/events/calendar', params=params)
        
        # 首先获取默认的日历数据结构
        calendar_data = get_default_calendar_data(view_type, current_date)
        
        # 然后合并API返回的事件数据（如果有）
        if response and 'calendar_data' in response and 'events' in response['calendar_data']:
            # 将事件分配到对应的日期（月视图）
            if view_type == 'month':
                events = response['calendar_data']['events']
                # 为每个日期分配事件
                for week in calendar_data['calendar_weeks']:
                    for day in week:
                        if day['is_current_month']:
                            # 找出该日期的所有事件
                            day_events = []
                            for event in events:
                                # 假设事件有start_time字段，需要转换为日期进行比较
                                event_date = datetime.fromisoformat(event['start_time']).date()
                                current_date_obj = date(current_date.year, current_date.month, day['day'])
                                if event_date == current_date_obj:
                                    day_events.append(event)
                            day['events'] = day_events
        else:
            flash_with_categories(response.get('error', '获取日历数据失败') if response else '获取日历数据失败', 'error')
    except Exception as e:
        # 错误处理已由装饰器处理
        raise
    
    # 计算前后日期导航
    if view_type == 'month':
        prev_date = (current_date.replace(day=1) - timedelta(days=1)).strftime('%Y-%m-%d')
        next_date = (current_date.replace(day=28) + timedelta(days=4)).replace(day=1).strftime('%Y-%m-%d')
    elif view_type == 'week':
        prev_date = (current_date - timedelta(days=7)).strftime('%Y-%m-%d')
        next_date = (current_date + timedelta(days=7)).strftime('%Y-%m-%d')
    else:  # day
        prev_date = (current_date - timedelta(days=1)).strftime('%Y-%m-%d')
        next_date = (current_date + timedelta(days=1)).strftime('%Y-%m-%d')
    
    # 格式化日期显示 - 使用f-string避免strftime中的中文编码问题
    if view_type == 'month':
        current_date_display = f"{current_date.strftime('%Y')}年{current_date.strftime('%m')}月"
    elif view_type == 'week':
        # 计算周的开始和结束
        week_start = current_date - timedelta(days=current_date.weekday())
        week_end = week_start + timedelta(days=6)
        week_start_str = f"{week_start.strftime('%Y')}年{week_start.strftime('%m')}月{week_start.strftime('%d')}日"
        week_end_str = f"{week_end.strftime('%Y')}年{week_end.strftime('%m')}月{week_end.strftime('%d')}日"
        current_date_display = f"{week_start_str} - {week_end_str}"
    else:  # day
        current_date_display = f"{current_date.strftime('%Y')}年{current_date.strftime('%m')}月{current_date.strftime('%d')}日 {current_date.strftime('%A')}"
    
    # 添加到日历数据
    calendar_data['view_type'] = view_type
    calendar_data['current_date_display'] = current_date_display
    calendar_data['prev_date'] = prev_date
    calendar_data['next_date'] = next_date
    calendar_data['current_year'] = current_date.year
    calendar_data['current_month'] = current_date.month - 1  # JavaScript月份从0开始
    
    return render_template('events/calendar.html', **calendar_data)

def get_default_calendar_data(view_type, current_date):
    """提供默认的日历数据结构，当API调用失败时使用"""
    week_days = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
    calendar_data = {
        'week_days': week_days,
        'calendar_weeks': [],
        'week_days_data': [],
        'day_events': []
    }
    
    if view_type == 'month':
        # 生成默认月视图数据
        year, month = current_date.year, current_date.month
        # 获取该月的第一天和最后一天
        first_day = date(year, month, 1)
        last_day = date(year, month + 1, 1) - timedelta(days=1) if month < 12 else date(year + 1, 1, 1) - timedelta(days=1)
        
        # 获取第一天是星期几
        first_day_weekday = first_day.weekday()
        
        # 生成日历周数据
        calendar_weeks = []
        current_day = first_day - timedelta(days=first_day_weekday)
        
        for week_num in range(6):  # 最多6周
            week = []
            for day_num in range(7):
                is_current_month = current_day.month == month
                is_today = current_day == date.today()
                week.append({
                    'day': current_day.day,
                    'is_current_month': is_current_month,
                    'is_today': is_today,
                    'events': []
                })
                current_day += timedelta(days=1)
            
            # 检查是否已包含该月的所有日期
            if week[-1]['day'] >= last_day.day and week[-1]['is_current_month']:
                calendar_weeks.append(week)
                break
            
            calendar_weeks.append(week)
        
        calendar_data['calendar_weeks'] = calendar_weeks
    
    return calendar_data

# 保留兼容性路由，确保旧链接仍然有效
@ui_bp.route('/events', endpoint='events')
def events_redirect():
    return redirect(url_for('ui.events_list'))