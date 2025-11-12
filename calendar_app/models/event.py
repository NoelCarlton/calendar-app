from calendar_app import db
from datetime import datetime

class Event(db.Model):
    """事件模型"""
    __tablename__ = 'events'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    start_time = db.Column(db.DateTime, nullable=False, index=True)
    end_time = db.Column(db.DateTime, nullable=False, index=True)
    priority = db.Column(db.Integer, default=0)  # 0: 低, 1: 中, 2: 高
    is_all_day = db.Column(db.Boolean, default=False)
    location = db.Column(db.String(200))
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    attachments = db.relationship('Attachment', backref='event', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        """转换为字典格式"""
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'start_time': self.start_time.isoformat(),
            'end_time': self.end_time.isoformat(),
            'priority': self.priority,
            'is_all_day': self.is_all_day,
            'location': self.location,
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'attachment_count': len(self.attachments)
        }
    
    def to_dict_with_attachments(self):
        """转换为包含附件信息的字典格式"""
        data = self.to_dict()
        data['attachments'] = [attachment.to_dict() for attachment in self.attachments]
        return data