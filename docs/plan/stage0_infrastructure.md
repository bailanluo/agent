# 阶段 0：基础设施准备

> **计划制定时间**：2025-10-19  
> **预计时间**：1-2天  
> **状态**：⏳ 待开始

---

## 📋 总计划引用

本阶段是**总计划**（`docs/plan/总计划-AI阅读.md`）的**第 0 阶段**。

**前置依赖**：无（首个阶段）  
**后续阶段**：阶段 1（任务规划系统）、阶段 3（分层记忆管理）、阶段 5（多角色支持）

---

## 🎯 阶段目标

为智能体系统搭建数据基础设施，包括：

1. **扩展数据库表结构**：新增任务管理、记忆存储、知识图谱相关表
2. **创建核心数据模型**：实现 ORM 模型（Task、Memory、KnowledgeGraph）
3. **建立项目记忆机制**：初始化 `docs/memory/` 目录结构与文档模板
4. **数据库迁移脚本**：编写可执行的 SQL 迁移脚本

---

## 🏗️ 技术方案

### 数据库设计原则

- **规范化设计**：避免数据冗余，保持数据一致性
- **索引优化**：为高频查询字段添加索引
- **外键约束**：使用 `ON DELETE CASCADE` 保证数据完整性
- **JSON 字段**：使用 JSON 类型存储灵活的元数据
- **软删除**：重要数据使用 `status` 字段标记删除，而非物理删除

### ORM 模型设计

- **继承 TimestampMixin**：自动管理 `created_at` 和 `updated_at`
- **继承 BaseModelMixin**：提供 `to_dict()`、`update_from_dict()` 等工具方法
- **关系映射**：使用 SQLAlchemy `relationship` 定义表间关系
- **类型注解**：完整的 Python 类型提示

---

## 📁 文件清单

### 新增文件

#### 1. 数据库迁移脚本

- [ ] **`scripts/migrations/001_add_agent_tables.sql`**
  - 功能：创建任务表、记忆存储表、知识图谱表
  - 内容：完整的 CREATE TABLE 语句 + 索引 + 外键约束

#### 2. ORM 数据模型

- [ ] **`app/models/task.py`**
  - 功能：任务模型（Task）
  - 字段：id、conversation_id、parent_task_id、task_type、description、status、priority、dependencies、result、metadata、created_at、updated_at
  - 关系：conversation（多对一）、parent_task（自引用）、subtasks（一对多）

- [ ] **`app/models/memory.py`**
  - 功能：记忆存储模型（MemoryStore）
  - 字段：id、conversation_id、memory_type、content、embedding、importance_score、access_count、last_accessed_at、expires_at、metadata、created_at
  - 关系：conversation（多对一）

- [ ] **`app/models/knowledge.py`**
  - 功能：知识图谱模型（KnowledgeGraph、KnowledgeRelation）
  - KnowledgeGraph 字段：id、user_id、entity_type、entity_name、properties、created_at
  - KnowledgeRelation 字段：id、from_entity_id、to_entity_id、relation_type、weight、created_at
  - 关系：user（多对一）、outgoing_relations（一对多）、incoming_relations（一对多）

#### 3. DAO 层

- [ ] **`app/dao/task_dao.py`**
  - 功能：任务数据访问对象
  - 方法：create、get_by_id、get_by_conversation、update_status、get_pending_tasks、get_subtasks

- [ ] **`app/dao/memory_dao.py`**
  - 功能：记忆数据访问对象
  - 方法：create、get_by_conversation、get_by_type、update_access、delete_expired、search_by_importance

- [ ] **`app/dao/knowledge_dao.py`**
  - 功能：知识图谱数据访问对象
  - 方法：create_entity、create_relation、get_entity、get_relations、find_path

#### 4. Pydantic Schemas

- [ ] **`app/schemas/task.py`**
  - 功能：任务相关的 Pydantic 模型
  - 类：TaskCreate、TaskUpdate、TaskResponse、TaskStatus（枚举）

- [ ] **`app/schemas/memory.py`**
  - 功能：记忆相关的 Pydantic 模型
  - 类：MemoryCreate、MemoryUpdate、MemoryResponse、MemoryType（枚举）

