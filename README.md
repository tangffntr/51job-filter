# JobFilter Web - 51job 简历智能匹配系统

基于 Chrome 扩展 + Web 后端的 51job 简历采集、智能评分和数据管理系统。

## 架构概述

```
┌─────────────────────────────────────┐
│  Chrome 扩展 (浏览器端)              │
│  - 拦截 51job API 响应              │
│  - 本地解析简历数据                  │
│  - 本地 7 维智能评分                 │
│  - 自动发送数据到后端                │
└──────────────┬──────────────────────┘
               │ POST /api/resumes/batch
               ▼
┌─────────────────────────────────────┐
│  FastAPI 后端                       │
│  - 接收/存储简历数据                 │
│  - SQLite 持久化                    │
│  - 查询/筛选/统计 API               │
│  - Excel 导出                       │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│  Vue 3 前端 (Web 管理界面)          │
│  - Dashboard 数据概览               │
│  - 简历列表/筛选/排序               │
│  - 职位管理                         │
│  - 打招呼历史                       │
│  - 评分规则设置                     │
└─────────────────────────────────────┘
```

## 优势

- **零反爬风险**: 用户自己操作浏览器，就是正常访问
- **无需浏览器自动化**: 不需要 Playwright/DrissionPage
- **登录态天然存在**: 用户自己登录 51job，扩展直接用 Cookie
- **部署简单**: 后端一个 FastAPI 服务，前端静态文件，扩展装到 Chrome
- **本地评分**: 评分逻辑在扩展中本地执行，不依赖外部 API

## 快速开始

### 1. 安装依赖

```bash
# Python 依赖
pip install -r requirements.txt

# 前端依赖
cd web-ui
npm install
cd ..
```

### 2. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env 修改配置（可选，有默认值）
```

### 3. 启动服务

**生产模式**（一键启动）:
```bash
start.bat
```

**开发模式**（前后端分离，热重载）:
```bash
dev.bat
```

服务启动后访问:
- 前端: http://localhost:8000 (生产) 或 http://localhost:5173 (开发)
- API 文档: http://localhost:8000/docs
- 默认账号: `admin` / `admin123`

### 4. 安装 Chrome 扩展

1. 打开 Chrome 浏览器，访问 `chrome://extensions/`
2. 右上角开启 **"开发者模式"**
3. 点击 **"加载已解压的扩展程序"**
4. 选择 `chrome-extension` 文件夹
5. 扩展图标出现在浏览器工具栏

### 5. 使用流程

1. **登录 51job**: 在浏览器中打开 https://ehire.51job.com/ 并登录
2. **配置扩展**: 点击扩展图标，设置后端地址（默认 http://localhost:8000）
3. **开始采集**:
   - 方式一：进入"人才推荐"页面，点击某个职位，扩展自动拦截简历数据
   - 方式二：进入"人才搜索"页面，设置筛选条件后搜索，扩展自动拦截
4. **查看结果**: 打开 Web 管理界面查看采集的简历、评分、统计
5. **导出数据**: 在 Web 界面导出 Excel 报表

## 项目结构

```
jobfilter-web/
├── src/                          # FastAPI 后端
│   ├── app.py                    # 应用入口
│   ├── api/
│   │   ├── dependencies.py       # 依赖注入
│   │   └── routes/               # API 路由
│   │       ├── auth.py           # 认证
│   │       ├── dashboard.py      # 仪表盘
│   │       ├── resumes.py        # 简历管理
│   │       ├── jobs.py           # 职位管理
│   │       ├── greetings.py      # 打招呼
│   │       └── settings.py       # 设置
│   ├── services/                 # 业务逻辑
│   │   ├── scoring_service.py    # 7 维评分引擎
│   │   ├── resume_service.py     # 简历 CRUD
│   │   ├── job_service.py        # 职位 CRUD
│   │   ├── greeting_service.py   # 打招呼管理
│   │   ├── settings_service.py   # 设置管理
│   │   ├── dashboard_service.py  # 统计聚合
│   │   └── export_service.py     # Excel 导出
│   ├── domain/models/            # 数据模型
│   │   └── schemas.py            # Pydantic 模型
│   └── infrastructure/
│       ├── config.py             # 配置
│       └── database.py           # SQLAlchemy 模型
├── web-ui/                       # Vue 3 前端
│   ├── src/
│   │   ├── api/                  # API 客户端
│   │   ├── components/           # 可复用组件
│   │   ├── views/                # 页面
│   │   │   ├── DashboardView.vue # 数据概览
│   │   │   ├── ResumesView.vue   # 简历列表
│   │   │   ├── JobsView.vue      # 职位管理
│   │   │   ├── GreetingsView.vue # 打招呼历史
│   │   │   └── SettingsView.vue  # 系统设置
│   │   ├── types/                # TypeScript 类型
│   │   └── lib/http.ts           # HTTP 客户端
│   └── package.json
├── chrome-extension/             # Chrome 扩展
│   ├── manifest.json             # 扩展配置
│   ├── content.js                # 页面注入脚本（API 拦截）
│   ├── background.js             # 后台服务（数据发送）
│   ├── popup.html/js/css         # 弹出面板 UI
│   └── lib/
│       ├── parser.js             # 51job API 解析
│       ├── scoring.js            # 本地评分引擎
│       └── api.js                # 后端 HTTP 客户端
├── rules/                        # 评分规则配置
│   └── default_rules.json
├── data/                         # SQLite 数据库目录
├── start.bat                     # 一键启动
├── dev.bat                       # 开发模式
└── requirements.txt
```

