from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from calendar_app import db, csrf
from calendar_app.models.user import User
from datetime import timedelta

# 创建认证蓝图
auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['POST'])
@csrf.exempt  # 为注册API添加CSRF保护豁免
def register():
    """用户注册"""
    try:
        data = request.get_json()
        
        # 验证输入
        if not data or not data.get('username') or not data.get('email') or not data.get('password'):
            return jsonify({'message': '缺少必要的注册信息'}), 400
        
        # 检查用户名是否已存在
        if User.query.filter_by(username=data['username']).first():
            return jsonify({'message': '用户名已存在'}), 409
        
        # 检查邮箱是否已存在
        if User.query.filter_by(email=data['email']).first():
            return jsonify({'message': '邮箱已被注册'}), 409
        
        # 创建新用户
        user = User(
            username=data['username'],
            email=data['email']
        )
        user.password = data['password']
        
        # 保存到数据库
        db.session.add(user)
        db.session.commit()
        
        return jsonify({'message': '注册成功', 'user': user.to_dict()}), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': '注册失败', 'error': str(e)}), 500

@auth_bp.route('/login', methods=['POST'])
@csrf.exempt  # 为登录API添加CSRF保护豁免
def login():
    """用户登录"""
    try:
        data = request.get_json()
        
        # 验证输入
        if not data or not data.get('username') or not data.get('password'):
            return jsonify({'message': '请输入用户名和密码'}), 400
        
        # 查找用户
        user = User.query.filter_by(username=data['username']).first()
        
        # 验证用户和密码
        if not user or not user.verify_password(data['password']):
            return jsonify({'message': '用户名或密码错误'}), 401
        
        # 创建访问令牌
        access_token = create_access_token(identity=user.id)
        
        return jsonify({
            'message': '登录成功',
            'access_token': access_token,
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'message': '登录失败', 'error': str(e)}), 500

@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """获取当前登录用户信息（兼容'/me'端点）"""
    try:
        # 获取当前用户ID
        current_user_id = get_jwt_identity()
        
        # 查找用户
        user = User.query.get(current_user_id)
        
        if not user:
            return jsonify({'message': '用户不存在'}), 404
        
        return jsonify({'user': user.to_dict()}), 200
        
    except Exception as e:
        return jsonify({'message': '获取用户信息失败', 'error': str(e)}), 500

@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    """获取用户个人信息"""
    try:
        # 获取当前用户ID
        current_user_id = get_jwt_identity()
        
        # 查找用户
        user = User.query.get(current_user_id)
        
        if not user:
            return jsonify({'message': '用户不存在'}), 404
        
        return jsonify({'user': user.to_dict()}), 200
        
    except Exception as e:
        return jsonify({'message': '获取用户信息失败', 'error': str(e)}), 500

@auth_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    """更新用户个人信息"""
    try:
        # 获取当前用户ID
        current_user_id = get_jwt_identity()
        
        # 查找用户
        user = User.query.get(current_user_id)
        
        if not user:
            return jsonify({'message': '用户不存在'}), 404
        
        data = request.get_json()
        
        # 更新用户信息
        if 'email' in data and data['email'] != user.email:
            # 检查邮箱是否已被其他用户使用
            if User.query.filter_by(email=data['email']).first():
                return jsonify({'message': '邮箱已被其他用户使用'}), 409
            user.email = data['email']
        
        if 'password' in data:
            user.password = data['password']
        
        # 保存更新
        db.session.commit()
        
        return jsonify({'message': '个人信息更新成功', 'user': user.to_dict()}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': '更新失败', 'error': str(e)}), 500