- [ ] **`app/schemas/knowledge.py`**
  - 功能：知识图谱相关的 Pydantic 模型
  - 类：EntityCreate、RelationCreate、EntityResponse、RelationResponse

#### 5. 项目记忆文档

- [ ] **`docs/memory/iteration_summary.md`**
  - 功能：迭代进度汇总
  - 内容：各阶段完成情况、关键输出、遗留问题

- [ ] **`docs/memory/architecture_decisions.md`**
  - 功能：架构决策记录（ADR）
  - 内容：重要技术选型的决策过程与理由

- [ ] **`docs/memory/api_contracts.md`**
  - 功能：模块间接口约定
  - 内容：核心类的接口定义、参数说明、返回值格式

- [ ] **`docs/memory/known_issues.md`**
  - 功能：已知问题与解决方案
  - 内容：问题描述、临时方案、长期方案

#### 6. 数据库初始化脚本

- [ ] **`scripts/init_agent_db.py`**
  - 功能：执行数据库迁移，初始化新表
  - 内容：读取 SQL 文件并执行，验证表创建成功

### 修改文件

- [ ] **`app/models/__init__.py`**
  - 修改：导入新增的模型（Task、MemoryStore、KnowledgeGraph、KnowledgeRelation）

- [ ] **`app/dao/__init__.py`**
  - 修改：导入新增的 DAO（TaskDAO、MemoryDAO、KnowledgeDAO）

- [ ] **`app/schemas/__init__.py`**
  - 修改：导入新增的 Schemas

- [ ] **`docs/数据库设计.md`**
  - 修改：补充新增表的详细说明

---

## 📊 数据库表结构详细设计

### 1. 任务表 (task)

```sql
CREATE TABLE `task` (
    `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '任务ID',
    `conversation_id` BIGINT UNSIGNED NOT NULL COMMENT '会话ID',
    `parent_task_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '父任务ID（自引用）',
    `task_type` VARCHAR(50) NOT NULL COMMENT '任务类型：plan/execute/reflect/tool_call',
    `description` TEXT NOT NULL COMMENT '任务描述',
    `status` VARCHAR(20) NOT NULL DEFAULT 'pending' COMMENT '状态：pending/running/completed/failed/cancelled',
    `priority` INT DEFAULT 0 COMMENT '优先级（数值越大优先级越高）',
    `dependencies` JSON DEFAULT NULL COMMENT '依赖任务ID列表 [1, 2, 3]',
    `result` TEXT DEFAULT NULL COMMENT '执行结果',
    `error_message` TEXT DEFAULT NULL COMMENT '错误信息（失败时）',
    `retry_count` INT DEFAULT 0 COMMENT '重试次数',
    `metadata` JSON DEFAULT NULL COMMENT '元数据（工具参数、执行上下文等）',
    `started_at` DATETIME DEFAULT NULL COMMENT '开始执行时间',
    `completed_at` DATETIME DEFAULT NULL COMMENT '完成时间',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    KEY `idx_conversation_id` (`conversation_id`),
    KEY `idx_parent_task_id` (`parent_task_id`),
    KEY `idx_status` (`status`),
    KEY `idx_priority` (`priority`),
    CONSTRAINT `fk_task_conversation` FOREIGN KEY (`conversation_id`) 
        REFERENCES `conversation` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_task_parent` FOREIGN KEY (`parent_task_id`) 
        REFERENCES `task` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='任务表';
