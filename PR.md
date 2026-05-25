# 销售群分配管理系统 - PR文档

## 1. 概述

**项目背景**：
用户运营通过企业微信手动拉销售进群，导致群分配不均。需要一个系统来实时记录销售手头的群数量，并根据数据自动推荐分配。

**核心功能**：
- 实时记录销售手头的群数量
- 根据班次和负载自动推荐销售

---

## 2. 技术方案

**技术栈**：Python 3 + Flask + SQLite

**目录结构**：
```
sales-group-manager/
├── app.py              # Flask主应用（路由、业务逻辑）
├── models.py           # 数据模型（Sales、Group）
├── database.py         # 数据库操作和推荐算法
├── templates/          # HTML模板（index.html, sales.html, groups.html）
└── requirements.txt    # 依赖（Flask、Flask-SQLAlchemy）
```

**数据结构**：
| 表 | 字段 | 说明 |
|---|---|---|
| sales | id, name, shift_type, created_at | 销售：早班/晚班/全天 |
| groups | id, name, sales_id, status, created_at | 群：活跃/已结束 |

---

## 3. 功能详情

### 3.1 数据看板（首页）
- 展示推荐分配的销售（负载最低 + 当前在班）
- 展示所有销售的群数量负载一览

### 3.2 销售管理
- 添加销售（姓名 + 班次）
- 删除销售
- 查看销售列表

### 3.3 群管理
- 添加群（可指定负责销售，或留空让系统推荐）
- 分配/重新分配销售
- 标记群已结束
- 查看群列表

---

## 4. 推荐算法

```python
def recommend_sales():
    # 1. 获取当前小时
    # 2. 筛选班次内的销售
    # 3. 按活跃群数量升序排序
    # 4. 返回第一位（负载最低）
```

**班次定义**：
- 早班：8:00 - 17:00
- 晚班：14:00 - 22:00
- 全天：任意时间

---

## 5. 界面预览

**数据看板**：
- 顶部推荐框显示当前推荐分配的销售
- 下方表格展示所有销售的负载情况

**群管理**：
- 添加群时，系统自动显示推荐销售
- 待分配的群可随时重新分配

---

## 6. 后续可扩展功能

- [ ] 企业微信API集成，自动同步群数据
- [ ] 微信消息推送通知
- [ ] 成单记录和统计
- [ ] 销售排班表管理
- [ ] 负载告警（超过N群提醒）

---

## 7. 启动方式

```bash
cd sales-group-manager
pip install -r requirements.txt
python app.py
# 访问 http://localhost:5000
```

---

## 8. 文件清单

| 文件 | 说明 |
|---|---|
| app.py | 主应用，路由和业务逻辑 |
| models.py | SQLAlchemy模型定义 |
| database.py | 数据库操作和推荐算法 |
| templates/index.html | 数据看板页面 |
| templates/sales.html | 销售管理页面 |
| templates/groups.html | 群管理页面 |
| requirements.txt | Python依赖 |