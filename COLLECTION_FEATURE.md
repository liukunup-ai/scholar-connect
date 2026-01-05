# 论文收藏功能实现说明

## 功能概述
在Scholar Search页面的论文卡片中新增了收藏按钮，用户点击后可以将论文收藏到自己创建的标签分类中。支持树形结构的标签管理。

## 后端实现

### 1. 数据模型 (`backend/app/model/collection.py`)
创建了两个核心模型：

#### CollectionTag（收藏标签）
- 支持树形结构（parent_id自关联）
- 字段：name, parent_id, color, description
- 每个用户有自己的标签系统
- 关联到User模型

#### PaperCollection（论文收藏）
- 关联Paper和CollectionTag
- 字段：paper_id, tag_id, note（备注）
- 每个用户有自己的收藏列表
- 关联到User模型

### 2. API路由 (`backend/app/api/routes/collection.py`)
实现了完整的CRUD接口：

#### 标签管理
- `GET /api/collections/tags` - 获取标签列表
- `POST /api/collections/tags` - 创建标签
- `GET /api/collections/tags/{tag_id}` - 获取单个标签
- `PATCH /api/collections/tags/{tag_id}` - 更新标签
- `DELETE /api/collections/tags/{tag_id}` - 删除标签

#### 收藏管理
- `GET /api/collections/` - 获取收藏列表（可按标签筛选）
- `POST /api/collections/` - 添加收藏
- `GET /api/collections/{collection_id}` - 获取单个收藏
- `PATCH /api/collections/{collection_id}` - 更新收藏
- `DELETE /api/collections/{collection_id}` - 删除收藏
- `GET /api/collections/paper/{paper_id}` - 获取论文的所有收藏记录

### 3. 数据库迁移
创建了迁移文件：`backend/app/alembic/versions/a3b4c5d6e7f8_add_collection_tags.py`

迁移包含：
- collection_tags表
- paper_collections表
- 相关索引和外键约束

### 4. 模型关联更新
- `User`模型：添加了collection_tags和paper_collections关系
- `Paper`模型：添加了collections关系

## 前端实现

### 1. 收藏对话框组件 (`frontend/src/components/CollectionDialog.vue`)
- 弹窗式对话框
- TreeSelect选择器选择标签（支持树形结构）
- 可添加备注
- 自动加载用户的标签列表
- 防重复收藏

### 2. Scholar Search页面更新 (`frontend/src/views/pages/AdvancedSearch.vue`)
在每个论文卡片上添加：
- 收藏按钮（星形图标）
- 点击弹出收藏对话框
- 收藏成功后显示提示

### 3. 标签管理页面 (`frontend/src/views/pages/CollectionTags.vue`)
功能：
- 树形展示标签结构
- 创建/编辑/删除标签
- 支持父标签选择（避免循环引用）
- 颜色选择器自定义标签颜色
- 添加描述信息

### 4. 我的收藏页面 (`frontend/src/views/pages/MyCollections.vue`)
功能：
- 展示所有收藏的论文
- 按标签筛选
- 显示收藏时间和备注
- 移除收藏功能
- 快速跳转到标签管理

## 使用流程

### 初次使用
1. 进入"收藏标签管理"页面创建标签（如：深度学习、机器学习、计算机视觉等）
2. 可以创建多级标签结构（如：AI > 深度学习 > CNN）

### 收藏论文
1. 在Scholar Search页面搜索论文
2. 点击论文卡片右上角的星形按钮
3. 在弹出对话框中选择标签
4. 可选填备注
5. 点击"收藏"按钮

### 查看收藏
1. 进入"我的收藏"页面
2. 可选择标签筛选
3. 查看收藏的论文列表
4. 可删除不需要的收藏

## 部署步骤

### 后端
```bash
cd backend

# 运行数据库迁移
python -m alembic upgrade head

# 重启后端服务
# 如使用docker-compose
docker-compose restart backend
```

### 前端
```bash
cd frontend

# 重新生成API客户端（如果后端已启动）
npm run openapi-ts

# 重新构建
npm run build

# 或重启开发服务器
npm run dev
```

## 注意事项

1. **权限控制**：所有API都需要用户登录，通过CurrentUser依赖注入确保安全
2. **数据隔离**：每个用户只能看到和管理自己的标签和收藏
3. **级联删除**：删除标签时会检查是否有子标签，有子标签则不允许删除
4. **防重复**：同一论文不能在同一标签下重复收藏
5. **树形结构**：标签支持多级嵌套，前端使用TreeSelect组件展示

## 技术栈

### 后端
- FastAPI
- SQLModel
- PostgreSQL
- Alembic (数据库迁移)

### 前端
- Vue 3
- PrimeVue (UI组件库)
- TreeSelect (树形选择器)
- ColorPicker (颜色选择器)
- Dialog (对话框)
- Toast (消息提示)

## 后续优化建议

1. **批量操作**：支持批量收藏多篇论文
2. **导出功能**：导出收藏列表为BibTeX格式
3. **分享功能**：分享收藏标签给其他用户
4. **统计功能**：显示每个标签下的论文数量
5. **搜索功能**：在收藏中搜索论文
6. **排序功能**：按收藏时间、论文发表时间等排序
7. **标签图标**：为标签添加自定义图标
8. **批注功能**：对收藏的论文添加更详细的笔记
