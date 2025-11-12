from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from flask_wtf.csrf import CSRFProtect
import redis
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 初始化数据库
db = SQLAlchemy()
# 初始化数据库迁移工具
migrate = Migrate()
# 初始化JWT管理器
jwt = JWTManager()
# 初始化CSRF保护
csrf = CSRFProtect()
# 初始化Redis客户端
redis_client = None

def create_app():
    """创建Flask应用实例"""
    app = Flask(__name__)
    
    # 配置应用
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///calendar.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY')
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = int(os.getenv('JWT_ACCESS_TOKEN_EXPIRES')) * 3600  # 转换为秒
    app.config['UPLOAD_FOLDER'] = os.getenv('UPLOAD_FOLDER')
    app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB
    
    # 初始化Redis客户端
    global redis_client
    redis_client = redis.from_url(os.getenv('REDIS_URL'), decode_responses=True)
    
    # 初始化扩展
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    csrf.init_app(app)
    CORS(app)
    
    # 创建上传文件夹
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    # 注册蓝图
    from calendar_app.api.auth import auth_bp
    from calendar_app.api.events import events_bp
    from calendar_app.api.attachments import attachments_bp
    
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(events_bp, url_prefix='/api/events')
    app.register_blueprint(attachments_bp, url_prefix='/api/attachments')
    
    # 注册UI Blueprint
    from calendar_app.ui import ui_bp
    app.register_blueprint(ui_bp)
    
    # 错误处理
    from calendar_app.utils.error_handlers import register_error_handlers
    register_error_handlers(app)
    
    return app