# 如何添加 MCP 工具

> 像 Cursor 一样，通过配置文件让 Agent 自动发现和调用 MCP 工具

---

## 🎯 核心概念

**MCP (Model Context Protocol)** 是一个开放协议，允许 Agent 通过配置文件自动调用外部工具。

**你的系统已经支持：**
- ✅ 读取 `~/.cursor/mcp.json` 配置
- ✅ 自动连接 MCP 服务器
- ✅ 自动发现并注册工具
- ✅ Agent 自主选择和调用工具

---

## 📋 添加新 MCP 工具的步骤

### 步骤1：编辑 MCP 配置文件

**配置文件位置**：项目根目录下的 `mcp.json`

**当前配置**：
```json
{
  "mcpServers": {
    "mysql": {
      "command": "npx",
      "args": ["-y", "@data_wise/database-mcp"],
      "env": {
        "DB_TYPE": "mysql",
        "DB_HOST": "127.0.0.1",
        "DB_PORT": "3306",
        "DB_USER": "root",
        "DB_PASSWORD": "123456",
        "DB_NAME": "agent_db",
        "DB_CHARSET": "utf8mb4"
      }
    }
  }
}
```

**可选的 MCP 服务器示例**（暂时注释）：
```json
{
  "mcpServers": {
    "mysql": {...},
    
    // 以下是可选的 MCP 服务器，需要时可以取消注释
    /*
    "postgres": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-postgres", 
               "postgresql://user:pass@host:port/database"]
    },
    "playwright": {
      "command": "npx",
      "args": ["-y", "@playwright/mcp@latest"]
    },
    "context7": {
      "command": "npx",
      "args": ["-y", "@upstash/context7-mcp", "--api-key", "your-key"]
    }
    */
  }
}
```

### 步骤2：添加新的 MCP 服务器

只需在 `mcpServers` 中添加新的配置：

```json
{
  "mcpServers": {
    // ... 现有配置 ...
    
    "新服务器名称": {
      "command": "npx",              // 启动命令
      "args": [                      // 命令参数
        "-y",                        // 自动确认安装
        "@包名/mcp-服务器"            // npm 包名
      ],
      "env": {                       // 环境变量（可选）
        "API_KEY": "your-api-key",
        "CONFIG": "value"
      }
    }
  }
}
```

### 步骤3：重启 Agent 服务

```bash
# 停止旧服务
Get-Job | Stop-Job

# 重启服务
python scripts/run_dev.py
```

**完成！** 新工具会自动加载并可用。

---

## 📚 常用 MCP 工具示例

### 1. 文件系统操作

```json
"filesystem": {
  "command": "npx",
  "args": ["-y", "@modelcontextprotocol/server-filesystem", "/path/to/allowed/dir"]
}
```

### 2. GitHub 集成

```json
"github": {
  "command": "npx",
  "args": ["-y", "@modelcontextprotocol/server-github"],
  "env": {
    "GITHUB_TOKEN": "your-github-token"
  }
}
```

### 3. Google Drive

```json
"gdrive": {
  "command": "npx",
  "args": ["-y", "@modelcontextprotocol/server-gdrive"]
}
```

### 4. Slack 集成

```json
"slack": {
  "command": "npx",
  "args": ["-y", "@modelcontextprotocol/server-slack"],
  "env": {
    "SLACK_BOT_TOKEN": "xoxb-your-token",
    "SLACK_TEAM_ID": "T01234567"
  }
}
```

### 5. 天气服务

```json
"weather": {
  "command": "npx",
  "args": ["-y", "@modelcontextprotocol/server-weather"],
  "env": {
    "WEATHER_API_KEY": "your-api-key"
  }
}
```

---

## 🔍 查找更多 MCP 工具

### MCP 官方工具列表

访问：https://github.com/modelcontextprotocol/servers

常见类别：
- **数据库**：MySQL, PostgreSQL, MongoDB, SQLite
- **云服务**：AWS, Google Cloud, Azure
- **开发工具**：Git, Docker, Kubernetes
- **协作工具**：Slack, Discord, Notion
- **文件操作**：本地文件系统, S3, FTP

### npm 搜索

```bash
npm search mcp server
```

---

## ⚙️ 配置说明

### 必需字段

| 字段 | 说明 | 示例 |
|------|------|------|
| `command` | 启动命令 | `"npx"` |
| `args` | 命令参数（数组） | `["-y", "@pkg/mcp"]` |

