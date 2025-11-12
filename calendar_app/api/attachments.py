from flask import Blueprint, request, jsonify, send_file, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from calendar_app import db
from calendar_app.models.event import Event
from calendar_app.models.attachment import Attachment
import os
import uuid
import mimetypes
from datetime import datetime
import shutil

# 创建附件蓝图
attachments_bp = Blueprint('attachments', __name__)

@attachments_bp.route('/', methods=['POST'])
@jwt_required()
def upload_attachment():
    """上传附件"""
    try:
        # 获取当前用户ID
        current_user_id = get_jwt_identity()
        
        # 获取事件ID
        event_id = request.form.get('event_id')
        if not event_id:
            return jsonify({'message': '缺少事件ID'}), 400
        
        # 验证事件是否存在且属于当前用户
        event = Event.query.filter_by(id=event_id, created_by=current_user_id).first()
        if not event:
            return jsonify({'message': '事件不存在或无权访问'}), 404
        
        # 检查是否有文件上传
        if 'file' not in request.files:
            return jsonify({'message': '请选择要上传的文件'}), 400
        
        file = request.files['file']
        
        # 检查文件名是否为空
        if file.filename == '':
            return jsonify({'message': '请选择有效的文件'}), 400
        
        # 检查文件类型是否允许
        allowed_extensions = current_app.config.get('ALLOWED_EXTENSIONS', '').split(',')
        if allowed_extensions:
            file_extension = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else ''
            if file_extension not in allowed_extensions:
                return jsonify({'message': f'不支持的文件类型，允许的类型: {allowed_extensions}'}), 400
        
        # 创建唯一文件名
        unique_filename = str(uuid.uuid4())
        if '.' in file.filename:
            unique_filename += '.' + file.filename.rsplit('.', 1)[1].lower()
        
        # 确保上传目录存在
        upload_folder = current_app.config['UPLOAD_FOLDER']
        os.makedirs(upload_folder, exist_ok=True)
        
        # 保存文件
        file_path = os.path.join(upload_folder, unique_filename)
        file.save(file_path)
        
        # 获取文件信息
        file_size = os.path.getsize(file_path)
        
        # 检测MIME类型
        mime_type, _ = mimetypes.guess_type(file_path)
        if not mime_type:
            mime_type = 'application/octet-stream'
        
        # 创建附件记录
        attachment = Attachment(
            filename=unique_filename,
            original_filename=file.filename,
            file_path=file_path,
            file_size=file_size,
            mime_type=mime_type,
            event_id=event_id
        )
        
        # 保存到数据库
        db.session.add(attachment)
        db.session.commit()
        
        return jsonify({'message': '文件上传成功', 'attachment': attachment.to_dict()}), 201
        
    except Exception as e:
        db.session.rollback()
        # 清理可能已保存的文件
        if 'file_path' in locals() and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except:
                pass
        return jsonify({'message': '文件上传失败', 'error': str(e)}), 500

@attachments_bp.route('/<int:attachment_id>/download', methods=['GET'])
@jwt_required()
def download_attachment(attachment_id):
    """下载附件"""
    try:
        # 获取当前用户ID
        current_user_id = get_jwt_identity()
        
        # 查询附件并验证权限
        attachment = Attachment.query.join(Event).filter(
            Attachment.id == attachment_id,
            Event.created_by == current_user_id
        ).first()
        
        if not attachment:
            return jsonify({'message': '附件不存在或无权访问'}), 404
        
        # 检查文件是否存在
        if not os.path.exists(attachment.file_path):
            return jsonify({'message': '文件已丢失'}), 404
        
        # 发送文件
        return send_file(
            attachment.file_path,
            as_attachment=True,
            download_name=attachment.original_filename,
            mimetype=attachment.mime_type
        )
        
    except Exception as e:
        return jsonify({'message': '文件下载失败', 'error': str(e)}), 500

@attachments_bp.route('/<int:attachment_id>/preview', methods=['GET'])
@jwt_required()
def preview_attachment(attachment_id):
    """预览附件（浏览器可直接显示的文件类型）"""
    try:
        # 获取当前用户ID
        current_user_id = get_jwt_identity()
        
        # 查询附件并验证权限
        attachment = Attachment.query.join(Event).filter(
            Attachment.id == attachment_id,
            Event.created_by == current_user_id
        ).first()
        
        if not attachment:
            return jsonify({'message': '附件不存在或无权访问'}), 404
        
        # 检查文件是否存在
        if not os.path.exists(attachment.file_path):
            return jsonify({'message': '文件已丢失'}), 404
        
        # 检查MIME类型是否支持预览
        previewable_mimes = ['image/', 'text/', 'application/pdf']
        if not any(mime_type in attachment.mime_type for mime_type in previewable_mimes):
            return jsonify({'message': '不支持预览此文件类型'}), 400
        
        # 发送文件用于预览
        return send_file(
            attachment.file_path,
            as_attachment=False,
            mimetype=attachment.mime_type
        )
        
    except Exception as e:
        return jsonify({'message': '文件预览失败', 'error': str(e)}), 500

@attachments_bp.route('/<int:attachment_id>', methods=['DELETE'])
@jwt_required()
def delete_attachment(attachment_id):
    """删除附件"""
    try:
        # 获取当前用户ID
        current_user_id = get_jwt_identity()
        
        # 查询附件并验证权限
        attachment = Attachment.query.join(Event).filter(
            Attachment.id == attachment_id,
            Event.created_by == current_user_id
        ).first()
        
        if not attachment:
            return jsonify({'message': '附件不存在或无权访问'}), 404
        
        # 记录文件路径以便删除
        file_path = attachment.file_path
        
        # 从数据库删除
        db.session.delete(attachment)
        db.session.commit()
        
        # 删除实际文件
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except:
                pass
        
        return jsonify({'message': '附件删除成功'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': '附件删除失败', 'error': str(e)}), 500

@attachments_bp.route('/event/<int:event_id>', methods=['GET'])
@jwt_required()
def get_event_attachments(event_id):
    """获取事件的所有附件"""
    try:
        # 获取当前用户ID
        current_user_id = get_jwt_identity()
        
        # 验证事件是否存在且属于当前用户
        event = Event.query.filter_by(id=event_id, created_by=current_user_id).first()
        if not event:
            return jsonify({'message': '事件不存在或无权访问'}), 404
        
        # 获取附件列表
        attachments = Attachment.query.filter_by(event_id=event_id).all()
        attachments_data = [attachment.to_dict() for attachment in attachments]
        
        return jsonify({'attachments': attachments_data, 'count': len(attachments_data)}), 200
        
    except Exception as e:
        return jsonify({'message': '获取附件列表失败', 'error': str(e)}), 500