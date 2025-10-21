<!-- 90c32e13-49d1-4cd5-9cf1-f3e9501d71fc 7db899cc-6975-40e6-b5b8-5932bccfda50 -->
# 阶段6：Agent编排器

## 目标

实现统一的Agent编排器（Orchestrator），整合现有的各个Agent和服务：

- 智能任务路由（简单对话 vs 复杂规划 vs 需要反思）
- 状态机管理（任务状态追踪）
- 异常处理与恢复机制
- 统一的执行流程

## 现状分析

当前系统有以下Agent和服务，但**相互独立，缺乏统一协调**：

- `ToolAgent` - 基础工具调用（在`/api/v1/chat`使用）
- `PlannerAgent` - 任务规划（独立使用）
- `ExecutorAgent` - 反思执行（在`/api/v1/reflection`使用）
- `RoleService` - 角色服务（在`/api/v1/general`和`/api/v1/customer_service`使用）

**问题**：

1. API接口各自创建Agent，逻辑重复
2. 缺乏智能路由（不知道何时用规划、何时用反思）
3. 没有统一的状态管理
4. 异常处理分散在各处

## 核心设计

### 1. 编排器架构

```
用户请求 → Orchestrator → 智能路由决策
                ↓
        ┌───────┼───────┐
        ↓       ↓       ↓
    SimpleChat  Planning  Reflection
    (ToolAgent) (Planner) (Executor)
        ↓       ↓       ↓
        └───────┼───────┘
                ↓
            统一响应
```

### 2. 任务路由策略

根据请求特征自动选择执行模式：

**简单对话模式**（ToolAgent）：

- 条件：简单问答、信息查询
- 示例："今天天气如何？"、"查询订单123"

**规划模式**（PlannerAgent）：

- 条件：多步骤任务、需要分解
- 示例："帮我分析并重构这个项目"、"制定学习计划"

**反思模式**（ExecutorAgent）：

- 条件：需要高质量输出、代码生成
- 示例："生成一个复杂的SQL查询"、"编写测试用例"

### 3. 状态机设计

```
IDLE → ROUTING → EXECUTING → COMPLETED
                ↓           ↓
              ERROR ←──────┘
                ↓
            RECOVERING → EXECUTING
```

## 实现计划

### 子任务1: 创建编排器核心类

**新增文件**：

- `app/core/orchestrator/__init__.py`
- `app/core/orchestrator/orchestrator.py` - 核心编排器
- `app/core/orchestrator/router.py` - 任务路由器
- `app/core/orchestrator/state_machine.py` - 状态机
- `app/core/orchestrator/schemas.py` - 编排器数据结构

**核心类设计**（`orchestrator.py`）：

```python
class Orchestrator:
    def __init__(self, db, llm, role_config):
        self.db = db
        self.llm = llm
        self.role_config = role_config
        
        # 初始化各个Agent
        self.tool_agent = ToolAgent(llm, tool_manager)
        self.planner_agent = PlannerAgent(task_dao, tool_manager)
        self.executor_agent = ExecutorAgent(llm, tool_manager)
        
        # 初始化路由器和状态机
        self.router = TaskRouter(llm)
        self.state_machine = StateMachine()
        
        # 初始化服务
        self.memory_service = MemoryService(...)
        self.knowledge_service = KnowledgeService(...)
    
    async def execute(self, request, conversation_id, user_id):
        """统一执行入口"""
        # 1. 智能路由决策
        route = await self.router.route(request)
        
        # 2. 根据路由选择Agent
        if route == "simple":
            result = await self._execute_simple(...)
        elif route == "planning":
            result = await self._execute_planning(...)
        elif route == "reflection":
            result = await self._execute_reflection(...)
        
        # 3. 更新记忆和知识
        await self._update_memory_and_knowledge(...)
        
        return result
```

### 子任务2: 实现任务路由器

**新增文件**：

- `app/core/orchestrator/router.py`

**路由决策逻辑**：

```python
class TaskRouter:
    async def route(self, request: str) -> str:
        """
        智能路由决策
        
        分析请求特征，决定使用哪个Agent：
        - 关键词匹配（"帮我规划"、"分析"、"重构"）
        - 复杂度评估（LLM判断）
        - 历史模式学习
        """
        # 1. 简单规则判断
        if self._is_simple_query(request):
            return "simple"
        
        # 2. 使用LLM判断复杂度
        complexity = await self._analyze_complexity(request)
        
        if complexity == "complex":
            return "planning"
        elif complexity == "quality_critical":
            return "reflection"
        else:
            return "simple"
```

### 子任务3: 实现状态机

**新增文件**：

- `app/core/orchestrator/state_machine.py`

**状态管理**：

