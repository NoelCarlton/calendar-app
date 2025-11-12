import unittest
import json
from calendar_app import create_app, db
from calendar_app.models.user import User

class AuthTestCase(unittest.TestCase):
    """认证测试用例"""
    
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
    
    def tearDown(self):
        """测试后的清理"""
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
    
    def test_register(self):
        """测试用户注册"""
        response = self.client.post(
            '/api/auth/register',
            data=json.dumps({
                'username': 'testuser',
                'email': 'test@example.com',
                'password': 'password123'
            }),
            content_type='application/json'
        )
        
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(data['message'], '注册成功')
        self.assertEqual(data['user']['username'], 'testuser')
        self.assertEqual(data['user']['email'], 'test@example.com')
    
    def test_register_existing_username(self):
        """测试注册已存在的用户名"""
        # 先注册一个用户
        with self.app.app_context():
            user = User(username='testuser', email='test1@example.com')
            user.password = 'password123'
            db.session.add(user)
            db.session.commit()
        
        # 再次尝试使用相同用户名注册
        response = self.client.post(
            '/api/auth/register',
            data=json.dumps({
                'username': 'testuser',
                'email': 'test2@example.com',
                'password': 'password456'
            }),
            content_type='application/json'
        )
        
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(data['message'], '用户名已存在')
    
    def test_login(self):
        """测试用户登录"""
        # 先注册一个用户
        with self.app.app_context():
            user = User(username='testuser', email='test@example.com')
            user.password = 'password123'
            db.session.add(user)
            db.session.commit()
        
        # 登录
        response = self.client.post(
            '/api/auth/login',
            data=json.dumps({
                'username': 'testuser',
                'password': 'password123'
            }),
            content_type='application/json'
        )
        
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['message'], '登录成功')
        self.assertIn('access_token', data)
        self.assertEqual(data['user']['username'], 'testuser')
    
    def test_login_invalid_credentials(self):
        """测试无效的登录凭证"""
        # 先注册一个用户
        with self.app.app_context():
            user = User(username='testuser', email='test@example.com')
            user.password = 'password123'
            db.session.add(user)
            db.session.commit()
        
        # 使用错误的密码登录
        response = self.client.post(
            '/api/auth/login',
            data=json.dumps({
                'username': 'testuser',
                'password': 'wrongpassword'
            }),
            content_type='application/json'
        )
        
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 401)
        self.assertEqual(data['message'], '用户名或密码错误')
    
    def test_get_profile(self):
        """测试获取用户个人信息"""
        # 先注册一个用户
        with self.app.app_context():
            user = User(username='testuser', email='test@example.com')
            user.password = 'password123'
            db.session.add(user)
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
        
        token = json.loads(login_response.data)['access_token']
        
        # 获取个人信息
        response = self.client.get(
            '/api/auth/profile',
            headers={'Authorization': f'Bearer {token}'}
        )
        
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['user']['username'], 'testuser')
        self.assertEqual(data['user']['email'], 'test@example.com')

if __name__ == '__main__':
    unittest.main()