## 评分系统

### 7 维评分模型

| 维度 | 权重 | 满分 | 说明 |
|------|------|------|------|
| 岗位匹配 | 28% | 28 | 匹配期望岗位职能代码 |
| 工作经验 | 28% | 28 | 时间衰减 + 岗位/行业匹配 |
| 硬技能 | 20% | 20 | Jaccard 相似度 + 证书加分 |
| 学历 | 10% | 10 | 学历等级对比 |
| 期望薪资 | 6% | 6 | 薪资范围匹配 |
| 地域匹配 | 5% | 5 | 期望地区/当前地区匹配 |
| 年龄 | 3% | 3 | 年龄范围检查 |

### 评级标准

| 评级 | 分数范围 | 说明 |
|------|---------|------|
| S | 85-100 | 优秀匹配，强烈推荐 |
| A | 70-84 | 良好匹配，推荐面试 |
| B | 55-69 | 基本匹配，可考虑 |
| C | 40-54 | 匹配度一般，需要权衡 |
| D | 0-39 | 不匹配，不推荐 |

## API 接口

### 认证
- `POST /auth/login` - 登录
- `GET /auth/status` - 检查登录状态

### 简历
- `POST /api/resumes/batch` - 批量创建简历（扩展调用）
- `GET /api/resumes` - 列表（分页、筛选、排序）
- `GET /api/resumes/{id}` - 详情
- `DELETE /api/resumes/{id}` - 删除
- `GET /api/resumes/export` - 导出 Excel

### 职位
- `POST /api/jobs` - 创建职位
- `GET /api/jobs` - 列表
- `GET /api/jobs/{id}` - 详情
- `PUT /api/jobs/{id}` - 更新
- `DELETE /api/jobs/{id}` - 删除
- `GET /api/jobs/{id}/resumes` - 职位下的简历

### 打招呼
- `POST /api/greetings` - 创建记录
- `GET /api/greetings` - 列表
- `GET /api/greetings/export` - 导出 Excel

### 设置
- `GET /api/settings` - 获取所有设置
- `GET /api/settings/{key}` - 获取单个
- `PUT /api/settings/{key}` - 更新

### 仪表盘
- `GET /api/dashboard/stats` - 统计数据

## 技术栈

| 组件 | 技术 |
|------|------|
| 后端 | Python 3.10+, FastAPI, SQLAlchemy, SQLite |
| 前端 | Vue 3, TypeScript, Vite, Tailwind CSS |
| 扩展 | Chrome Extension Manifest V3 |
| 评分 | 纯 Python/JavaScript 实现，无外部依赖 |

## 从原版迁移

本项目是从 [jobfilter](../jobfilter) 改造而来，主要变化：

| 原版 | Web 版 |
|------|--------|
| PyQt6 桌面应用 | Vue 3 Web 界面 |
| DrissionPage 浏览器自动化 | Chrome 扩展拦截 API |
| 本地 JSON 文件存储 | SQLite 数据库 |
| 同步执行 | 异步 API |
| 单用户 | 支持多用户（扩展隔离） |

可复用的原版代码：
- `utils/scoring_rules.py` → 已移植到 `src/services/scoring_service.py` 和 `chrome-extension/lib/scoring.js`
- `utils/excel_handler.py` → 已移植到 `src/services/export_service.py`
- `rules/*.json` → 已复制到 `rules/` 目录

## 注意事项

1. **51job 登录**: 需要在浏览器中手动登录 51job，扩展不需要处理登录
2. **扩展权限**: 需要允许扩展访问 51job 页面和 localhost:8000
3. **数据备份**: 定期备份 `data/jobfilter.db` 文件
4. **浏览器兼容**: 仅支持 Chromium 内核浏览器（Chrome、Edge 等）
