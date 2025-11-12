# macOS风格日历应用

一个基于Flask框架开发的模拟macOS日历功能的Web应用。

## 功能特性

- **日历模拟功能**：提供月视图、周视图和日视图切换
- **时间线功能**：可视化时间线组件，支持创建、编辑、删除和查看事件
- **事件管理**：支持添加标题、描述、开始/结束时间、优先级等属性
- **附件管理**：支持上传、预览和删除多种类型的附件文件
- **用户认证与授权**：确保数据安全性
- **Redis缓存**：提升系统响应速度

## 技术栈

- **后端**：Flask 3.0.0
- **数据库**：MySQL 8.0
- **缓存**：Redis 6.2
- **认证**：JWT (JSON Web Tokens)
- **容器化**：Docker & Docker Compose

## 快速开始

### 1. 环境要求

- Docker
- Docker Compose

### 2. 安装步骤

1. **克隆项目**

```bash
git clone <repository-url>
cd calendar
```

2. **配置环境变量**

复制`.env.example`文件为`.env`并根据需要修改配置：

```bash
cp .env.example .env
```

3. **使用Docker Compose启动**

```bash
docker-compose up -d --build
```

这将启动三个容器：
- Flask应用服务 (端口5000)
- MySQL数据库 (端口3306)
- Redis缓存 (端口6379)

4. **数据库初始化**

数据库表结构会在MySQL容器启动时自动通过`init_db/init.sql`脚本初始化。

## UI使用说明

### 登录页面
- **URL**: `/login`
- **功能**: 用户登录入口，输入用户名和密码进行身份验证
- **使用方法**: 
  1. 输入注册时的用户名和密码
  2. 点击"登录"按钮
  3. 登录成功后会自动跳转到事件列表页面

### 事件列表页面
- **URL**: `/events_list`
- **功能**: 显示用户的所有事件，支持搜索和分页
- **使用方法**:
  - 使用搜索框可以按关键词搜索事件
  - 点击事件标题可以查看事件详情
  - 点击"创建事件"按钮跳转到创建事件页面
  - 点击"日历视图"按钮切换到日历视图页面
  - 使用分页控件浏览更多事件

### 日历视图页面
- **URL**: `/calendar`
- **功能**: 提供月视图、周视图和日视图的日历展示
- **使用方法**:
  - 使用顶部切换按钮在月视图、周视图和日视图之间切换
  - 使用左右箭头切换不同时间段
  - 点击"今天"按钮快速返回当前日期
  - 点击日历中的事件可以查看详情
  - 点击"返回事件列表"按钮返回事件列表页面

### 创建事件页面
- **URL**: `/events/create`
- **功能**: 创建新的日历事件
- **使用方法**:
  - 填写事件标题、描述、开始/结束时间等信息
  - 设置事件优先级、是否全天事件和位置
  - 点击"保存"按钮创建事件
  - 点击"取消"按钮返回事件列表

### 事件详情页面
- **URL**: `/events/<event_id>`
- **功能**: 查看事件的详细信息，管理事件相关操作
- **使用方法**:
  - 查看事件的完整信息
  - 点击"编辑"按钮修改事件
  - 点击"删除"按钮删除事件
  - 点击"管理附件"按钮查看和管理事件附件
  - 查看关联的附件列表（如果有）

### 编辑事件页面
- **URL**: `/events/<event_id>/edit`
- **功能**: 修改现有事件的信息
- **使用方法**:
  - 修改需要更新的字段
  - 点击"保存"按钮提交修改
  - 点击"取消"按钮返回事件详情

### 附件管理页面
- **URL**: `/events/<event_id>/attachments`
- **功能**: 管理事件的附件文件
- **使用方法**:
  - 使用文件选择器上传新附件
  - 支持批量上传多个附件
  - 文件类型限制：图片、文档、PDF、ZIP和RAR文件
  - 文件大小限制：单个文件最大5MB
  - 点击文件名可以预览附件内容
  - 点击"下载"按钮下载附件
  - 点击"删除"按钮删除附件

### 错误处理和用户反馈
- **成功消息**: 绿色提示条，显示操作成功的信息
- **错误消息**: 红色提示条，显示操作失败或验证错误的信息
- **表单验证**: 输入验证错误会在对应字段下方显示错误提示
- **错误页面**: 对于未找到的资源或服务器错误，会显示友好的错误页面

