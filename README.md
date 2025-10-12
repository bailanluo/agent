# Agent 项目 - 智能对话助手

一个基于 **LangChain** 和 **LangGraph** 的智能 Agent 系统，能够根据用户输入自动规划任务流程并调用工具完成复杂任务。

> 🎉 **MVP 版本已完成！** 包含基础对话、工具调用（MySQL）、流式响应和 Web 界面。

---

## 🚀 快速开始

### 1. 环境准备

```bash
# 激活 Conda 环境
conda activate transformer

# 安装依赖（如果还没安装）
pip install -r requirements.txt

# 配置环境变量
# 复制 .env.example 为 .env，填入你的配置
```

### 2. 初始化数据库

```bash
# 创建数据库和表
python scripts/init_db.py
```

### 3. 启动服务

```bash
# 方式1：使用启动脚本（推荐）
python scripts/run_dev.py

# 方式2：直接使用 uvicorn
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 4. 访问服务

- **Web 界面**: http://localhost:8000/
- **API 文档**: http://localhost:8000/docs
- **健康检查**: http://localhost:8000/health

---

## ✨ 核心功能

### 已实现功能（v0.1.0）

1. **智能对话** ✅
   - 支持多轮对话
   - 上下文记忆（最近20条消息）
   - 流式和非流式响应

2. **工具调用** ✅  
   - MySQL 数据库查询
   - 自动工具选择和调用
   - 基于 **LangGraph create_react_agent**（开源框架）

3. **会话管理** ✅
   - 创建、查询、更新、删除会话
   - 会话列表和详情
   - 软删除

4. **Web 界面** ✅
   - 简洁现代的对话界面
   - 支持会话切换
   - 流式输出可视化

---

## 🏗️ 技术架构

### 开源框架（MIT License，可商用）

| 框架 | 版本 | 用途 |
|------|------|------|
| **LangChain** | 0.3.27 | LLM 适配、工具标准 |
| **LangGraph** | 0.6.10 | Agent 工作流、任务规划 ⭐ |
| **FastAPI** | 0.119.0 | Web 框架 |
| **SQLAlchemy** | 2.0.44 | ORM |
| **Pydantic** | 2.11.9 | 数据验证 |

### 六层架构

```
Web 界面 → API 层 → Service 层 → DAO 层 → Models 层 → 数据库
            ↓
        Agent 层（LangGraph）→ 工具层（LangChain Tools）
```

---

## 🤖 Agent 能力展示

### 示例1：简单对话

**用户**: 你好，请介绍一下你自己。  
**Agent**: 你好！我是一个智能助手，可以帮你查询数据库、分析数据...

### 示例2：自动工具调用（LangGraph）

**用户**: 请帮我查询数据库中有多少个用户？  

**Agent 执行流程**（自动）:
1. 🤔 理解意图：需要查询用户数量
2. 🔧 调用工具1：`SHOW TABLES`（先看有哪些表）
3. 🔧 调用工具2：`SELECT COUNT(*) FROM user`（统计用户）
4. 💬 返回结果：根据查询结果，数据库中目前有 **1 个用户**。

> 这就是 LangGraph 的威力：**自动多轮工具调用和决策**！

---

## 📖 项目文档

完整文档位于 `docs/` 目录：

- [📋 迭代计划](docs/迭代计划.md) - 8个阶段的详细规划
- [🏗️ 项目架构](docs/项目架构.md) - 系统架构和目录结构
- [📏 开发规范](docs/开发规范.md) - 代码规范和最佳实践
- [🗄️ 数据库设计](docs/数据库设计.md) - 数据库表结构和 SQL
- [📊 实施进度](docs/实施进度.md) - 详细的执行记录
- [🎉 MVP完成报告](docs/MVP完成报告.md) - 项目总结
- [📦 开源框架使用说明](docs/开源框架使用说明.md) - 开源组件说明

---

## 🛠️ 已实现的工具

| 工具名称 | 功能 | 安全限制 |
|---------|------|---------|
| mysql_query | MySQL 数据库查询 | 仅支持 SELECT/SHOW/DESC |

### 工具使用示例

```python
from app.tools.manager import tool_manager
from app.tools.database.mysql_tool import MySQLQueryTool

# 注册工具
mysql_tool = MySQLQueryTool()
tool_manager.register_tool(mysql_tool)

