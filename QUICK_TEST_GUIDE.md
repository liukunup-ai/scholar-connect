# 论文收藏功能快速测试指南

## 🚀 快速开始

### 运行所有测试
```bash
cd backend
python -m pytest tests/api/routes/test_collection.py -v
```

### 运行特定测试类别

#### 标签管理测试
```bash
# 创建标签
python -m pytest tests/api/routes/test_collection.py::test_create_collection_tag -v

# 树形结构测试
python -m pytest tests/api/routes/test_collection.py::test_create_collection_tag_with_parent -v

# 删除保护测试
python -m pytest tests/api/routes/test_collection.py::test_delete_collection_tag_with_children -v
```

#### 论文收藏测试
```bash
# 添加收藏
python -m pytest tests/api/routes/test_collection.py::test_create_paper_collection -v

# 防重复测试
python -m pytest tests/api/routes/test_collection.py::test_create_paper_collection_duplicate -v

# 按标签筛选
python -m pytest tests/api/routes/test_collection.py::test_read_paper_collections_by_tag -v
```

#### 安全性测试
```bash
python -m pytest tests/api/routes/test_collection.py::test_user_isolation -v
```

## 📊 测试结果摘要

| 测试类别 | 测试数量 | 状态 |
|---------|---------|------|
| 标签 CRUD | 9 | ✅ 通过 |
| 收藏 CRUD | 10 | ✅ 通过 |
| 安全性 | 1 | ✅ 通过 |
| **总计** | **20** | **✅ 100%** |

## 🧪 关键测试场景

### 1. 完整的收藏流程
```bash
# 测试用户从创建标签到收藏论文的完整流程
python -m pytest tests/api/routes/test_collection.py::test_create_collection_tag \
                 tests/api/routes/test_collection.py::test_create_paper_collection \
                 tests/api/routes/test_collection.py::test_read_paper_collections -v
```

### 2. 树形标签结构
```bash
# 测试多级标签的创建和管理
python -m pytest tests/api/routes/test_collection.py::test_create_collection_tag_with_parent \
                 tests/api/routes/test_collection.py::test_delete_collection_tag_with_children -v
```

### 3. 数据完整性
```bash
# 测试各种数据保护机制
python -m pytest tests/api/routes/test_collection.py::test_create_paper_collection_duplicate \
                 tests/api/routes/test_collection.py::test_update_collection_tag_self_parent \
                 tests/api/routes/test_collection.py::test_create_paper_collection_invalid_paper -v
```

## 🔍 测试文件结构

```
backend/tests/api/routes/test_collection.py
├── Helper Functions
│   └── create_test_paper()          # 创建测试论文
│
├── Collection Tag Tests (9 tests)
│   ├── test_create_collection_tag
│   ├── test_create_collection_tag_with_parent
│   ├── test_create_collection_tag_invalid_parent
│   ├── test_read_collection_tags
│   ├── test_read_collection_tag
│   ├── test_update_collection_tag
│   ├── test_update_collection_tag_self_parent
│   ├── test_delete_collection_tag
│   └── test_delete_collection_tag_with_children
│
├── Paper Collection Tests (10 tests)
│   ├── test_create_paper_collection
│   ├── test_create_paper_collection_duplicate
│   ├── test_create_paper_collection_invalid_paper
│   ├── test_create_paper_collection_invalid_tag
│   ├── test_read_paper_collections
│   ├── test_read_paper_collections_by_tag
│   ├── test_read_paper_collection
│   ├── test_update_paper_collection
│   ├── test_delete_paper_collection
│   └── test_read_paper_collections_by_paper
│
└── Security Tests (1 test)
    └── test_user_isolation
```

## ⚡ 常用测试命令

### 详细输出
```bash
python -m pytest tests/api/routes/test_collection.py -vv
```

### 显示打印信息
```bash
python -m pytest tests/api/routes/test_collection.py -v -s
```

### 只运行失败的测试
```bash
python -m pytest tests/api/routes/test_collection.py --lf
```

### 停在第一个失败
```bash
python -m pytest tests/api/routes/test_collection.py -x
```

### 并行运行（需要 pytest-xdist）
```bash
python -m pytest tests/api/routes/test_collection.py -n auto
```

## 📝 测试断言示例

### 测试创建标签
```python
r = client.post(
    f"{settings.API_V1_STR}/collections/tags",
    headers=superuser_token_headers,
    json={"name": "Machine Learning", "color": "#FF5733"}
)
assert r.status_code == 200
assert r.json()["name"] == "Machine Learning"
assert "id" in r.json()
```

### 测试错误处理
```python
r = client.post(
    f"{settings.API_V1_STR}/collections/tags",
    headers=superuser_token_headers,
    json={"name": "Test", "parent_id": str(uuid.uuid4())}
)
assert r.status_code == 404
assert "Parent tag not found" in r.json()["detail"]
```

### 测试数据筛选
```python
r = client.get(
    f"{settings.API_V1_STR}/collections/?tag_id={tag_id}",
    headers=superuser_token_headers
)
assert r.status_code == 200
assert all(c["tag_id"] == tag_id for c in r.json()["collections"])
```

## 🎯 测试覆盖的 API 端点

### 标签管理
- `GET /api/collections/tags` - 获取标签列表
- `POST /api/collections/tags` - 创建标签
- `GET /api/collections/tags/{tag_id}` - 获取单个标签
- `PATCH /api/collections/tags/{tag_id}` - 更新标签
- `DELETE /api/collections/tags/{tag_id}` - 删除标签

### 收藏管理
- `GET /api/collections/` - 获取收藏列表
- `POST /api/collections/` - 添加收藏
- `GET /api/collections/{collection_id}` - 获取单个收藏
- `PATCH /api/collections/{collection_id}` - 更新收藏
- `DELETE /api/collections/{collection_id}` - 删除收藏
- `GET /api/collections/paper/{paper_id}` - 获取论文的收藏

## ✅ 验证要点

### 功能验证
- ✅ 创建、读取、更新、删除操作
- ✅ 树形标签结构
- ✅ 筛选和查询
- ✅ 关联关系正确

### 安全验证
- ✅ 用户认证要求
- ✅ 数据隔离
- ✅ 权限控制

### 数据完整性
- ✅ 防止重复
- ✅ 防止循环引用
- ✅ 外键验证
- ✅ 级联删除

### 错误处理
- ✅ 404 错误（资源不存在）
- ✅ 400 错误（业务规则）
- ✅ 准确的错误信息

## 📚 相关文档

- **功能文档**: `COLLECTION_FEATURE.md`
- **测试报告**: `COLLECTION_FEATURE_TEST_REPORT.md`
- **测试总结**: `COLLECTION_TEST_SUMMARY.md`
- **测试代码**: `backend/tests/api/routes/test_collection.py`

## 🆘 故障排查

### 测试失败
1. 检查数据库连接
2. 确认环境变量配置
3. 查看详细错误信息：`pytest -v --tb=long`

### 导入错误
```bash
# 确保在正确的目录
cd backend
# 确认 Python 路径
echo $PYTHONPATH
```

### 依赖问题
```bash
# 重新安装依赖
pip install -r requirements.txt
# 或使用 uv
uv pip sync
```

---

**快速链接**:
- 📖 [功能说明](./COLLECTION_FEATURE.md)
- 📊 [测试报告](./COLLECTION_FEATURE_TEST_REPORT.md)
- 📝 [测试总结](./COLLECTION_TEST_SUMMARY.md)

**执行测试**: `cd backend && python -m pytest tests/api/routes/test_collection.py -v`
