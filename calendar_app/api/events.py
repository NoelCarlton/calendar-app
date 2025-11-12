from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from calendar_app import db, redis_client
from calendar_app.models.event import Event
from datetime import datetime, timedelta
import json

# 创建事件蓝图
events_bp = Blueprint('events', __name__)

@events_bp.route('/', methods=['POST'])
@jwt_required()
def create_event():
    """创建新事件"""
    try:
        # 获取当前用户ID
        current_user_id = get_jwt_identity()
        
        data = request.get_json()
        
        # 验证输入
        required_fields = ['title', 'start_time', 'end_time']
        for field in required_fields:
            if field not in data:
                return jsonify({'message': f'缺少必要字段: {field}'}), 400
        
        # 验证时间格式和逻辑
        try:
            start_time = datetime.fromisoformat(data['start_time'])
            end_time = datetime.fromisoformat(data['end_time'])
        except ValueError:
            return jsonify({'message': '时间格式错误，请使用ISO格式'}), 400
        
        if end_time <= start_time:
            return jsonify({'message': '结束时间必须晚于开始时间'}), 400
        
        # 创建事件
        event = Event(
            title=data['title'],
            description=data.get('description', ''),
            start_time=start_time,
            end_time=end_time,
            priority=data.get('priority', 0),
            is_all_day=data.get('is_all_day', False),
            location=data.get('location', ''),
            created_by=current_user_id
        )
        
        # 保存到数据库
        db.session.add(event)
        db.session.commit()
        
        # 清除相关缓存
        clear_user_event_cache(current_user_id, start_time, end_time)
        
        return jsonify({'message': '事件创建成功', 'event': event.to_dict()}), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': '创建事件失败', 'error': str(e)}), 500

@events_bp.route('/', methods=['GET'])
@jwt_required()
def get_events():
    """获取事件列表（支持日期范围筛选）"""
    try:
        # 获取当前用户ID
        current_user_id = get_jwt_identity()
        
        # 获取查询参数
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        
        # 构建查询
        query = Event.query.filter_by(created_by=current_user_id)
        
        # 应用日期筛选
        cache_key = None
        if start_date and end_date:
            try:
                start_date_dt = datetime.fromisoformat(start_date)
                end_date_dt = datetime.fromisoformat(end_date)
                
                # 生成缓存键
                cache_key = f'events:{current_user_id}:{start_date}:{end_date}:{page}:{per_page}'
                
                # 尝试从缓存获取
                cached_data = redis_client.get(cache_key)
                if cached_data:
                    return jsonify(json.loads(cached_data)), 200
                
                # 应用日期筛选
                query = query.filter(Event.start_time <= end_date_dt, Event.end_time >= start_date_dt)
                
            except ValueError:
                return jsonify({'message': '日期格式错误，请使用ISO格式'}), 400
        
        # 按开始时间排序并分页
        events_pagination = query.order_by(Event.start_time).paginate(page=page, per_page=per_page, error_out=False)
        
        # 转换为字典
        events = [event.to_dict() for event in events_pagination.items]
        
        result = {
            'events': events,
            'total': events_pagination.total,
            'pages': events_pagination.pages,
            'current_page': events_pagination.page
        }
        
        # 缓存结果（5分钟）
        if cache_key:
            redis_client.setex(cache_key, 300, json.dumps(result))
        
        return jsonify(result), 200
        
    except Exception as e:
        return jsonify({'message': '获取事件列表失败', 'error': str(e)}), 500

@events_bp.route('/<int:event_id>', methods=['GET'])
@jwt_required()
def get_event(event_id):
    """获取单个事件详情"""
    try:
        # 获取当前用户ID
        current_user_id = get_jwt_identity()
        
        # 查询事件
        event = Event.query.filter_by(id=event_id, created_by=current_user_id).first()
        
        if not event:
            return jsonify({'message': '事件不存在'}), 404
        
        return jsonify({'event': event.to_dict_with_attachments()}), 200
        
    except Exception as e:
        return jsonify({'message': '获取事件失败', 'error': str(e)}), 500