```python
class StateMachine:
    def __init__(self):
        self.state = "IDLE"
        self.history = []
    
    def transition(self, new_state: str, context: Dict):
        """状态转换"""
        self.history.append({
            "from": self.state,
            "to": new_state,
            "timestamp": datetime.now(),
            "context": context
        })
        self.state = new_state
    
    def can_transition(self, target_state: str) -> bool:
        """检查是否可以转换到目标状态"""
        valid_transitions = {
            "IDLE": ["ROUTING"],
            "ROUTING": ["EXECUTING", "ERROR"],
            "EXECUTING": ["COMPLETED", "ERROR"],
            "ERROR": ["RECOVERING", "COMPLETED"],
            "RECOVERING": ["EXECUTING", "ERROR"]
        }
        return target_state in valid_transitions.get(self.state, [])
```

### 子任务4: 集成到RoleService

**修改文件**：

- `app/services/role_service.py`

**集成方式**：

```python
class RoleService:
    def __init__(self, db, llm, role_type):
        # ... 原有初始化 ...
        
        # 创建编排器
        self.orchestrator = Orchestrator(
            db=db,
            llm=llm,
            role_config=self.role_config,
            memory_service=self.memory_service,
            knowledge_service=self.knowledge_service
        )
    
    async def chat(self, request, stream=False):
        # 使用编排器处理请求
        result = await self.orchestrator.execute(
            request=request.content,
            conversation_id=conversation_id,
            user_id=request.user_id
        )
        return result
```

### 子任务5: 异常处理与恢复

**新增文件**：

- `app/core/orchestrator/error_handler.py`

**异常处理策略**：

```python
class ErrorHandler:
    async def handle_error(self, error, context):
        """
        处理错误并尝试恢复
        
        策略：
        1. 工具调用失败 → 重试或降级
        2. LLM超时 → 切换模型或简化请求
        3. 内存不足 → 清理缓存
        4. 规划失败 → 降级到简单模式
        """
        if isinstance(error, ToolExecutionError):
            return await self._recover_from_tool_error(error, context)
        elif isinstance(error, LLMTimeoutError):
            return await self._recover_from_llm_timeout(error, context)
        # ... 其他错误类型
```

### 子任务6: 测试和文档

**新增文件**：

- `tests/unit/test_orchestrator.py`
- `tests/integration/test_orchestrator_integration.py`
- `scripts/demo_stage6_orchestrator.py`
- `docs/plan/stage6_summary.md`

**测试场景**：

- 简单对话路由到ToolAgent
- 复杂任务路由到PlannerAgent
- 质量敏感任务路由到ExecutorAgent
- 异常恢复机制
- 状态机转换正确性

## 技术要点

1. **智能路由**：结合规则和LLM判断，自动选择最佳执行模式
2. **状态追踪**：完整的状态转换历史，便于调试和监控
3. **异常恢复**：多级降级策略，提高系统鲁棒性
4. **性能优化**：缓存路由决策，避免重复LLM调用
5. **可观测性**：详细的日志和指标，便于监控

## 验收标准

- [ ] 编排器能正确路由3种任务类型
- [ ] 状态机转换逻辑正确
- [ ] 异常能自动恢复或优雅降级
- [ ] 集成到RoleService，角色API正常工作
- [ ] 演示脚本成功运行，展示智能路由

## 文件清单

**新增**：

- `app/core/orchestrator/__init__.py`
- `app/core/orchestrator/orchestrator.py`
- `app/core/orchestrator/router.py`
- `app/core/orchestrator/state_machine.py`
- `app/core/orchestrator/error_handler.py`
- `app/core/orchestrator/schemas.py`
- `tests/unit/test_orchestrator.py`
- `tests/integration/test_orchestrator_integration.py`
- `scripts/demo_stage6_orchestrator.py`
- `docs/plan/stage6_summary.md`

**修改**：

- `app/services/role_service.py` - 集成Orchestrator
- `app/api/v1/general.py` - 使用编排器
- `app/api/v1/customer_service.py` - 使用编排器

## 预估工时

- 子任务1: 编排器核心类 - 2小时
- 子任务2: 任务路由器 - 2小时
- 子任务3: 状态机 - 1.5小时
- 子任务4: 集成到RoleService - 1.5小时
- 子任务5: 异常处理 - 2小时
- 子任务6: 测试和文档 - 2小时

**总计**: 约11小时（1.5个工作日）

### To-dos

- [ ] 创建角色配置模块（role_config.py + YAML配置文件）
- [ ] 实现角色管理器（RoleManager - 加载、过滤工具、获取策略）
- [ ] 创建角色Service层（RoleService - 应用记忆策略）
- [ ] 新增角色专属API接口（general.py + customer_service.py）
- [ ] 集成记忆策略控制到服务层
- [ ] 编写测试和演示脚本