"""用户界面模块，负责提供Web界面"""

from flask import Blueprint, Response

# 创建UI Blueprint
ui_bp = Blueprint('ui', __name__, template_folder='../templates', static_folder='../static', static_url_path='/static')

# 添加Vite client处理路由，防止404错误
@ui_bp.route('/@vite/client')
def vite_client():
    # 返回204 No Content，避免404错误
    return Response('', status=204)

# 导入视图函数，确保路由被注册
from calendar_app.ui import auth_views, event_views, attachment_views