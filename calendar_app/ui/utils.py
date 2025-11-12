"""UI模块工具函数，处理表单验证、API请求和通用功能"""
import json
import requests
from flask import session, redirect, url_for, flash, current_app, request
from functools import wraps
import uuid
import mimetypes
import os
from werkzeug.utils import secure_filename


def api_request(endpoint, method='GET', data=None, files=None, params=None):
    """
    与API层通信的封装函数
    
    Args:
        endpoint: API端点路径
        method: HTTP方法 (GET, POST, PUT, DELETE)
        data: 请求数据（字典或JSON字符串）
        files: 文件上传数据
        params: URL查询参数
    
    Returns:
        包含响应数据的字典，如果失败则返回None
    """
    try:
        # 构建完整的API URL - 使用当前应用的主机和端口
        # 获取当前请求的协议和主机
        current_scheme = request.scheme
        current_host = request.host
        api_base_url = f"{current_scheme}://{current_host}"
        url = f"{api_base_url}{endpoint}"
        
        # 获取JWT令牌和CSRF令牌
        headers = {'Content-Type': 'application/json'}
        if 'access_token' in session:
            headers['Authorization'] = f"Bearer {session['access_token']}"
        
        # 对于非GET请求，添加CSRF令牌到请求头
        if method in ['POST', 'PUT', 'DELETE']:
            # 直接使用Flask-WTF提供的CSRF保护
            from flask_wtf.csrf import generate_csrf
            # 从会话中获取当前的CSRF令牌
            csrf_token = generate_csrf()
            headers['X-CSRFToken'] = csrf_token
            headers['Referer'] = request.url_root[:-1] + request.path
        
        # 准备请求参数
        kwargs = {'headers': headers}
        
        # 添加URL查询参数
        if params and method == 'GET':
            kwargs['params'] = params
        
        # 处理数据参数
        if data:
            if method in ['POST', 'PUT'] and not files:
                kwargs['json'] = data
            else:
                kwargs['data'] = data
        
        # 处理文件上传
        if files:
            kwargs['files'] = files
            # 文件上传时不设置Content-Type，让requests自动处理
            headers.pop('Content-Type', None)
        
        # 发送请求
        response = requests.request(method, url, **kwargs)
        
        # 处理响应
        if response.status_code in [200, 201]:
            try:
                return response.json()
            except json.JSONDecodeError:
                return {'success': True}
        elif response.status_code == 401:
            # 对于登录API的401错误（凭证不正确），不清除会话
            if endpoint == '/api/auth/login':
                # 尝试解析错误消息
                try:
                    error_data = response.json()
                    return {'error': error_data.get('message', '用户名或密码不正确'), 'status_code': 401}
                except json.JSONDecodeError:
                    return {'error': '用户名或密码不正确', 'status_code': 401}
            else:
                # 其他API的401错误（令牌过期或无效），清除会话并重定向到登录
                session.clear()
                flash('您的会话已过期，请重新登录', 'error')
                return {'error': 'Unauthorized', 'redirect': True}
        else:
            # 尝试解析错误消息
            try:
                error_data = response.json()
                return {'error': error_data.get('message', '请求失败'), 'status_code': response.status_code}
            except json.JSONDecodeError:
                return {'error': f'请求失败，状态码: {response.status_code}', 'status_code': response.status_code}
                
    except requests.RequestException as e:
        return {'error': f'网络请求错误: {str(e)}'}
    except Exception as e:
        return {'error': f'未知错误: {str(e)}'}


