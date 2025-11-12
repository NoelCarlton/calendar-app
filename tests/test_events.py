import unittest
import json
from datetime import datetime, timedelta
from calendar_app import create_app, db
from calendar_app.models.user import User
from calendar_app.models.event import Event

class EventsTestCase(unittest.TestCase):
    """事件管理测试用例"""
    
    def setUp(self):
        """测试前的设置"""
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.app.config['JWT_SECRET_KEY'] = 'test_secret_key'
        self.client = self.app.test_client()
        
        # 创建测试数据库
        with self.app.app_context():
            db.create_all()
            # 创建测试用户
            self.user = User(username='testuser', email='test@example.com')
            self.user.password = 'password123'
            db.session.add(self.user)
            db.session.commit()
            
            # 登录获取token
            login_response = self.client.post(
                '/api/auth/login',
                data=json.dumps({
                    'username': 'testuser',
                    'password': 'password123'
                }),
                content_type='application/json'
            )
            self.token = json.loads(login_response.data)['access_token']
    
    def tearDown(self):
        """测试后的清理"""
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
    
    def test_create_event(self):
        """测试创建事件"""
        start_time = (datetime.utcnow() + timedelta(days=1)).isoformat()
        end_time = (datetime.utcnow() + timedelta(days=1, hours=2)).isoformat()
        
        response = self.client.post(
            '/api/events/',
            headers={'Authorization': f'Bearer {self.token}'},
            data=json.dumps({
                'title': '测试事件',
                'description': '这是一个测试事件',
                'start_time': start_time,
                'end_time': end_time,
                'priority': 1,
                'is_all_day': False,
                'location': '测试地点'
            }),
            content_type='application/json'
        )
        
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(data['message'], '事件创建成功')
        self.assertEqual(data['event']['title'], '测试事件')
    
    def test_get_events(self):
        """测试获取事件列表"""
        # 创建两个测试事件
        with self.app.app_context():
            event1 = Event(
                title='事件1',
                start_time=datetime.utcnow() + timedelta(days=1),
                end_time=datetime.utcnow() + timedelta(days=1, hours=1),
                created_by=self.user.id
            )
            event2 = Event(
                title='事件2',
                start_time=datetime.utcnow() + timedelta(days=2),
                end_time=datetime.utcnow() + timedelta(days=2, hours=1),
                created_by=self.user.id
            )
            db.session.add_all([event1, event2])
            db.session.commit()
        
        # 获取事件列表
        response = self.client.get(
            '/api/events/',
            headers={'Authorization': f'Bearer {self.token}'}
        )
        
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(data['events']), 2)
        self.assertEqual(data['total'], 2)
    
    def test_get_event(self):
        """测试获取单个事件详情"""
        # 创建测试事件
        with self.app.app_context():
            event = Event(
                title='测试事件',
                description='事件描述',
                start_time=datetime.utcnow() + timedelta(days=1),
                end_time=datetime.utcnow() + timedelta(days=1, hours=1),
                created_by=self.user.id
            )
            db.session.add(event)
            db.session.commit()
            event_id = event.id
        
        # 获取事件详情
        response = self.client.get(
            f'/api/events/{event_id}',
            headers={'Authorization': f'Bearer {self.token}'}
        )
        
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['event']['title'], '测试事件')
        self.assertEqual(data['event']['description'], '事件描述')
    
    def test_update_event(self):
        """测试更新事件"""
        # 创建测试事件
        with self.app.app_context():
            event = Event(
                title='原始事件',
                start_time=datetime.utcnow() + timedelta(days=1),
                end_time=datetime.utcnow() + timedelta(days=1, hours=1),
                created_by=self.user.id
            )
            db.session.add(event)
            db.session.commit()
            event_id = event.id
        
        # 更新事件
        response = self.client.put(
            f'/api/events/{event_id}',
            headers={'Authorization': f'Bearer {self.token}'},
            data=json.dumps({
                'title': '更新后的事件',
                'description': '更新后的描述'
            }),
            content_type='application/json'
        )
        
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['message'], '事件更新成功')
        self.assertEqual(data['event']['title'], '更新后的事件')
        self.assertEqual(data['event']['description'], '更新后的描述')
    
    def test_delete_event(self):
        """测试删除事件"""
        # 创建测试事件
        with self.app.app_context():
            event = Event(
                title='测试事件',
                start_time=datetime.utcnow() + timedelta(days=1),
                end_time=datetime.utcnow() + timedelta(days=1, hours=1),
                created_by=self.user.id
            )
            db.session.add(event)
            db.session.commit()
            event_id = event.id
        
        # 删除事件
        response = self.client.delete(
            f'/api/events/{event_id}',
            headers={'Authorization': f'Bearer {self.token}'}
        )
        
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['message'], '事件删除成功')
        
        # 验证事件已删除
        response = self.client.get(
            f'/api/events/{event_id}',
            headers={'Authorization': f'Bearer {self.token}'}
        )
        self.assertEqual(response.status_code, 404)

if __name__ == '__main__':
    unittest.main()