@events_bp.route('/<int:event_id>', methods=['PUT'])
@jwt_required()
def update_event(event_id):
    """更新事件"""
    try:
        # 获取当前用户ID
        current_user_id = get_jwt_identity()
        
        # 查询事件
        event = Event.query.filter_by(id=event_id, created_by=current_user_id).first()
        
        if not event:
            return jsonify({'message': '事件不存在'}), 404
        
        data = request.get_json()
        old_start = event.start_time
        old_end = event.end_time
        
        # 更新事件字段
        if 'title' in data:
            event.title = data['title']
        if 'description' in data:
            event.description = data['description']
        if 'start_time' in data:
            event.start_time = datetime.fromisoformat(data['start_time'])
        if 'end_time' in data:
            event.end_time = datetime.fromisoformat(data['end_time'])
        if 'priority' in data:
            event.priority = data['priority']
        if 'is_all_day' in data:
            event.is_all_day = data['is_all_day']
        if 'location' in data:
            event.location = data['location']
        
        # 验证时间逻辑
        if event.end_time <= event.start_time:
            return jsonify({'message': '结束时间必须晚于开始时间'}), 400
        
        # 保存更新
        db.session.commit()
        
        # 清除相关缓存
        clear_user_event_cache(current_user_id, old_start, old_end)
        clear_user_event_cache(current_user_id, event.start_time, event.end_time)
        
        return jsonify({'message': '事件更新成功', 'event': event.to_dict()}), 200
        
    except ValueError:
        return jsonify({'message': '时间格式错误，请使用ISO格式'}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': '更新事件失败', 'error': str(e)}), 500

@events_bp.route('/<int:event_id>', methods=['DELETE'])
@jwt_required()
def delete_event(event_id):
    """删除事件"""
    try:
        # 获取当前用户ID
        current_user_id = get_jwt_identity()
        
        # 查询事件
        event = Event.query.filter_by(id=event_id, created_by=current_user_id).first()
        
        if not event:
            return jsonify({'message': '事件不存在'}), 404
        
        # 记录删除前的时间范围以便清除缓存
        start_time = event.start_time
        end_time = event.end_time
        
        # 删除事件
        db.session.delete(event)
        db.session.commit()
        
        # 清除相关缓存
        clear_user_event_cache(current_user_id, start_time, end_time)
        
        return jsonify({'message': '事件删除成功'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': '删除事件失败', 'error': str(e)}), 500

@events_bp.route('/calendar', methods=['GET'])
@jwt_required()
def get_calendar_data():
    """获取日历视图数据"""
    try:
        # 获取当前用户ID
        current_user_id = get_jwt_identity()
        
        # 获取视图类型和日期参数
        view_type = request.args.get('view', 'month')
        date_param = request.args.get('date')
        
        # 确定日期范围
        if date_param:
            try:
                current_date = datetime.fromisoformat(date_param)
            except ValueError:
                return jsonify({'message': '日期格式错误，请使用ISO格式'}), 400
        else:
            current_date = datetime.now()
        
        # 根据视图类型计算日期范围
        if view_type == 'month':
            # 获取当月的第一天和最后一天
            first_day = current_date.replace(day=1)
            last_day = (first_day.replace(month=first_day.month % 12 + 1, day=1) - timedelta(days=1))
        elif view_type == 'week':
            # 获取当周的第一天（周一）和最后一天（周日）
            first_day = current_date - timedelta(days=current_date.weekday())
            last_day = first_day + timedelta(days=6)
        else:  # day
            # 单日视图
            first_day = current_date
            last_day = current_date + timedelta(days=1)
        
        # 查询该时间段内的事件
        events = Event.query.filter_by(created_by=current_user_id).filter(
            Event.start_time < last_day, Event.end_time > first_day
        ).all()
        
        # 转换为字典格式
        events_data = [event.to_dict() for event in events]
        
        # 返回日历数据
        return jsonify({
            'calendar_data': {
                'events': events_data,
                'view_type': view_type,
                'current_date': current_date.strftime('%Y-%m-%d')
            }
        }), 200
        
    except Exception as e:
        return jsonify({'message': '获取日历数据失败', 'error': str(e)}), 500

def clear_user_event_cache(user_id, start_time, end_time):
    """清除用户事件相关缓存"""
    try:
        # 获取所有可能匹配的缓存键
        pattern = f'events:{user_id}:*'
        keys = redis_client.keys(pattern)
        
        if keys:
            redis_client.delete(*keys)
    except Exception:
        # 缓存清理失败不影响主流程
        pass