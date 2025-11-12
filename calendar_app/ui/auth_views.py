"""用户认证相关的UI视图函数"""

from flask import render_template, redirect, url_for, request, flash, session, current_app
from calendar_app.ui import ui_bp
from calendar_app.ui.forms import LoginForm, RegisterForm, ProfileForm, ChangePasswordForm
from calendar_app.ui.utils import api_request, login_required, handle_api_response
import jwt


@ui_bp.route('/')
def index():
    """首页"""
    user = None
    if 'access_token' in session:
        try:
            # 使用工具函数请求API获取用户信息
            response = api_request('/api/auth/me')
            if response and 'user' in response:
                user = response['user']
            elif response and 'error' in response:
                if response.get('redirect'):
                    return redirect(url_for('ui.login'))
                flash(response['error'], 'error')
        except Exception as e:
            # 如果获取用户信息失败，清除会话
            flash('会话已过期，请重新登录', 'error')
            session.clear()
    
    return render_template('index.html', user=user)


from calendar_app import csrf

@ui_bp.route('/login', methods=['GET', 'POST'])
def login():
    """登录页面"""
    if 'access_token' in session:
        return redirect(url_for('ui.index'))
    
    form = LoginForm()
    
    # 直接处理POST请求，不依赖form.validate_on_submit()
    if request.method == 'POST':
        # 不再需要手动验证CSRF令牌，因为已禁用保护
        
        # 获取用户名和密码
        username = request.form.get('username')
        password = request.form.get('password')
        remember = request.form.get('remember') == 'on'
        
        # 基本验证
        if not username or not password:
            flash('请填写所有必填字段', 'error')
            return render_template('auth/login.html', form=form)
        
        # 准备登录数据
        login_data = {
            'username': username,
            'password': password
        }
        
        # 调用API进行登录，api_request函数现在会添加CSRF令牌
        response = api_request('/api/auth/login', method='POST', data=login_data)
        success, data = handle_api_response(response, success_message='登录成功！')
        
        # 对于登录API响应，data包含完整的响应数据
        if success and isinstance(data, dict) and 'access_token' in data:
            # 保存令牌到会话
            session['access_token'] = data['access_token']
            # 从user对象中获取user_id
            session['user_id'] = data['user'].get('id') if 'user' in data and isinstance(data['user'], dict) else None
            
            # 使用传入的success_message作为flash消息
            flash('登录成功！', 'success')
            
            # 如果用户选择记住我，可以将令牌保存到cookie
            if remember:
                from flask import make_response
                result = make_response(redirect('/'))  # 直接重定向到根路径
                result.set_cookie('access_token', data['access_token'], max_age=7*24*60*60)  # 7天
                return result
            
            # 使用redirect_to来避免可能的路由问题
            return redirect('/')  # 直接重定向到根路径，而不是通过url_for
        else:
            # data在失败情况下是错误消息字符串
            flash(data or '登录失败，请检查用户名和密码', 'error')
    
    # 不再需要处理form.errors，因为我们直接获取表单数据
    
    return render_template('auth/login.html', form=form)


@ui_bp.route('/register', methods=['GET', 'POST'])
def register():
    """注册页面"""
    if 'access_token' in session:
        return redirect(url_for('ui.index'))
    
    form = RegisterForm()
    
    if form.validate_on_submit():
        # 准备注册数据
        register_data = {
            'username': form.username.data,
            'email': form.email.data,
            'password': form.password.data
        }
        
        # 调用API进行注册
        response = api_request('/auth/register', method='POST', data=register_data)
        success, message = handle_api_response(response, success_message='注册成功，请登录！')
        
        if success:
            flash(message, 'success')
            return redirect(url_for('ui.login'))
        else:
            flash(message or '注册失败', 'error')
    
    # 处理表单错误
    elif form.errors:
        for field, errors in form.errors.items():
            for error in errors:
                flash(f'{form._fields[field].label.text}：{error}', 'error')
    
    return render_template('auth/register.html', form=form)


@ui_bp.route('/logout')
def logout():
    """登出功能"""
    # 清除会话
    session.clear()
    
    # 清除cookie
    response = redirect(url_for('ui.login'))
    response.delete_cookie('access_token')
    flash('已成功登出！', 'success')
    return response


@ui_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """个人资料页面"""
    # 获取当前用户信息
    response = api_request('/auth/me')
    if response and 'user' in response:
        user = response['user']
    else:
        flash('无法获取用户信息', 'error')
        return redirect(url_for('ui.login'))
    
    # 初始化表单
    profile_form = ProfileForm(obj=user)
    change_password_form = ChangePasswordForm()
    
    if request.method == 'POST':
        # 处理个人资料更新
        if 'update_profile' in request.form and profile_form.validate_on_submit():
            # 准备更新数据
            profile_data = {
                'full_name': profile_form.full_name.data,
                'phone': profile_form.phone.data,
                'timezone': profile_form.timezone.data
            }
            
            # 调用API更新用户资料
            response = api_request('/users/profile', method='PUT', data=profile_data)
            success, message = handle_api_response(response, success_message='个人资料更新成功')
            
            if success:
                flash(message, 'success')
                # 重新获取用户信息
                user_response = api_request('/auth/me')
                if user_response and 'user' in user_response:
                    user = user_response['user']
            else:
                flash(message or '更新失败', 'error')
        
        # 处理密码修改
        elif 'change_password' in request.form and change_password_form.validate_on_submit():
            # 准备密码修改数据
            password_data = {
                'current_password': change_password_form.current_password.data,
                'new_password': change_password_form.new_password.data
            }
            
            # 调用API修改密码
            response = api_request('/users/password', method='PUT', data=password_data)
            success, message = handle_api_response(response, success_message='密码修改成功')
            
            if success:
                flash(message, 'success')
                change_password_form = ChangePasswordForm()  # 重置表单
            else:
                flash(message or '密码修改失败', 'error')
        
        # 处理表单错误
        elif profile_form.errors or change_password_form.errors:
            for form in [profile_form, change_password_form]:
                for field, errors in form.errors.items():
                    for error in errors:
                        flash(f'{form._fields[field].label.text}：{error}', 'error')
    
    return render_template('auth/profile.html', user=user, profile_form=profile_form, change_password_form=change_password_form)