# 校园二手书智能流转平台

一个基于Python Flask的微信小程序+后台系统，实现校园二手教材的智能流转。

## 功能特性

### 1. OCR智能识别
- 拍摄书籍封面自动识别书名、ISBN、作者、版本等信息
- 集成百度OCR API，支持中文识别
- ISBN自动校验

### 2. 智能定价系统
- 结合书籍新旧程度计算折旧
- 根据出版年份计算时间折旧
- 考虑课程需求和市场供需
- 自动计算建议售价和借阅价格

### 3. 智能匹配系统
- 匹配同专业低年级学生的课程需求
- 基于专业、年级、课程进行智能匹配
- 提供匹配分数和匹配原因

### 4. 推荐系统
- 基于用户历史行为的个性化推荐
- 课程教材推荐
- 热门书籍推荐
- 相似书籍推荐

### 5. 校园快递柜系统
- 无接触交接口
- 快递柜位置管理
- 寄存/取件验证码
- 快递柜使用状态追踪

## 技术架构

### 后端技术栈
- **框架**: Flask 2.3.3
- **数据库**: MySQL + SQLAlchemy ORM
- **认证**: JWT (Flask-JWT-Extended)
- **OCR**: 百度OCR API
- **跨域**: Flask-CORS

### 前端技术栈
- **框架**: 微信小程序原生
- **样式**: 自定义WXSS样式

## 项目结构

```
├── backend/                    # 后端代码
│   ├── app/
│   │   ├── __init__.py        # Flask应用初始化
│   │   ├── models/            # 数据模型
│   │   │   ├── __init__.py
│   │   │   ├── user.py        # 用户模型
│   │   │   ├── book.py        # 书籍模型
│   │   │   ├── course.py      # 课程模型
│   │   │   ├── transaction.py # 交易模型
│   │   │   ├── locker.py      # 快递柜模型
│   │   │   └── recommendation.py # 推荐模型
│   │   ├── routes/            # API路由
│   │   │   ├── __init__.py
│   │   │   ├── auth.py        # 认证路由
│   │   │   ├── books.py       # 书籍路由
│   │   │   ├── courses.py     # 课程路由
│   │   │   ├── transactions.py # 交易路由
│   │   │   ├── recommendations.py # 推荐路由
│   │   │   └── lockers.py     # 快递柜路由
│   │   └── services/          # 业务服务
│   │       ├── __init__.py
│   │       ├── ocr_service.py      # OCR服务
│   │       ├── pricing_service.py  # 定价服务
│   │       ├── matching_service.py # 匹配服务
│   │       ├── recommendation_service.py # 推荐服务
│   │       ├── locker_service.py   # 快递柜服务
│   │       └── wechat_service.py   # 微信服务
│   ├── database/
│   │   └── init.sql          # 数据库初始化脚本
│   ├── config.py             # 配置文件
│   ├── requirements.txt      # Python依赖
│   ├── run.py                # 启动文件
│   └── .env.example          # 环境变量示例
└── miniprogram/              # 微信小程序前端
    ├── app.js
    ├── app.json
    ├── app.wxss
    ├── sitemap.json
    └── pages/
        ├── index/            # 首页
        ├── book/             # 书籍相关页面
        │   ├── list/         # 书籍列表
        │   ├── detail/       # 书籍详情
        │   └── upload/       # 书籍发布
        ├── course/           # 课程相关
        │   └── list/
        ├── transaction/      # 交易相关
        │   ├── list/
        │   └── detail/
        ├── locker/           # 快递柜相关
        │   ├── list/
        │   └── usage/
        └── user/             # 用户相关
            ├── profile/      # 个人资料
            └── login/        # 登录页
```

## 快速开始

### 环境要求
- Python 3.8+
- MySQL 5.7+
- Node.js (可选，用于小程序开发工具)

### 后端部署

1. **创建虚拟环境**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

2. **安装依赖**
```bash
pip install -r requirements.txt
```

3. **配置数据库**
```bash
# 创建数据库
mysql -u root -p < database/init.sql
```

4. **配置环境变量**
```bash
cp .env.example .env
# 编辑 .env 文件，配置数据库连接和API密钥
```

5. **启动服务**
```bash
python run.py
# 或使用 Flask CLI
flask run --host=0.0.0.0 --port=5000
```

### 小程序部署

1. **下载微信开发者工具**
2. **导入 miniprogram 目录**
3. **修改 app.js 中的 baseUrl**
```javascript
globalData: {
  baseUrl: 'http://你的服务器地址:5000/api'
}
```
4. **编译运行**