def login_required(f):
    """
    登录验证装饰器，确保用户已登录且会话有效
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # 检查是否已登录
        if 'access_token' not in session or 'user_id' not in session:
            flash('请先登录', 'error')
            return redirect(url_for('ui.login', next=kwargs.get('next') or ''))
        
        # 可选：验证令牌是否仍然有效
        # 这里可以添加一个轻量级的API调用来验证令牌
        
        return f(*args, **kwargs)
    return decorated_function


def format_datetime(dt, format_str='%Y-%m-%d %H:%M'):
    """格式化日期时间对象为字符串"""
    if dt:
        return dt.strftime(format_str)
    return ''


def format_date(date, format_str='%Y-%m-%d'):
    """格式化日期对象为字符串"""
    if date:
        return date.strftime(format_str)
    return ''


def format_time(time, format_str='%H:%M'):
    """格式化时间对象为字符串"""
    if time:
        return time.strftime(format_str)
    return ''


def validate_form(form_data, required_fields=None):
    """
    基本表单验证函数
    
    Args:
        form_data: 表单数据字典
        required_fields: 必填字段列表
    
    Returns:
        (is_valid, errors) - (布尔值表示是否有效，错误消息字典)
    """
    errors = {}
    is_valid = True
    
    # 验证必填字段
    if required_fields:
        for field in required_fields:
            if field not in form_data or not form_data[field]:
                errors[field] = f'{field} 是必填字段'
                is_valid = False
    
    return is_valid, errors


def handle_api_response(response, success_message="操作成功"):
    """处理API响应，返回成功状态和消息
    
    Args:
        response: API响应对象或字典
        success_message: 默认成功消息
        
    Returns:
        tuple: (success, message) - 成功状态和消息
        注意：对于登录API响应，message可能包含完整的响应数据
    """
    try:
        if isinstance(response, dict):
            if "error" in response:
                error_msg = response["error"]
                # 增强错误消息格式
                if isinstance(error_msg, dict):
                    error_details = []
                    for field, msgs in error_msg.items():
                        if isinstance(msgs, list):
                            error_details.append(f"{field}: {', '.join(msgs)}")
                        else:
                            error_details.append(f"{field}: {msgs}")
                    return False, "\n".join(error_details)
                return False, str(error_msg)
            elif "message" in response:
                # 检查是否是登录API响应（包含access_token）
                if "access_token" in response:
                    # 对于登录API响应，返回完整的响应数据
                    return True, response
                return True, response["message"]
            else:
                # 对于不包含message但也没有error的响应，直接返回整个响应
                return True, response
        else:
            # 假设response是一个HTTP响应对象
            if response.status_code >= 400:
                try:
                    data = response.json()
                    if isinstance(data, dict):
                        if "error" in data:
                            return False, data["error"]
                        elif "message" in data:
                            return False, data["message"]
                        else:
                            return False, f"请求失败: {response.status_code}"
                    return False, f"请求失败: {response.status_code}"
                except:
                    # 根据状态码提供更有意义的错误信息
                    status_messages = {
                        400: "请求参数错误，请检查输入",
                        401: "认证失败，请重新登录",
                        403: "没有权限执行此操作",
                        404: "请求的资源不存在",
                        500: "服务器内部错误，请稍后重试"
                    }
                    default_msg = f"请求失败: {response.status_code}"
                    return False, status_messages.get(response.status_code, default_msg)
            else:
                try:
                    data = response.json()
                    # 检查是否是登录API响应（包含access_token）
                    if "access_token" in data:
                        # 对于登录API响应，返回完整的响应数据
                        return True, data
                    return True, data.get("message", success_message)
                except:
                    return True, success_message
    except Exception as e:
        return False, f"处理响应时出错: {str(e)}"

def flash_with_categories(messages, category='info'):
    """增强的消息闪现函数，支持批量消息和错误详情
    
    Args:
        messages: 单个消息字符串或消息列表
        category: 消息类别（info, success, warning, error）
    """
    from flask import flash
    
    # 根据category选择适合的前缀图标
    icons = {
        'success': '<i class="fas fa-check-circle mr-2"></i>',
        'error': '<i class="fas fa-exclamation-circle mr-2"></i>',
        'warning': '<i class="fas fa-exclamation-triangle mr-2"></i>',
        'info': '<i class="fas fa-info-circle mr-2"></i>'
    }
    
    icon = icons.get(category, '')
    
    if isinstance(messages, list):
        for message in messages:
            # 支持HTML格式化的消息
            flash(f"{icon}{message}", category)
    else:
        flash(f"{icon}{messages}", category)

def format_error_message(error, context="操作"):
    """格式化错误信息，使其更友好和详细
    
    Args:
        error: 异常对象或错误字符串
        context: 错误发生的上下文
        
    Returns:
        str: 格式化后的错误信息
    """
    error_type = error.__class__.__name__ if hasattr(error, '__class__') else 'Error'
    error_message = str(error)
    
    # 为常见错误提供更友好的描述
    if "database is locked" in error_message.lower():
        return f"{context}失败: 数据库正在被使用，请稍后再试"
    elif "not found" in error_message.lower():
        return f"{context}失败: 请求的资源不存在"
    elif "permission denied" in error_message.lower() or "access denied" in error_message.lower():
        return f"{context}失败: 没有权限执行此操作"
    elif "invalid token" in error_message.lower() or "token expired" in error_message.lower():
        return f"{context}失败: 登录已过期，请重新登录"
    elif "connection refused" in error_message.lower() or "timeout" in error_message.lower():
        return f"{context}失败: 连接服务器超时，请检查网络连接"
    elif "duplicate" in error_message.lower():
        return f"{context}失败: 数据已存在，请选择其他值"
    
    # 默认错误信息
    return f"{context}失败: {error_message} (错误类型: {error_type})"


def get_priority_label(priority):
    """获取优先级的中文标签"""
    priority_map = {
        'high': '高优先级',
        'medium': '中优先级', 
        'low': '低优先级'
    }
    return priority_map.get(priority, priority)


def get_status_label(status):
    """获取状态的中文标签"""
    status_map = {
        'pending': '待进行',
        'in_progress': '进行中',
        'completed': '已完成'
    }
    return status_map.get(status, status)


def get_file_extension(filename):
    """获取文件名的扩展名"""
    if '.' in filename:
        return filename.rsplit('.', 1)[1].lower()
    return ''


def is_allowed_file(filename, allowed_extensions=None):
    """检查文件类型是否被允许"""
    if not allowed_extensions:
        allowed_extensions = {'txt', 'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'jpg', 'jpeg', 'png', 'gif'}
    
    return '.' in filename and get_file_extension(filename) in allowed_extensions


def get_file_size_string(size_in_bytes):
    """将文件大小（字节）转换为可读字符串"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_in_bytes < 1024 or unit == 'GB':
            return f"{size_in_bytes:.2f} {unit}"
        size_in_bytes /= 1024
    return f"{size_in_bytes:.2f} TB"


