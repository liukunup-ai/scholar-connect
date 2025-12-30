# Getting started with FastAPI & Vue.js

for AI Coding with FastAPI &amp; Vue 3

目标是在AI Coding加持下，快速实现单体应用程序。

## 技术栈 (Tech Stack)

### Backend
- **Framework**: FastAPI
- **ORM**: SQLModel (SQLAlchemy + Pydantic)
- **Auth**: OAuth2 (JWT), Casbin (RBAC)
- **Task Queue**: Celery
- **Storage**: Minio (S3 Compatible)
- **Database**: PostgreSQL (Default), MySQL, MariaDB, SQLite

### Frontend
- **Framework**: Vue 3
- **UI Library**: PrimeVue
- **Build Tool**: Vite
- **Styling**: TailwindCSS

### Infrastructure
- Docker & Docker Compose
- Redis (Cache & Broker)
- Nginx (Reverse Proxy)

## 功能特性 (Features)

### 认证与授权 (Authentication & Authorization)
- **多方式登录**: 支持邮箱/密码登录，OIDC (OpenID Connect) 登录，LDAP 登录。
- **注册与找回密码**: 完整的注册流程，支持邮箱找回密码（含频率限制）。
- **JWT & Access Token**: 标准的 OAuth2 流程。
- **RBAC 权限控制**: 基于 Casbin 的角色权限控制，支持后端 API 粒度的权限管理。
- **强制登出**: 基于 Redis 黑名单机制，支持管理员强制用户下线。

### 系统管理 (System Management)
- **用户管理**: 用户的增删改查、禁用/启用、角色分配。
- **角色管理**: 自定义角色及其权限配置。
- **菜单管理**: 动态菜单配置，前端路由由后端根据用户权限动态生成。
- **API 管理**: 系统 API 的管理与权限关联。
- **系统设置**: 系统级别的参数配置。

### 业务功能 (Business Features)
- **应用管理 (Applications)**: 生成 App ID 和 App Key，用于外部系统接入。
- **任务管理 (Tasks)**:
  - **定时任务**: 支持 Crontab 表达式的定时任务调度。
  - **异步任务**: 基于 Celery 的后台长任务处理，支持任务状态查询与取消。
- **示例模块**:
  - **Items**: 基础的增删改查示例（一对多关系）。
  - **Groups**: 多对多关系示例。

### 个人中心 (User Profile)
- **个人信息**: 修改昵称、邮箱、头像（上传至 Minio）。
- **安全设置**: 修改密码。

### 基础设施与运维 (Infrastructure & DevOps)
- **数据库支持**: 兼容 PostgreSQL, MySQL, MariaDB, SQLite，通过配置切换。
- **对象存储**: 集成 Minio，支持文件上传与预签名 URL。
- **健康检查**: 系统健康状态监控。
- **Sentry 集成**: 错误追踪与监控。
- **Docker 部署**: 提供完整的 Docker Compose 编排。

## 数据库模型 (Database Models)

所有模型均继承自基础模型，包含以下通用字段：
- `id`: UUID4
- `created_at`: 创建时间
- `updated_at`: 更新时间
- `deleted_at`: 软删除时间

## 快速开始 (Getting Started)

### 本地开发

1. **启动后端**:
   ```bash
   cd backend
   # 配置 .env 文件
   bash scripts/start-dev.sh
   ```

2. **启动前端**:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

### Docker 部署

```bash
docker-compose up -d --build
```

## 目录结构 (Project Structure)

- `backend/`: FastAPI 后端代码
  - `app/api/`: API 路由定义
  - `app/core/`: 核心配置、安全、中间件
  - `app/model/`: 数据库模型 (SQLModel)
  - `app/worker/`: Celery 任务与调度
- `frontend/`: Vue 3 前端代码
  - `src/views/`: 页面视图
  - `src/store/`: Pinia 状态管理
  - `src/layout/`: 页面布局



https://chat.deepseek.com/a/chat/s/b35f660a-b31b-444f-b46c-89de8550007d

https://chat.deepseek.com/a/chat/s/a156c4e0-8f5d-4064-b014-9ac306d05e70


arXiv 接口使用辅导
- https://info.arxiv.org/help/api/index.html
- https://info.arxiv.org/help/api/user-manual.html



从 arXiv 获取meta数据，使用公共接口，定时自动爬取

时间段（必填）+领域（枚举）+关键词（可选）
最早+最晚 这一段排除，然后向两边继续爬取，如果是多页，每爬取一页存一次，这样能实时查看到

12.31 前实现第一阶段 传统的爬取和搜索

用户
- 精确搜索（时间段、关键词、作者） 可能要用ES
- JD直搜（AI分析关键词）
- 系统推荐（搜索记录）

- 作者信息单独存储（如何处理同名、如何处理多邮箱的用户合并）

允许收藏、标记、补充作者信息

允许加密迁移数据，方便互换（标记合并问题解决）

支持AI分析、总结，解决我看不懂的问题




重构 fetch_arxiv_papers 函数

输入支持
开始日期 格式样例 20251212
结束日期 格式样例 20251226
领域 枚举值，格式样例 cs.CV
关键词 可选 str类型
单次请求的最大结果 默认值 1000

1、通过 crawl_task_id 找到最新一条执行记录
2、类似断点续传，继续请求论文元数据，存入数据库
3、如果没有执行记录，则从开始日期进行请求，每次请求7天，不足7天时按照实际日期区间
4、当数据量超过1000条时分页请求，然后存入数据库
5、请求成功后，将起止日期、总条数、总页数、当前第几页存入执行记录，以确保后续能在中断处继续
6、当最后一个7天的日期区间请求结束，自动停止任务
7、要求前端能查看到对应的执行记录


