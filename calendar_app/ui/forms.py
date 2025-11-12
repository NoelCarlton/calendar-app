"""UI模块表单定义，使用WTForms进行表单验证和处理"""
from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed, FileRequired
from wtforms import StringField, PasswordField, SubmitField, BooleanField, TextAreaField, SelectField, IntegerField, DateField, TimeField
from wtforms.validators import DataRequired, Length, Email, EqualTo, Optional, ValidationError
from datetime import datetime, date
from werkzeug.utils import secure_filename
import re
import mimetypes


class LoginForm(FlaskForm):
    """用户登录表单"""
    username = StringField('用户名', validators=[DataRequired(message='用户名不能为空'), Length(min=3, max=50)])
    password = PasswordField('密码', validators=[DataRequired(message='密码不能为空'), Length(min=6)])
    remember = BooleanField('记住我')
    submit = SubmitField('登录')


class RegisterForm(FlaskForm):
    """用户注册表单"""
    username = StringField('用户名', validators=[
        DataRequired(message='用户名不能为空'), 
        Length(min=3, max=50, message='用户名长度应在3-50个字符之间')
    ])
    email = StringField('邮箱', validators=[
        DataRequired(message='邮箱不能为空'), 
        Email(message='请输入有效的邮箱地址'),
        Length(max=120)
    ])
    password = PasswordField('密码', validators=[
        DataRequired(message='密码不能为空'), 
        Length(min=6, message='密码长度至少为6个字符')
    ])
    confirm_password = PasswordField('确认密码', validators=[
        DataRequired(message='请确认密码'), 
        EqualTo('password', message='两次输入的密码不一致')
    ])
    submit = SubmitField('注册')


class ProfileForm(FlaskForm):
    """用户资料编辑表单"""
    full_name = StringField('姓名', validators=[Length(max=100)])
    phone = StringField('电话', validators=[Length(max=20)])
    timezone = SelectField('时区', choices=[
        ('Asia/Shanghai', '中国标准时间 (UTC+8)'),
        ('Asia/Tokyo', '日本标准时间 (UTC+9)'),
        ('America/New_York', '美国东部时间 (UTC-5/UTC-4)'),
        ('Europe/London', '格林威治标准时间 (UTC+0)'),
        ('Europe/Paris', '中欧时间 (UTC+1/UTC+2)')
    ], validators=[Optional()])
    submit = SubmitField('更新资料')


class ChangePasswordForm(FlaskForm):
    """密码修改表单"""
    current_password = PasswordField('当前密码', validators=[DataRequired(message='请输入当前密码')])
    new_password = PasswordField('新密码', validators=[
        DataRequired(message='请输入新密码'), 
        Length(min=6, message='新密码长度至少为6个字符')
    ])
    confirm_new_password = PasswordField('确认新密码', validators=[
        DataRequired(message='请确认新密码'), 
        EqualTo('new_password', message='两次输入的新密码不一致')
    ])
    submit = SubmitField('修改密码')


