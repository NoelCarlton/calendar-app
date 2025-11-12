"""附件管理相关的UI视图函数"""

from flask import render_template, redirect, url_for, request, flash, send_file, jsonify, Response
from calendar_app.ui import ui_bp
from calendar_app.ui.forms import AttachmentForm
from calendar_app.ui.utils import api_request, login_required, handle_api_response, get_file_info, format_file_size
import io


@ui_bp.route('/events/<int:event_id>/attachments')
@login_required
def event_attachments(event_id):
    """查看事件的所有附件"""
    form = AttachmentForm()
    
    try:
        # 获取事件信息
        event_response = api_request(f'/events/{event_id}')
        
        if not event_response or 'event' not in event_response:
            flash(event_response.get('error', '获取事件信息失败') if event_response else '获取事件信息失败', 'error')
            return redirect(url_for('ui.events_list'))
        
        event_data = event_response['event']
        
        # 获取附件列表
        attachments_response = api_request(f'/events/{event_id}/attachments')
        
        attachments = []
        if attachments_response and 'attachments' in attachments_response:
            attachments = attachments_response['attachments']
            # 格式化文件大小
            for attachment in attachments:
                attachment['formatted_size'] = format_file_size(attachment.get('size', 0))
        
        return render_template('attachments/list.html', 
                              event=event_data, 
                              attachments=attachments,
                              form=form)
    except Exception as e:
        flash(f'获取附件列表失败: {str(e)}', 'error')
        return redirect(url_for('ui.event_detail', event_id=event_id))


@ui_bp.route('/events/<int:event_id>/attachments/upload', methods=['GET', 'POST'])
@login_required
def upload_attachment(event_id):
    """上传附件到事件"""
    form = AttachmentForm()
    
    if form.validate_on_submit():
        try:
            # 获取文件信息
            file_info = get_file_info(form.file.data)
            
            # 准备文件数据
            files = {
                'file': (file_info['filename'], form.file.data.stream, file_info['mime_type'])
            }
            
            data = {
                'description': form.description.data or ''
            }
            
            # 调用API上传附件
            response = api_request(f'/events/{event_id}/attachments', method='POST', files=files, data=data)
            success, message = handle_api_response(response, success_message='附件上传成功')
            
            if success:
                flash(message, 'success')
            else:
                flash(message or '附件上传失败', 'error')
        except Exception as e:
            flash(f'附件上传失败: {str(e)}', 'error')
    
    # 处理表单错误
    elif form.errors:
        for field, errors in form.errors.items():
            for error in errors:
                flash(f'{form._fields[field].label.text}：{error}', 'error')
    
    # 重定向回事件详情页
    return redirect(url_for('ui.event_detail', event_id=event_id))


@ui_bp.route('/attachments/<int:attachment_id>/download')
@login_required
def download_attachment(attachment_id):
    """下载附件"""
    try:
        # 调用API获取附件数据
        response = api_request(f'/attachments/{attachment_id}/download', stream=True)
        
        if isinstance(response, dict) and 'error' in response:
            flash(response['error'], 'error')
            return redirect(request.referrer or url_for('ui.events_list'))
        
        # 从响应头获取文件名和内容类型
        headers = response.headers if hasattr(response, 'headers') else {}
        content_disposition = headers.get('Content-Disposition', '')
        content_type = headers.get('Content-Type', 'application/octet-stream')
        
        # 提取文件名
        filename = 'attachment'
        if 'filename=' in content_disposition:
            filename = content_disposition.split('filename=')[1].strip('"')
        
        # 获取文件内容
        if hasattr(response, 'content'):
            file_data = io.BytesIO(response.content)
        else:
            # 如果是直接返回的数据字典
            import base64
            file_data = io.BytesIO(base64.b64decode(response.get('file_data', b'')))
            filename = response.get('filename', filename)
            content_type = response.get('content_type', content_type)
        
        # 发送文件
        return send_file(
            file_data,
            mimetype=content_type,
            as_attachment=True,
            download_name=filename
        )
    except Exception as e:
        flash(f'下载附件失败: {str(e)}', 'error')
        return redirect(request.referrer or url_for('ui.events_list'))


@ui_bp.route('/attachments/<int:attachment_id>/view')
@login_required
def view_attachment(attachment_id):
    """在线查看附件（适用于图片、PDF等）"""
    try:
        # 首先获取附件信息
        info_response = api_request(f'/attachments/{attachment_id}')
        
        if not info_response or 'attachment' not in info_response:
            flash(info_response.get('error', '获取附件信息失败') if info_response else '获取附件信息失败', 'error')
            return redirect(request.referrer or url_for('ui.events_list'))
        
        attachment = info_response['attachment']
        content_type = attachment.get('content_type', 'application/octet-stream')
        
        # 获取附件数据
        response = api_request(f'/attachments/{attachment_id}/download', stream=True)
        
        if isinstance(response, dict) and 'error' in response:
            flash(response['error'], 'error')
            return redirect(request.referrer or url_for('ui.events_list'))
        
        # 获取文件内容
        if hasattr(response, 'content'):
            file_data = io.BytesIO(response.content)
        else:
            import base64
            file_data = io.BytesIO(base64.b64decode(response.get('file_data', b'')))
        
        # 发送文件用于预览
        return send_file(
            file_data,
            mimetype=content_type,
            as_attachment=False,
            download_name=attachment.get('filename', 'attachment')
        )
    except Exception as e:
        flash(f'查看附件失败: {str(e)}', 'error')
        return redirect(request.referrer or url_for('ui.events_list'))


@ui_bp.route('/attachments/<int:attachment_id>/delete', methods=['POST'])
@login_required
def delete_attachment(attachment_id):
    """删除附件"""
    try:
        # 先获取附件信息，以便知道删除后重定向到哪个事件
        info_response = api_request(f'/attachments/{attachment_id}')
        event_id = None
        
        if info_response and 'attachment' in info_response:
            event_id = info_response['attachment'].get('event_id')
        
        # 调用API删除附件
        response = api_request(f'/attachments/{attachment_id}', method='DELETE')
        success, message = handle_api_response(response, success_message='附件删除成功')
        
        if success:
            flash(message, 'success')
        else:
            flash(message or '附件删除失败', 'error')
        
        # 重定向到事件详情页或事件列表
        if event_id:
            return redirect(url_for('ui.event_detail', event_id=event_id))
        else:
            return redirect(request.referrer or url_for('ui.events_list'))
    except Exception as e:
        flash(f'删除附件失败: {str(e)}', 'error')
        return redirect(request.referrer or url_for('ui.events_list'))

@ui_bp.route('/api/attachments/upload-preview', methods=['POST'])
@login_required
def attachment_preview():
    """附件上传前的预览功能"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': '未找到文件'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': '未选择文件'}), 400
        
        # 获取文件信息
        file_info = get_file_info(file)
        file_info['formatted_size'] = format_file_size(file_info['size'])
        
        # 重置文件指针
        file.seek(0)
        
        return jsonify({
            'success': True,
            'file_info': file_info
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500