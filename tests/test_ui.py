import unittest
import json
from datetime import datetime, timedelta
from io import BytesIO
from calendar_app import create_app, db
from calendar_app.models.user import User
from calendar_app.models.event import Event

class UITestCase(unittest.TestCase):
    """UI组件测试用例"""
    
    def setUp(self):
        """测试前的设置"""
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.app.config['JWT_SECRET_KEY'] = 'test_secret_key'
        self.app.config['WTF_CSRF_ENABLED'] = False  # 测试时禁用CSRF
        self.client = self.app.test_client()
        
        # 创建测试数据库
        with self.app.app_context():
            db.create_all()
            # 创建测试用户
            self.user = User(username='testuser', email='test@example.com')
            self.user.password = 'password123'
            db.session.add(self.user)
            db.session.commit()
    
    def tearDown(self):
        """测试后的清理"""
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
    
    def login(self, username='testuser', password='password123'):
        """辅助方法：用户登录"""
        return self.client.post(
            '/login',
            data={
                'username': username,
                'password': password
            },
            follow_redirects=True
        )
    
    def test_home_page(self):
        """测试首页访问"""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 302)  # 未登录应该重定向到登录页
        
        # 登录后再访问
        self.login()
        response = self.client.get('/')
        self.assertEqual(response.status_code, 302)  # 登录后重定向到事件列表
    
    def test_events_list_route(self):
        """测试事件列表路由"""
        # 未登录访问
        response = self.client.get('/events_list')
        self.assertEqual(response.status_code, 302)  # 应该重定向到登录页
        
        # 登录后访问
        self.login()
        response = self.client.get('/events_list')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'事件列表', response.data)
    
    def test_event_detail_route(self):
        """测试事件详情路由"""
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
            self.event_id = event.id
        
        # 登录后访问
        self.login()
        response = self.client.get(f'/events/{self.event_id}')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'测试事件', response.data)
    
    def test_calendar_view_route(self):
        """测试日历视图路由"""
        # 登录后访问
        self.login()
        response = self.client.get('/calendar')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'日历视图', response.data)
    
    def test_event_creation_form(self):
        """测试创建事件表单"""
        self.login()
        
        # 访问创建事件页面
        response = self.client.get('/events/create')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'创建事件', response.data)
        
        # 提交有效的表单数据
        start_date = (datetime.utcnow() + timedelta(days=1)).strftime('%Y-%m-%d')
        start_time = '10:00'
        end_date = (datetime.utcnow() + timedelta(days=1)).strftime('%Y-%m-%d')
        end_time = '12:00'
        
        response = self.client.post(
            '/events/create',
            data={
                'title': '新测试事件',
                'description': '创建事件测试',
                'start_date': start_date,
                'start_time': start_time,
                'end_date': end_date,
                'end_time': end_time,
                'priority': 1,
                'is_all_day': 'False',
                'location': '测试地点'
            },
            follow_redirects=True
        )
        
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'事件列表', response.data)  # 应该重定向到事件列表
    
    def test_event_creation_form_validation(self):
        """测试创建事件表单验证"""
        self.login()
        
        # 提交无效的数据（标题为空）
        response = self.client.post(
            '/events/create',
            data={
                'title': '',  # 空标题
                'description': '创建事件测试',
                'start_date': (datetime.utcnow() + timedelta(days=1)).strftime('%Y-%m-%d'),
                'start_time': '10:00',
                'end_date': (datetime.utcnow() + timedelta(days=1)).strftime('%Y-%m-%d'),
                'end_time': '12:00'
            },
            follow_redirects=True
        )
        
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'创建事件', response.data)  # 应该返回创建事件页面
    
    def test_attachment_management_route(self):
        """测试附件管理路由"""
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
            self.event_id = event.id
        
        # 登录后访问附件管理页面
        self.login()
        response = self.client.get(f'/events/{self.event_id}/attachments')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'附件管理', response.data)
    
    def test_search_events(self):
        """测试搜索事件功能"""
        # 登录
        self.login()
        
        # 提交搜索表单
        response = self.client.post(
            '/events/search',
            data={
                'search_term': '测试'
            },
            follow_redirects=True
        )
        
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'事件列表', response.data)

if __name__ == '__main__':
    unittest.main()