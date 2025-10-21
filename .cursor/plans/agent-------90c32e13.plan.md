<!-- 90c32e13-49d1-4cd5-9cf1-f3e9501d71fc fa937b6b-6def-4f86-a72a-d28348e6b3cb -->
# 阶段5：多角色支持系统

## 目标

实现多角色Agent系统，支持：

- 角色配置管理（YAML文件）
- 角色隔离的工具权限
- 角色专属的记忆策略
- 独立的API接口（通用助手、电商客服）

## 核心设计

### 1. 角色配置结构

每个角色包含：

- 系统提示词（system_prompt）
- 工具权限列表（allowed_tools）
- 记忆策略配置（memory_strategy）
- 角色元信息（name, description, type）

### 2. 记忆策略差异

**通用助手**：

- 启用短期记忆 ✓
- 启用长期记忆 ✓
- 启用知识图谱 ✓
- 用户隔离：是

**电商客服**：

- 启用短期记忆 ✓（仅会话级）
- 启用长期记忆 ✗（多用户共享场景）
- 启用知识图谱 ✗
- 预留RAG知识库接口 ✓

## 实现计划

### 子任务1: 创建角色配置模块

**新增文件**：

- `app/core/roles/__init__.py`
- `app/core/roles/role_config.py` - 角色配置加载器
- `app/core/roles/role_manager.py` - 角色管理器
- `app/core/roles/configs/general.yaml` - 通用助手配置
- `app/core/roles/configs/customer_service.yaml` - 电商客服配置

**角色配置示例**（`general.yaml`）：

```yaml
name: "通用助手"
type: "general"
description: "智能通用助手，支持完整记忆和推理能力"

system_prompt: |
  你是一个智能通用助手，具备以下能力：
  - 任务规划和分解
  - 工具调用
  - 长期记忆用户偏好
  - 知识图谱推理

allowed_tools:
  - "*"  # 允许所有工具

memory_strategy:
  short_term: true
  long_term: true
  knowledge_graph: true
  user_isolated: true
  retention_days: 90
```

**电商客服配置示例**（`customer_service.yaml`）：

```yaml
name: "电商客服"
type: "customer_service"
description: "电商客服助手，处理订单、商品咨询等"

system_prompt: |
  你是电商平台的智能客服，专注于：
  - 订单查询和处理
  - 商品咨询
  - 售后服务
  请保持专业、礼貌、高效。

allowed_tools:
  - "mysql_query"  # 查询订单数据库
  - "web_search"   # 搜索商品信息
  # 不允许使用文件操作等工具

memory_strategy:
  short_term: true  # 仅会话级记忆
  long_term: false  # 不记忆用户信息（多用户场景）
  knowledge_graph: false
  user_isolated: false
  rag_enabled: true  # 预留RAG知识库
  retention_days: 1
```

### 子任务2: 实现角色管理器

**修改文件**：

- `app/core/roles/role_manager.py`

**核心功能**：

```python
class RoleManager:
    def __init__(self):
        self.roles = {}  # 角色缓存
        self._load_all_roles()
    
    def _load_all_roles(self):
        """从configs目录加载所有角色配置"""
        pass
    
    def get_role(self, role_type: str) -> RoleConfig:
        """获取指定角色配置"""
        pass
    
    def filter_tools(self, role_type: str, all_tools: List) -> List:
        """根据角色权限过滤工具"""
        pass
    
    def get_memory_strategy(self, role_type: str) -> Dict:
        """获取角色的记忆策略"""
        pass
```

### 子任务3: 创建角色专属Service层

**新增文件**：

- `app/services/role_service.py`

**核心功能**：

- 根据角色类型初始化Agent
- 应用角色专属的记忆策略
- 过滤工具权限
- 构建角色上下文

### 子任务4: 新增角色专属API接口

**新增文件**：

- `app/api/v1/general.py` - 通用助手接口
- `app/api/v1/customer_service.py` - 电商客服接口

**通用助手接口**（`/api/v1/general/chat`）：