## API文档

### 认证相关

#### 用户注册
- **URL**: `/api/auth/register`
- **方法**: `POST`
- **请求体**:
```json
{
  "username": "testuser",
  "email": "test@example.com",
  "password": "password123"
}
```

#### 用户登录
- **URL**: `/api/auth/login`
- **方法**: `POST`
- **请求体**:
```json
{
  "username": "testuser",
  "password": "password123"
}
```

#### 获取用户信息
- **URL**: `/api/auth/profile`
- **方法**: `GET`
- **认证**: 需要在请求头中携带JWT令牌

### 事件相关

#### 创建事件
- **URL**: `/api/events/`
- **方法**: `POST`
- **认证**: JWT
- **请求体**:
```json
{
  "title": "会议",
  "description": "项目讨论",
  "start_time": "2024-01-01T10:00:00",
  "end_time": "2024-01-01T11:00:00",
  "priority": 1,
  "is_all_day": false,
  "location": "会议室A"
}
```

#### 获取事件列表
- **URL**: `/api/events/`
- **方法**: `GET`
- **认证**: JWT
- **查询参数**:
  - `start_date`: 开始日期 (ISO格式)
  - `end_date`: 结束日期 (ISO格式)
  - `page`: 页码 (默认1)
  - `per_page`: 每页数量 (默认20)

#### 获取事件详情
- **URL**: `/api/events/<event_id>`
- **方法**: `GET`
- **认证**: JWT

#### 更新事件
- **URL**: `/api/events/<event_id>`
- **方法**: `PUT`
- **认证**: JWT
- **请求体**: 与创建事件相同（只包含需要更新的字段）

#### 删除事件
- **URL**: `/api/events/<event_id>`
- **方法**: `DELETE`
- **认证**: JWT

### 附件相关

#### 上传附件
- **URL**: `/api/attachments/`
- **方法**: `POST`
- **认证**: JWT
- **表单数据**:
  - `event_id`: 事件ID
  - `file`: 要上传的文件

#### 下载附件
- **URL**: `/api/attachments/<attachment_id>/download`
- **方法**: `GET`
- **认证**: JWT

#### 预览附件
- **URL**: `/api/attachments/<attachment_id>/preview`
- **方法**: `GET`
- **认证**: JWT

#### 删除附件
- **URL**: `/api/attachments/<attachment_id>`
- **方法**: `DELETE`
- **认证**: JWT

#### 获取事件的所有附件
- **URL**: `/api/attachments/event/<event_id>`
- **方法**: `GET`
- **认证**: JWT

## 项目结构

```
calendar/
├── calendar_app/              # 主应用目录
│   ├── __init__.py            # 应用初始化
│   ├── app.py                 # 应用入口
│   ├── models/                # 数据模型
│   │   ├── __init__.py
│   │   ├── user.py            # 用户模型
│   │   ├── event.py           # 事件模型
│   │   └── attachment.py      # 附件模型
│   ├── api/                   # API路由
│   │   ├── __init__.py
│   │   ├── auth.py            # 认证相关API
│   │   ├── events.py          # 事件相关API
│   │   └── attachments.py     # 附件相关API
│   └── utils/                 # 工具函数
│       ├── __init__.py
│       └── error_handlers.py  # 错误处理器
├── tests/                     # 测试文件
│   ├── __init__.py
│   ├── test_auth.py           # 认证测试
│   └── test_events.py         # 事件测试
├── init_db/                   # 数据库初始化
│   └── init.sql               # SQL初始化脚本
├── uploads/                   # 文件上传目录
├── Dockerfile                 # Docker构建文件
├── docker-compose.yml         # Docker Compose配置
├── requirements.txt           # Python依赖
├── .env.example               # 环境变量示例
├── .env                       # 环境变量配置
└── README.md                  # 项目说明
```

## 运行测试

```bash
# 安装开发依赖
pip install -r requirements.txt

# 运行测试
pytest

# 运行测试并生成覆盖率报告
pytest --cov=calendar_app
```

## 安全注意事项

1. 请确保在生产环境中修改默认的密钥和密码
2. 定期更新依赖包以修复安全漏洞
3. 配置适当的CORS策略
4. 考虑使用HTTPS

## 许可证

MIT License