def generate_csrf_token():
    """生成CSRF令牌"""
    import secrets
    if 'csrf_token' not in session:
        session['csrf_token'] = secrets.token_hex(16)
    return session['csrf_token']

def get_file_info(file_obj):
    """获取文件信息
    
    Args:
        file_obj: Werkzeug FileStorage对象
    
    Returns:
        dict: 包含文件名、大小、MIME类型等信息的字典
    """
    filename = secure_filename(file_obj.filename)
    file_size = file_obj.content_length or 0
    mime_type = file_obj.mimetype or mimetypes.guess_type(filename)[0] or 'application/octet-stream'
    
    # 获取文件扩展名
    _, ext = os.path.splitext(filename)
    ext = ext.lower() if ext else ''
    
    # 获取文件类型图标（可以根据需要扩展）
    file_type = 'file'
    if ext in ['.jpg', '.jpeg', '.png', '.gif', '.bmp']:
        file_type = 'image'
    elif ext in ['.pdf']:
        file_type = 'pdf'
    elif ext in ['.doc', '.docx']:
        file_type = 'word'
    elif ext in ['.xls', '.xlsx']:
        file_type = 'excel'
    elif ext in ['.ppt', '.pptx']:
        file_type = 'powerpoint'
    elif ext in ['.zip', '.rar']:
        file_type = 'archive'
    elif ext in ['.txt']:
        file_type = 'text'
    
    return {
        'filename': filename,
        'size': file_size,
        'mime_type': mime_type,
        'extension': ext,
        'file_type': file_type
    }

def format_file_size(size_in_bytes):
    """格式化文件大小为人类可读格式
    
    Args:
        size_in_bytes: 文件大小（字节）
    
    Returns:
        str: 格式化后的大小字符串
    """
    if size_in_bytes < 0:
        return '无效大小'
    elif size_in_bytes == 0:
        return '0 B'
    
    units = ['B', 'KB', 'MB', 'GB']
    unit_index = 0
    size = float(size_in_bytes)
    
    while size >= 1024 and unit_index < len(units) - 1:
        size /= 1024
        unit_index += 1
    
    if unit_index == 0:
        return f'{int(size)} {units[unit_index]}'
    else:
        return f'{size:.2f} {units[unit_index]}'


def validate_csrf_token(token):
    """验证CSRF令牌"""
    return 'csrf_token' in session and token == session['csrf_token']

# 添加全局错误处理和装饰器
def error_handling_decorator(func):
    """增强的通用错误处理装饰器，处理视图函数中可能发生的各种异常"""
    @wraps(func)
    def decorated_function(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            # 记录错误到日志
            import logging
            logging.error(f"错误发生在 {func.__name__}: {str(e)}", exc_info=True)
            
            # 格式化并显示友好的错误信息
            from flask import flash, redirect, url_for, request
            
            # 根据不同的异常类型提供不同的处理方式
            error_msg = format_error_message(e, context=func.__name__)
            
            # 对于API相关的错误，重定向到来源页面或首页
            flash_with_categories(error_msg, 'error')
            
            # 尝试返回到来源页面，如果没有来源则返回首页
            return redirect(request.referrer or url_for('ui.index'))
    return decorated_function

# 创建自定义异常类
class AppError(Exception):
    """应用程序自定义异常基类"""
    def __init__(self, message, status_code=400, payload=None):
        Exception.__init__(self)
        self.message = message
        self.status_code = status_code
        self.payload = payload

class ValidationError(AppError):
    """表单验证错误"""
    def __init__(self, message, field=None):
        super().__init__(message, status_code=400)
        self.field = field

class AuthenticationError(AppError):
    """认证错误"""
    def __init__(self, message):
        super().__init__(message, status_code=401)

class AuthorizationError(AppError):
    """授权错误"""
    def __init__(self, message):
        super().__init__(message, status_code=403)

class NotFoundError(AppError):
    """资源未找到错误"""
    def __init__(self, message):
        super().__init__(message, status_code=404)