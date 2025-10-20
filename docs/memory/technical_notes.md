# 技术笔记

## 数据库相关

### 外键约束问题解决
**问题**: 在创建知识图谱表时遇到外键约束错误
```
Referencing column 'conversation_id' and referenced column 'id' in foreign key constraint 'fk_task_conversation' are incompatible.
```

**原因**: 现有表的字段类型与新建表的字段类型不匹配
- 现有表使用 `BIGINT`
- 新建表使用 `BIGINT UNSIGNED`

**解决方案**: 统一使用 `BIGINT` 类型，保持与现有表一致

**经验教训**: 
- 在设计新表时，需要检查现有表的结构
- 外键字段类型必须完全匹配
- 使用 MCP 工具可以更方便地检查表结构

### MCP MySQL 工具使用
**优势**:
- 直观的数据库操作界面
- 自动处理连接管理
- 支持复杂的 SQL 查询
- 提供详细的错误信息

**使用技巧**:
- 先使用 `listAllDatabases` 检查连接
- 使用 `describeTable` 查看表结构
- 使用 `query` 执行自定义 SQL
- 使用 `listTables` 验证表创建结果

## 代码质量

### 类型提示最佳实践
```python
# 好的做法
def create_task(self, 
               conversation_id: int,
               task_type: str,
               description: str,
               parent_task_id: Optional[int] = None) -> Task:
    """创建新任务"""
    pass

# 避免的做法
def create_task(self, conversation_id, task_type, description, parent_task_id=None):
    pass
```

### 错误处理模式
```python
try:
    # 数据库操作
    result = self.db.execute(query)
    self.db.commit()
    return result
except SQLAlchemyError as e:
    self.db.rollback()
    logger.error(f"操作失败: {str(e)}")
    raise
```

### 文档字符串规范
```python
def method_name(self, param1: int, param2: str) -> ReturnType:
    """
    方法描述
    
    参数:
        param1: 参数1描述
        param2: 参数2描述
    
    返回:
        ReturnType: 返回值描述
    
    异常:
        SomeException: 异常描述
    """
    pass
```

## 性能优化

### 数据库查询优化
1. **索引使用**: 为常用查询字段创建索引
2. **分页查询**: 避免一次性加载大量数据
3. **批量操作**: 使用批量插入/更新减少数据库往返
4. **查询优化**: 使用适当的 JOIN 和 WHERE 条件

### 内存管理
1. **连接池**: 使用数据库连接池管理连接
2. **对象复用**: 避免重复创建相同对象
3. **垃圾回收**: 及时释放不需要的资源

## 安全考虑

### 数据验证
- 使用 Pydantic 进行输入验证
- 设置合理的字段约束
- 验证数据类型和范围

### SQL 注入防护
- 使用参数化查询
- 避免字符串拼接 SQL
- 使用 ORM 的查询构建器

### 权限控制
- 基于用户 ID 的数据隔离
- 验证用户权限
- 记录敏感操作日志

## 测试策略

### 单元测试
- 测试每个 DAO 方法
- 测试数据验证逻辑
- 测试错误处理

### 集成测试
- 测试数据库操作
- 测试 API 端点
- 测试数据流

### 性能测试
- 测试数据库查询性能
- 测试并发操作
- 测试内存使用

## 部署考虑

### 数据库迁移
- 使用版本化的迁移脚本
- 支持回滚操作
- 测试迁移脚本

### 配置管理
- 使用环境变量
- 支持多环境配置
- 敏感信息加密

### 监控和日志
- 记录关键操作
- 监控性能指标
- 设置告警机制

## 常见问题

### 1. 数据库连接问题
**症状**: 连接超时或连接失败
**解决方案**: 
- 检查数据库配置
- 验证网络连接
- 检查连接池设置

### 2. 外键约束错误
**症状**: 创建表时外键约束失败
**解决方案**:
- 检查字段类型匹配
- 验证引用的表存在
- 检查字段约束

### 3. 性能问题
**症状**: 查询速度慢
**解决方案**:
- 添加适当的索引
- 优化查询语句
- 使用分页查询

## 开发工具

### 推荐工具
- **数据库管理**: MySQL Workbench, DBeaver
- **API 测试**: Postman, Insomnia
- **代码质量**: Black, isort, mypy
- **测试**: pytest, coverage

### VS Code 扩展
- Python
- Pylance
- SQLTools
- GitLens

## 学习资源

### 官方文档
- [FastAPI 文档](https://fastapi.tiangolo.com/)
- [SQLAlchemy 文档](https://docs.sqlalchemy.org/)
- [Pydantic 文档](https://docs.pydantic.dev/)

### 最佳实践
- [FastAPI 最佳实践](https://fastapi.tiangolo.com/tutorial/bigger-applications/)
- [SQLAlchemy 最佳实践](https://docs.sqlalchemy.org/en/20/orm/quickstart.html)
- [Python 类型提示](https://docs.python.org/3/library/typing.html)

---

**最后更新**: 2025-10-19  
**更新人**: AI Assistant  
**版本**: v0.1.0
