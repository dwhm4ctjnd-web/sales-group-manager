# 销售群分配管理系统 - PR文档 v2.0

## 1. 概述

**项目背景**：
系统需要支持多角色使用，不同角色的用户有不同的权限。销售提交群信息，用户运营负责拉销售进群并分配群，管理员拥有全部权限。

**核心功能**：
- 用户注册与登录，权限分级
- 用户运营管理看板（上传群、分配群）
- 销售只可见自己负责的群

---

## 2. 用户体系

### 2.1 角色定义

| 角色 | 说明 | 权限范围 |
|---|---|---|
| 管理员 (admin) | 系统管理员 | 全部功能 |
| 用户运营 (operator) | 负责拉销售进群 | 上传群、分配群、查看看板 |
| 销售 (sales) | 销售员 | 查看自己的群数据 |

### 2.2 用户表结构

| 字段 | 类型 | 说明 |
|---|---|---|
| id | INTEGER | 主键 |
| username | VARCHAR(50) | 用户名，唯一 |
| password_hash | VARCHAR(128) | 密码（加密存储） |
| role | VARCHAR(20) | admin/operator/sales |
| created_at | DATETIME | 创建时间 |

---

## 3. 权限设计

### 3.1 路由权限

| 路由 | 管理员 | 用户运营 | 销售 |
|---|---|---|---|
| / | 全部数据 | 全部数据 | 仅自己数据 |
| /sales | 查看全部 | 查看全部 | 仅查看 |
| /schedule | 全部排班 | 全部排班 | 仅自己排班 |
| /groups | 全部群 | 全部群 + 上传 | 仅查看自己群 |
| /groups/add | ✅ | ✅ | ❌ |
| /groups/assign | ✅ | ✅ | ❌ |
| /users | 用户管理 | ❌ | ❌ |

### 3.2 登录控制

- 未登录用户访问除 `/login`、`/register` 外的路由均跳转登录页
- 登录后根据 role 渲染对应菜单
- 销售账号默认显示自己负责的群

---

## 4. 界面改动

### 4.1 登录/注册页

- `/login` — 登录页（用户名 + 密码）
- `/register` — 注册页（用户名 + 密码 + 角色选择）
- 注册默认角色为「销售」

### 4.2 用户运营看板

- 新增 `/operator` 页面
- 可上传群（指定群名，系统推荐销售）
- 可分配/重新分配群
- 可查看所有销售负载

### 4.3 销售看板

- 新增 `/my-groups` 页面
- 销售登录后只能看到自己负责的群
- 不显示其他销售数据

### 4.4 管理后台

- 新增 `/admin/users` 页面
- 管理员可查看所有用户
- 管理员可删除/修改用户角色

---

## 5. 数据模型改动

### 5.1 新增 User 模型

```python
class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # admin/operator/sales
    created_at = db.Column(db.DateTime, default=db.func.now())
```

### 5.2 Group 模型改动

- 移除 sales_id 的默认值，允许多销售负责（可选）
- 新增 created_by 字段，记录创建人

---

## 6. 技术方案

**密码存储**：Werkzeug 安全密码哈希（pbkdf2:sha256）

**Session 管理**：Flask-Login

**权限装饰器**：
```python
@login_required
@role_required('admin', 'operator')
def admin_only():
    pass
```

---

## 7. 文件清单

| 文件 | 改动 |
|---|---|
| models.py | 新增 User 模型，Group 增加 created_by |
| auth.py | 新建：登录/注册/权限逻辑 |
| app.py | 整合路由，增加权限控制 |
| templates/login.html | 新建：登录页 |
| templates/register.html | 新建：注册页 |
| templates/operator.html | 新建：用户运营看板 |
| templates/admin_users.html | 新建：用户管理页 |
| templates/index.html | 改造：根据角色显示不同数据 |
| templates/schedule.html | 改造：销售只看自己排班 |

---

## 8. 启动方式更新

```bash
cd sales-group-manager
pip install -r requirements.txt
python app.py
# 访问 http://localhost:5000
# 默认管理员账号：admin / admin123
```