```

**设计说明**：
- `parent_task_id`：支持任务树结构（父任务 → 子任务）
- `dependencies`：JSON 数组，记录依赖的任务 ID
- `priority`：支持任务优先级排序
- `retry_count`：记录重试次数，用于失败重试策略
- `started_at` 和 `completed_at`：精确记录任务执行时间

### 2. 记忆存储表 (memory_store)

```sql
CREATE TABLE `memory_store` (
    `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '记忆ID',
    `conversation_id` BIGINT UNSIGNED NOT NULL COMMENT '会话ID',
    `memory_type` VARCHAR(20) NOT NULL COMMENT '记忆类型：short_term/long_term/episodic/semantic',
    `content` TEXT NOT NULL COMMENT '记忆内容',
    `embedding` BLOB DEFAULT NULL COMMENT '向量嵌入（用于语义检索）',
    `importance_score` FLOAT DEFAULT 0 COMMENT '重要性评分（0-1）',
    `access_count` INT DEFAULT 0 COMMENT '访问次数',
    `last_accessed_at` DATETIME DEFAULT NULL COMMENT '最后访问时间',
    `expires_at` DATETIME DEFAULT NULL COMMENT '过期时间（短期记忆）',
    `metadata` JSON DEFAULT NULL COMMENT '元数据（来源、关联实体等）',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    PRIMARY KEY (`id`),
    KEY `idx_conversation_memory` (`conversation_id`, `memory_type`),
    KEY `idx_importance` (`importance_score` DESC),
    KEY `idx_expires_at` (`expires_at`),
    CONSTRAINT `fk_memory_conversation` FOREIGN KEY (`conversation_id`) 
        REFERENCES `conversation` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='记忆存储表';
```

**设计说明**：
- `memory_type`：区分短期、长期、情节、语义记忆
- `embedding`：BLOB 类型存储向量（后续可迁移到专门的向量数据库）
- `importance_score`：用于记忆检索排序
- `access_count` 和 `last_accessed_at`：实现 LRU 淘汰策略
- `expires_at`：短期记忆的过期时间

### 3. 知识图谱实体表 (knowledge_graph)

```sql
CREATE TABLE `knowledge_graph` (
    `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '实体ID',
    `user_id` BIGINT UNSIGNED NOT NULL COMMENT '用户ID',
    `entity_type` VARCHAR(50) NOT NULL COMMENT '实体类型：person/product/order/concept',
    `entity_name` VARCHAR(200) NOT NULL COMMENT '实体名称',
    `properties` JSON DEFAULT NULL COMMENT '实体属性（键值对）',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    KEY `idx_user_entity` (`user_id`, `entity_type`),
    KEY `idx_entity_name` (`entity_name`),
    CONSTRAINT `fk_kg_user` FOREIGN KEY (`user_id`) 
        REFERENCES `user` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='知识图谱实体表';
```

### 4. 知识图谱关系表 (knowledge_relation)

```sql
CREATE TABLE `knowledge_relation` (
    `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '关系ID',
    `from_entity_id` BIGINT UNSIGNED NOT NULL COMMENT '起始实体ID',
    `to_entity_id` BIGINT UNSIGNED NOT NULL COMMENT '目标实体ID',
    `relation_type` VARCHAR(50) NOT NULL COMMENT '关系类型：owns/likes/related_to/depends_on',
    `weight` FLOAT DEFAULT 1.0 COMMENT '关系权重（0-1）',
    `properties` JSON DEFAULT NULL COMMENT '关系属性',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    PRIMARY KEY (`id`),
    KEY `idx_from_entity` (`from_entity_id`),
    KEY `idx_to_entity` (`to_entity_id`),
    KEY `idx_relation_type` (`relation_type`),
    CONSTRAINT `fk_kr_from` FOREIGN KEY (`from_entity_id`) 
        REFERENCES `knowledge_graph` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_kr_to` FOREIGN KEY (`to_entity_id`) 
        REFERENCES `knowledge_graph` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='知识图谱关系表';
```

**设计说明**：
- 支持有向图（from → to）
- `weight`：关系强度，用于图算法（如 PageRank）
- `properties`：存储关系的额外属性

---

## 🔄 数据流图

```mermaid
graph TB
    A[数据库迁移脚本] --> B[执行 SQL]
    B --> C[创建新表]
    C --> D[验证表结构]
    
    E[ORM 模型定义] --> F[SQLAlchemy 映射]
    F --> G[DAO 层封装]
    G --> H[Service 层调用]
    
    I[项目记忆文档] --> J[记录架构决策]
    J --> K[后续阶段读取]
    
    C --> L[数据库表]
    F --> L
    
    style C fill:#90EE90
    style F fill:#87CEEB
    style J fill:#FFD700
```

---

## ✅ 测试用例与验收标准

### 1. 数据库表创建验证

```python
def test_tables_created():
    """验证所有新表已创建"""
    from app.models.database import engine
    from sqlalchemy import inspect
    
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    
    assert 'task' in tables
    assert 'memory_store' in tables
    assert 'knowledge_graph' in tables
    assert 'knowledge_relation' in tables
```

### 2. ORM 模型测试

```python
def test_task_model_crud():
    """测试 Task 模型的 CRUD 操作"""
    from app.models.task import Task
    from app.models.database import SessionLocal
    
    db = SessionLocal()
    
    # Create
    task = Task(
        conversation_id=1,
        task_type='execute',
        description='测试任务',
        status='pending'
    )
    db.add(task)
    db.commit()
    
    # Read
    retrieved = db.query(Task).filter(Task.id == task.id).first()
    assert retrieved.description == '测试任务'
    
    # Update
    retrieved.status = 'completed'
    db.commit()
    
    # Delete
    db.delete(retrieved)
    db.commit()
    
    db.close()
```

### 3. DAO 层测试

```python
def test_task_dao():
    """测试 TaskDAO 的方法"""
    from app.dao.task_dao import TaskDAO
    from app.models.database import SessionLocal
    
    db = SessionLocal()
    dao = TaskDAO(db)
    
    # 创建任务
    task = dao.create(
        conversation_id=1,
        task_type='plan',
        description='规划任务'
    )
    assert task.id is not None
    
    # 查询任务
    tasks = dao.get_by_conversation(1)
    assert len(tasks) > 0
    
    # 更新状态
    dao.update_status(task.id, 'running')
    updated = dao.get_by_id(task.id)
    assert updated.status == 'running'
    
    db.close()
```

### 4. 记忆文档验证

```bash
# 验证记忆文档已创建
ls docs/memory/iteration_summary.md
ls docs/memory/architecture_decisions.md
ls docs/memory/api_contracts.md
ls docs/memory/known_issues.md
```

---

## 📦 依赖说明

### Python 依赖

已有依赖（无需新增）：
- `sqlalchemy>=2.0.0`：ORM 框架
- `pymysql>=1.1.0`：MySQL 驱动
- `pydantic>=2.0.0`：数据验证

### 数据库依赖

- MySQL 8.0+（已有）
- 需要 `agent_db` 数据库已创建

---

## 🧠 记忆引用

本阶段是首个阶段，无需从记忆文档读取上下文。

完成后需要在 `docs/memory/iteration_summary.md` 中记录：
- 新增的数据库表列表
- ORM 模型的接口定义
- DAO 层的方法签名
- 遗留问题（如向量存储的优化方案）

---

## 📋 执行检查清单

### 数据库部分
- [ ] 编写 SQL 迁移脚本（`001_add_agent_tables.sql`）
- [ ] 执行迁移脚本，创建新表
- [ ] 验证表结构（字段、索引、外键）
- [ ] 测试外键级联删除

### ORM 模型部分
- [ ] 创建 `Task` 模型（`app/models/task.py`）
- [ ] 创建 `MemoryStore` 模型（`app/models/memory.py`）
- [ ] 创建 `KnowledgeGraph` 和 `KnowledgeRelation` 模型（`app/models/knowledge.py`）
- [ ] 更新 `app/models/__init__.py` 导入
- [ ] 测试模型的 `to_dict()` 和关系映射

### DAO 层部分
- [ ] 创建 `TaskDAO`（`app/dao/task_dao.py`）
- [ ] 创建 `MemoryDAO`（`app/dao/memory_dao.py`）
- [ ] 创建 `KnowledgeDAO`（`app/dao/knowledge_dao.py`）
- [ ] 更新 `app/dao/__init__.py` 导入
- [ ] 编写 DAO 单元测试

### Schemas 部分
- [ ] 创建 `app/schemas/task.py`
- [ ] 创建 `app/schemas/memory.py`（注意与 `app/models/memory.py` 区分）
- [ ] 创建 `app/schemas/knowledge.py`
- [ ] 更新 `app/schemas/__init__.py` 导入

### 记忆文档部分
- [ ] 创建 `docs/memory/iteration_summary.md`
- [ ] 创建 `docs/memory/architecture_decisions.md`
- [ ] 创建 `docs/memory/api_contracts.md`
- [ ] 创建 `docs/memory/known_issues.md`
- [ ] 记录本阶段的架构决策（如为何选择 MySQL 而非 Neo4j）

### 文档更新
- [ ] 更新 `docs/数据库设计.md`（补充新表说明）
- [ ] 更新 `docs/memory/iteration_summary.md`（记录阶段 0 完成状态）

### 测试验证
- [ ] 运行数据库表创建测试
- [ ] 运行 ORM 模型 CRUD 测试
- [ ] 运行 DAO 层方法测试
- [ ] 检查代码规范（类型注解、注释、日志）

---

## 🚀 执行步骤

### 步骤 1：创建数据库迁移脚本（30分钟）

```bash
# 创建迁移脚本目录
mkdir -p scripts/migrations

# 编写 SQL 脚本
# 文件：scripts/migrations/001_add_agent_tables.sql
```

### 步骤 2：执行数据库迁移（10分钟）

```bash
# 运行初始化脚本
python scripts/init_agent_db.py
```

### 步骤 3：创建 ORM 模型（1小时）

```bash
# 按顺序创建模型文件
# 1. app/models/task.py
# 2. app/models/memory.py
# 3. app/models/knowledge.py
# 4. 更新 app/models/__init__.py
```

### 步骤 4：创建 DAO 层（1.5小时）

```bash
# 按顺序创建 DAO 文件
# 1. app/dao/task_dao.py
# 2. app/dao/memory_dao.py
# 3. app/dao/knowledge_dao.py
# 4. 更新 app/dao/__init__.py
```

### 步骤 5：创建 Schemas（1小时）

```bash
# 按顺序创建 Schema 文件
# 1. app/schemas/task.py
# 2. app/schemas/memory.py（注意命名冲突）
# 3. app/schemas/knowledge.py
# 4. 更新 app/schemas/__init__.py
```

### 步骤 6：建立记忆文档（30分钟）

```bash
# 创建记忆文档目录
mkdir -p docs/memory

# 创建记忆文档模板
# 1. docs/memory/iteration_summary.md
# 2. docs/memory/architecture_decisions.md
# 3. docs/memory/api_contracts.md
# 4. docs/memory/known_issues.md
```

### 步骤 7：编写测试用例（1小时）

```bash
# 创建测试文件
# tests/test_models.py
# tests/test_dao.py
```

### 步骤 8：文档更新与验证（30分钟）

```bash
# 更新数据库设计文档
# 更新迭代进度文档
# 运行所有测试
pytest tests/
```

---

## 🎯 完成标准

阶段 0 完成的标志：

1. ✅ 数据库中存在 4 张新表（task、memory_store、knowledge_graph、knowledge_relation）
2. ✅ 所有表的索引和外键约束正确
3. ✅ ORM 模型可以正常进行 CRUD 操作
4. ✅ DAO 层方法可以正确查询和操作数据
5. ✅ Pydantic Schemas 可以正确验证数据
6. ✅ 记忆文档目录结构完整，包含 4 个基础文档
7. ✅ 所有测试用例通过
8. ✅ 代码符合项目规范（类型注解、注释、日志）

---

## 📝 后续阶段准备

完成阶段 0 后，为后续阶段准备：

1. **阶段 1（任务规划系统）**：
   - 可以使用 `Task` 模型存储任务
   - 可以使用 `TaskDAO` 查询和更新任务状态

2. **阶段 3（分层记忆管理）**：
   - 可以使用 `MemoryStore` 模型存储记忆
   - 可以使用 `KnowledgeGraph` 构建知识图谱

3. **阶段 5（多角色支持）**：
   - 可以在 `metadata` 字段中存储角色相关配置

---

## ⚠️ 注意事项

1. **命名冲突**：
   - `app/models/memory.py`（ORM 模型）
   - `app/schemas/memory.py`（Pydantic Schema）
   - 导入时需要明确区分：`from app.models.memory import MemoryStore` vs `from app.schemas.memory import MemoryCreate`

2. **向量存储**：
   - 初期使用 MySQL 的 BLOB 字段存储向量
   - 后续可迁移到 ChromaDB 或 FAISS（记录在 `known_issues.md`）

3. **知识图谱**：
   - 初期使用 MySQL 实现简单的图结构
   - 如需复杂图查询，后续可迁移到 Neo4j（记录在 `known_issues.md`）

4. **数据迁移**：
   - 保留迁移脚本，便于后续回滚或重建
   - 使用版本号命名（001、002...）

---

**最后更新**：2025-10-19  
**负责人**：AI Agent  
**审核人**：待定