class EventForm(FlaskForm):
    """事件创建/编辑表单"""
    title = StringField('事件标题', validators=[
        DataRequired(message='事件标题不能为空'), 
        Length(min=1, max=200, message='标题长度应在1-200个字符之间')
    ])
    start_date = DateField('开始日期', validators=[DataRequired(message='开始日期不能为空')])
    start_time = TimeField('开始时间', validators=[DataRequired(message='开始时间不能为空')])
    end_date = DateField('结束日期', validators=[Optional()])
    end_time = TimeField('结束时间', validators=[Optional()])
    priority = SelectField('优先级', choices=[
        ('high', '高优先级'),
        ('medium', '中优先级'),
        ('low', '低优先级')
    ], validators=[DataRequired(message='请选择优先级')])
    status = SelectField('状态', choices=[
        ('pending', '待进行'),
        ('in_progress', '进行中'),
        ('completed', '已完成')
    ], validators=[DataRequired(message='请选择状态')])
    location = StringField('地点', validators=[Length(max=200)])
    description = TextAreaField('描述', validators=[Length(max=1000)])
    is_recurring = BooleanField('重复事件')
    recurrence_type = SelectField('重复频率', choices=[
        ('daily', '每天'),
        ('weekly', '每周'),
        ('monthly', '每月'),
        ('yearly', '每年')
    ], validators=[Optional()])
    recurrence_interval = IntegerField('重复间隔', validators=[
        Optional(),
        DataRequired(message='重复间隔必须为正整数')
    ], default=1)
    recurrence_end_date = DateField('结束日期', validators=[Optional()])
    submit = SubmitField('保存事件')
    
    def validate_end_date(self, field):
        """验证结束日期是否有效"""
        if field.data and self.start_date.data:
            if field.data < self.start_date.data:
                raise ValidationError('结束日期不能早于开始日期')
    
    def validate_end_time(self, field):
        """验证结束时间是否有效"""
        if field.data and self.start_time.data:
            # 如果结束日期与开始日期相同，验证时间
            if (self.end_date.data == self.start_date.data or not self.end_date.data) and \
               field.data <= self.start_time.data:
                raise ValidationError('结束时间必须晚于开始时间')
    
    def validate_recurrence_interval(self, field):
        """验证重复间隔是否有效"""
        if self.is_recurring.data and field.data:
            if field.data < 1:
                raise ValidationError('重复间隔必须大于0')
    
    def validate_recurrence_end_date(self, field):
        """验证重复结束日期是否有效"""
        if self.is_recurring.data and field.data and self.start_date.data:
            if field.data < self.start_date.data:
                raise ValidationError('重复结束日期不能早于开始日期')


class SearchForm(FlaskForm):
    """事件搜索表单"""
    keyword = StringField('关键词', validators=[Optional()])
    priority = SelectField('优先级', choices=[
        ('', '全部优先级'),
        ('high', '高优先级'),
        ('medium', '中优先级'),
        ('low', '低优先级')
    ], validators=[Optional()])
    status = SelectField('状态', choices=[
        ('', '全部状态'),
        ('pending', '待进行'),
        ('in_progress', '进行中'),
        ('completed', '已完成')
    ], validators=[Optional()])
    start_date_from = DateField('开始日期从', validators=[Optional()])
    start_date_to = DateField('开始日期至', validators=[Optional()])
    submit = SubmitField('搜索')
    
    def validate_start_date_to(self, field):
        """验证日期范围是否有效"""
        if field.data and self.start_date_from.data:
            if field.data < self.start_date_from.data:
                raise ValidationError('结束日期不能早于开始日期')


class AttachmentForm(FlaskForm):
    """附件上传表单"""
    file = FileField('附件', validators=[
        FileRequired(),
        FileAllowed(['jpg', 'jpeg', 'png', 'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'txt', 'zip', 'rar'], 
                    '只允许上传常见文件格式')
    ])
    description = StringField('描述', validators=[Length(max=200)])
    submit = SubmitField('上传附件')
    
    def validate_file(self, field):
        """验证文件大小不超过5MB"""
        # 检查文件大小
        if field.data:
            max_size = 5 * 1024 * 1024  # 5MB
            if field.data.content_length > max_size:
                raise ValidationError('文件大小不能超过5MB')


class DateRangeForm(FlaskForm):
    """日期范围选择表单"""
    start_date = DateField('开始日期', validators=[DataRequired(message='开始日期不能为空')])
    end_date = DateField('结束日期', validators=[DataRequired(message='结束日期不能为空')])
    submit = SubmitField('查询')
    
    def validate_end_date(self, field):
        """验证日期范围是否有效"""
        if field.data and self.start_date.data:
            if field.data < self.start_date.data:
                raise ValidationError('结束日期不能早于开始日期')


class ReminderForm(FlaskForm):
    """事件提醒表单"""
    reminder_time = IntegerField('提前提醒时间（分钟）', validators=[
        DataRequired(message='请输入提前提醒时间')
    ])
    reminder_type = SelectField('提醒方式', choices=[
        ('email', '邮件提醒'),
        ('popup', '弹窗提醒')
    ], validators=[DataRequired(message='请选择提醒方式')])
    submit = SubmitField('设置提醒')
    
    def validate_reminder_time(self, field):
        """验证提醒时间是否有效"""
        if field.data < 0:
            raise ValidationError('提醒时间不能为负数')