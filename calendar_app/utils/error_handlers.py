from flask import jsonify
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def register_error_handlers(app):
    """注册错误处理器"""
    
    @app.errorhandler(400)
    def bad_request(error):
        """处理400错误"""
        logger.warning(f'Bad Request: {str(error)}')
        return jsonify({
            'message': '请求参数错误',
            'error': str(error)
        }), 400
    
    @app.errorhandler(401)
    def unauthorized(error):
        """处理401错误"""
        logger.warning(f'Unauthorized: {str(error)}')
        return jsonify({
            'message': '未授权访问',
            'error': '请先登录'
        }), 401
    
    @app.errorhandler(403)
    def forbidden(error):
        """处理403错误"""
        logger.warning(f'Forbidden: {str(error)}')
        return jsonify({
            'message': '禁止访问',
            'error': '您没有权限执行此操作'
        }), 403
    
    @app.errorhandler(404)
    def not_found(error):
        """处理404错误"""
        logger.warning(f'Not Found: {str(error)}')
        return jsonify({
            'message': '资源不存在',
            'error': str(error)
        }), 404
    
    @app.errorhandler(405)
    def method_not_allowed(error):
        """处理405错误"""
        logger.warning(f'Method Not Allowed: {str(error)}')
        return jsonify({
            'message': '不支持的请求方法',
            'error': str(error)
        }), 405
    
    @app.errorhandler(413)
    def payload_too_large(error):
        """处理413错误（文件过大）"""
        logger.warning(f'Payload Too Large: {str(error)}')
        return jsonify({
            'message': '请求体过大',
            'error': '文件大小超过限制'
        }), 413
    
    @app.errorhandler(500)
    def internal_server_error(error):
        """处理500错误"""
        logger.error(f'Internal Server Error: {str(error)}', exc_info=True)
        return jsonify({
            'message': '服务器内部错误',
            'error': '服务器处理请求时发生错误'
        }), 500
    
    @app.errorhandler(Exception)
    def handle_exception(error):
        """处理所有未捕获的异常"""
        logger.critical(f'Uncaught Exception: {str(error)}', exc_info=True)
        return jsonify({
            'message': '服务器错误',
            'error': '发生了未预期的错误'
        }), 500