### 可选字段

| 字段 | 说明 | 示例 |
|------|------|------|
| `env` | 环境变量 | `{"API_KEY": "xxx"}` |

---

## 🎮 启用/禁用 MCP 工具

### 全局开关

**编辑 `app/api/v1/chat.py`：**

```python
# 启用 MCP 工具（默认）
register_all_tools(enable_mcp=True)

# 禁用 MCP 工具
register_all_tools(enable_mcp=False)
```

### 临时禁用某个服务器

在 `mcp.json` 中注释掉对应的配置：

```json
{
  "mcpServers": {
    "mysql": {...},
    // "playwright": {...}  ← 临时禁用
  }
}
```

---

## 🧪 测试 MCP 工具

### 运行测试脚本

```bash
python scripts/test_mcp_integration.py
```

**预期输出**：
```
✓ 发现 4 个 MCP 服务器
✓ 成功创建 20+ 个 MCP 工具
✓ 工具注册完成
```

### 在对话中测试

```
用户: 请列出 MySQL 数据库中的所有表

Agent: (自动调用 mcp_mysql_listTables 工具)
      数据库中有以下表：
      - users
      - conversations
      - messages
```

---

## ⚠️ 注意事项

### 1. 需要 Node.js

MCP 工具需要 Node.js 环境：

**安装 Node.js**：
1. 访问 https://nodejs.org/
2. 下载 LTS 版本（推荐 18.x 或 20.x）
3. 安装后验证：`node --version`

**如果不想安装 Node.js**：
- 只使用自定义 Python 工具
- 设置 `enable_mcp=False`

### 2. 首次启动较慢

MCP 服务器首次启动时会：
- 下载 npm 包（如果未安装）
- 初始化进程
- 发现工具

**预计耗时**：5-10 秒

### 3. 环境变量安全

**不要把敏感信息提交到 Git！**

项目已配置 `.gitignore` 忽略 `mcp.json` 文件。

**推荐做法**：
1. 复制 `mcp.json.example` 为 `mcp.json`
2. 在 `mcp.json` 中填写真实的密码和密钥
3. `mcp.json` 不会被提交到 Git

**团队协作**：
- 提交 `mcp.json.example`（不含敏感信息）
- 每个开发者根据模板创建自己的 `mcp.json`

### 4. 工具命名

MCP 工具会自动添加 `mcp_` 前缀，例如：
- MCP 工具：`query` → Agent 中的名称：`mcp_query`
- 避免与自定义工具名称冲突

---

## 🔧 故障排除

### 问题1：工具未加载

**检查步骤**：
1. 确认 `mcp.json` 格式正确（JSON 语法）
2. 运行测试：`python scripts/test_mcp_integration.py`
3. 查看日志中的错误信息

### 问题2：npx 命令未找到

**解决方案**：
- 安装 Node.js
- 或禁用 MCP：`enable_mcp=False`

### 问题3：MCP 服务器启动失败

**可能原因**：
- npm 包名错误
- 网络问题（无法下载包）
- 环境变量配置错误

**查看详细日志**：
```python
# 日志位于 logs/app.log
# 搜索包含 "MCP" 的行
```

---

## 💡 最佳实践

### 1. 混合使用自定义工具和 MCP 工具

```
自定义工具 (Python)           MCP 工具 (npx)
├─ mysql_query              ├─ mcp_mysql_listTables
├─ business_logic           ├─ mcp_browser_navigate
└─ custom_api_call          └─ mcp_github_search

优势互补：
- 自定义工具：性能好、完全可控
- MCP 工具：快速集成、生态丰富
```

### 2. 按需启用

不要一次性启用所有 MCP 服务器，只启用需要的：
- 减少启动时间
- 降低资源占用
- 提高稳定性

### 3. 测试新工具

添加新 MCP 工具后：
1. 先运行测试脚本验证
2. 在对话中手动测试
3. 确认无误后部署

---

## 📖 相关文档

- **添加自定义工具**：`docs/添加新工具指南.md`
- **项目架构**：`docs/项目架构.md`
- **MCP 官方文档**：https://modelcontextprotocol.io

---

## 🎉 总结

添加新 MCP 工具非常简单：

1. ✏️ 编辑 `~/.cursor/mcp.json`
2. ➕ 添加新服务器配置
3. 🔄 重启 Agent 服务
4. ✅ 完成！自动可用

**像 Cursor 一样，配置即可用！** 🚀