```python
@router.post("/chat", summary="通用助手对话")
async def general_chat(
    request: MessageSend,
    db: Session = Depends(get_database),
    llm: BaseLLM = Depends(get_llm_instance)
):
    role_service = RoleService(db, llm, role_type="general")
    return await role_service.chat(request)
```

**电商客服接口**（`/api/v1/customer_service/chat`）：

```python
@router.post("/chat", summary="电商客服对话")
async def cs_chat(
    request: MessageSend,
    db: Session = Depends(get_database),
    llm: BaseLLM = Depends(get_llm_instance)
):
    role_service = RoleService(db, llm, role_type="customer_service")
    return await role_service.chat(request)
```

**注册路由**（`app/main.py`）：

```python
from app.api.v1 import general, customer_service

app.include_router(general.router, prefix="/api/v1/general")
app.include_router(customer_service.router, prefix="/api/v1/customer_service")
```

### 子任务5: 集成记忆策略控制

**修改文件**：

- `app/services/role_service.py`
- `app/services/memory_service.py`

**记忆策略应用**：

```python
class RoleService:
    def _apply_memory_strategy(self, role_config: RoleConfig):
        """应用角色的记忆策略"""
        strategy = role_config.memory_strategy
        
        if not strategy.get("long_term"):
            # 禁用长期记忆
            self.memory_service.disable_long_term_memory()
        
        if not strategy.get("knowledge_graph"):
            # 禁用知识图谱
            self.knowledge_service = None
        
        if strategy.get("rag_enabled"):
            # 启用RAG（预留接口）
            self.rag_service = None  # 待实现
```

### 子任务6: 测试和文档

**新增文件**：

- `tests/unit/test_role_manager.py`
- `scripts/demo_stage5_roles.py`
- `docs/plan/stage5_summary.md`

**测试内容**：

- 角色配置加载
- 工具权限过滤
- 记忆策略应用
- 多角色API调用

## 技术要点

1. **配置热加载**：支持修改YAML后重新加载（可选）
2. **工具权限**：通配符支持（`*` 表示全部，`mysql_*` 表示所有MySQL工具）
3. **向后兼容**：保留原有 `/api/v1/chat` 接口，默认使用通用助手
4. **扩展性**：预留RAG接口，方便后续集成知识库

## 验收标准

- [ ] 成功加载2个角色配置（通用助手、电商客服）
- [ ] 通用助手API正常工作，具备完整记忆能力
- [ ] 电商客服API正常工作，仅使用会话级记忆
- [ ] 工具权限过滤正确（电商客服不能访问受限工具）
- [ ] 演示脚本成功运行

## 文件清单

**新增**：

- `app/core/roles/__init__.py`
- `app/core/roles/role_config.py`
- `app/core/roles/role_manager.py`
- `app/core/roles/configs/general.yaml`
- `app/core/roles/configs/customer_service.yaml`
- `app/services/role_service.py`
- `app/api/v1/general.py`
- `app/api/v1/customer_service.py`
- `tests/unit/test_role_manager.py`
- `scripts/demo_stage5_roles.py`
- `docs/plan/stage5_summary.md`

**修改**：

- `app/main.py` - 注册新路由
- `app/services/memory_service.py` - 支持策略控制

## 预估工时

- 子任务1: 角色配置模块 - 1小时
- 子任务2: 角色管理器 - 1.5小时
- 子任务3: 角色Service层 - 2小时
- 子任务4: API接口 - 1小时
- 子任务5: 记忆策略集成 - 1.5小时
- 子任务6: 测试和文档 - 1小时

**总计**: 约8小时（1个工作日）

### To-dos

- [ ] 创建角色配置模块（role_config.py + YAML配置文件）
- [ ] 实现角色管理器（RoleManager - 加载、过滤工具、获取策略）
- [ ] 创建角色Service层（RoleService - 应用记忆策略）
- [ ] 新增角色专属API接口（general.py + customer_service.py）
- [ ] 集成记忆策略控制到服务层
- [ ] 编写测试和演示脚本