# 执行工具
result = tool_manager.execute_tool(
    "mysql_query",
    query="SELECT * FROM user LIMIT 5"
)
```

---

## 🎯 如何添加新工具

基于 LangChain 标准，添加新工具非常简单：

```python
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

# 1. 定义工具输入
class YourToolInput(BaseModel):
    param: str = Field(..., description="参数说明")

# 2. 实现工具类
class YourTool(BaseTool):
    name = "your_tool_name"
    description = "工具描述"
    args_schema = YourToolInput
    
    def _run(self, param: str):
        # 实现工具逻辑
        return "结果"

# 3. 注册工具
tool_manager.register_tool(YourTool())
```

**LangGraph Agent 会自动识别和调用新工具**，无需修改 Agent 代码！

---

## 📊 性能指标

- **LLM 响应时间**: 3-4秒（非流式）
- **流式首字节**: 约1.5秒
- **工具调用延迟**: < 100ms
- **数据库查询**: 5-10ms
- **并发支持**: 约50并发（单机）

---

## 📂 项目结构

```
customer/
├── app/                    # 应用代码
│   ├── utils/             # ⭐ 公用组件（config, logger, exceptions）
│   ├── models/            # 数据模型（SQLAlchemy）
│   ├── dao/               # 数据访问层
│   ├── services/          # 业务服务层
│   ├── core/              # Agent 核心
│   │   ├── llm/          # LLM 适配（LangChain）
│   │   ├── agent/        # Agent 实现（LangGraph）⭐
│   │   └── memory/       # 记忆管理
│   ├── tools/             # 工具层（LangChain Tools）⭐
│   ├── api/               # API 路由（FastAPI）
│   ├── middleware/        # 中间件
│   └── schemas/           # 数据校验（Pydantic）
├── config/                # 配置文件
├── docs/                  # 项目文档（6个文档）
├── scripts/               # 脚本文件（7个脚本）
├── web/                   # Web 界面
├── .env                   # 环境变量（不提交）
├── requirements.txt       # 依赖清单
└── README.md              # 本文件
```

---

## 🧪 测试

项目包含完整的测试脚本：

```bash
# 测试公用组件
python scripts/test_utils.py

# 测试数据库层
python scripts/test_dao_service.py

# 测试 LLM
python scripts/test_llm.py

# 测试工具系统
python scripts/test_tools.py

# 测试 LangGraph Agent
python scripts/test_tool_agent.py

# 测试 API
python scripts/test_api.py
python scripts/test_conversation_api.py
python scripts/test_chat_api.py
```

---

## 🔮 后续计划

### 第11阶段：更多工具（计划中）
- [ ] 文件操作工具
- [ ] PowerShell 工具
- [ ] HTTP 请求工具
- [ ] Playwright 工具

### 第12阶段：高级功能（计划中）
- [ ] 记忆压缩（LLM 摘要）
- [ ] 多模态支持（图片理解）
- [ ] RAG 知识库（Chroma）
- [ ] 复杂任务规划

---

## 📋 开发规范

开发前请阅读：
- [开发规范](docs/开发规范.md) - 代码规范、命名规则
- [项目架构](docs/项目架构.md) - 架构设计、目录说明

**核心规范**:
1. 所有代码必须有中文注释
2. 使用统一的日志工具（`app.utils.logger`）
3. 遵循 PEP 8 代码风格
4. 优先使用公用组件

---

## 🙏 致谢

本项目基于以下优秀的开源框架（全部 MIT License）：

- [LangChain](https://python.langchain.com/) - LLM 应用开发框架
- [LangGraph](https://langchain-ai.github.io/langgraph/) - Agent 工作流框架 ⭐
- [FastAPI](https://fastapi.tiangolo.com/) - 现代 Web 框架
- [SQLAlchemy](https://www.sqlalchemy.org/) - Python ORM
- [Pydantic](https://docs.pydantic.dev/) - 数据验证

---

## 📄 许可证

本项目使用的所有开源组件均为 MIT License，**可商用**。

---

## 📧 联系方式

如有问题，请查看文档或提交 Issue。

---

**最后更新**: 2025-10-12  
**版本**: v0.1.0（MVP + 工具系统）  
**状态**: ✅ 可用  
**开源框架**: LangChain + LangGraph + FastAPI