## API接口

### 认证接口
- `POST /api/auth/login` - 微信登录
- `GET /api/auth/profile` - 获取用户信息
- `PUT /api/auth/profile` - 更新用户信息
- `POST /api/auth/verify` - 学生认证

### 书籍接口
- `POST /api/books/ocr/recognize` - OCR识别书籍
- `POST /api/books/price/calculate` - 计算智能定价
- `GET /api/books` - 获取书籍列表
- `POST /api/books` - 发布书籍
- `GET /api/books/<id>` - 获取书籍详情
- `PUT /api/books/<id>` - 更新书籍信息
- `DELETE /api/books/<id>` - 删除书籍
- `GET /api/books/<id>/matches` - 获取匹配的学生

### 课程接口
- `GET /api/courses` - 获取课程列表
- `GET /api/courses/majors` - 获取专业列表
- `GET /api/courses/grades` - 获取年级列表
- `GET /api/courses/my` - 获取我的课程

### 交易接口
- `GET /api/transactions` - 获取交易列表
- `POST /api/transactions` - 创建交易
- `GET /api/transactions/<id>` - 获取交易详情
- `POST /api/transactions/<id>/confirm` - 确认交易
- `POST /api/transactions/<id>/complete` - 完成交易
- `POST /api/transactions/<id>/cancel` - 取消交易

### 推荐接口
- `GET /api/recommendations/for-me` - 个性化推荐
- `GET /api/recommendations/course-books` - 课程教材推荐
- `GET /api/recommendations/similar/<id>` - 相似书籍推荐
- `GET /api/recommendations/popular` - 热门书籍

### 快递柜接口
- `GET /api/lockers/locations` - 获取快递柜位置
- `GET /api/lockers/available` - 获取可用快递柜
- `POST /api/lockers/usage` - 创建快递柜使用
- `POST /api/lockers/usage/<id>/deposit` - 确认寄存
- `POST /api/lockers/usage/<id>/pickup` - 确认取件
- `GET /api/lockers/my-usages` - 获取我的快递柜使用记录

## 核心算法说明

### 智能定价算法
```
建议价格 = 原价 × 新旧系数 × 时间折旧 × 供需系数
新旧系数: 全新1.0 → 几乎全新0.9 → 良好0.7 → 一般0.5 → 较差0.3
时间折旧: 每年折旧5%，最低保留50%
供需系数: 根据课程需求和市场供应动态调整
```

### 智能匹配算法
```
匹配分数 = 同专业(30分) + 低年级(最高20分) + 课程需求(最高40分) + 信用分(10分)
- 同专业: 双方专业相同加30分
- 低年级: 每低一年级加5分，最高20分
- 课程需求: 有课程需求加40分
- 信用分: 信用分≥80加10分
```

### 推荐算法
- **基于内容**: 根据书籍分类、标签、作者进行相似性计算
- **协同过滤**: 基于用户行为历史（浏览、收藏、购买）
- **热门推荐**: 基于近期交互统计

## 配置说明

### 环境变量配置
```env
SECRET_KEY=你的密钥
JWT_SECRET_KEY=JWT密钥

DATABASE_URL=mysql://root:密码@localhost/book_platform

BAIDU_OCR_APP_ID=百度OCR_APP_ID
BAIDU_OCR_API_KEY=百度OCR_API_KEY
BAIDU_OCR_SECRET_KEY=百度OCR_SECRET_KEY

WECHAT_APP_ID=微信小程序APP_ID
WECHAT_APP_SECRET=微信小程序APP_SECRET
```

### 百度OCR配置
1. 登录百度智能云 (https://console.bce.baidu.com/)
2. 开通文字识别服务
3. 创建应用获取 API Key 和 Secret Key

### 微信小程序配置
1. 登录微信公众平台 (https://mp.weixin.qq.com/)
2. 获取 AppID 和 AppSecret
3. 配置服务器域名（开发阶段可使用开发者工具不校验域名）

## 开发计划

- [ ] 添加图片存储服务（阿里云OSS/腾讯云COS）
- [ ] 实现消息推送（订阅消息）
- [ ] 添加支付系统（微信支付）
- [ ] 实现评价系统
- [ ] 添加数据统计后台
- [ ] 优化推荐算法（添加协同过滤）
- [ ] 添加实时聊天功能

## 许可证

MIT License
