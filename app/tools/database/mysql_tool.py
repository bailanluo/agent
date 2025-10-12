"""
文件名: mysql_tool.py
功能: MySQL 查询工具
作者: Agent Team
创建时间: 2025-10-12
"""

from typing import Any, Type, List, Dict
import re

from pydantic import BaseModel, Field
import pymysql

from app.tools.base import AgentTool, ToolInput
from app.utils.config import config
from app.utils.logger import get_logger
from app.utils.exceptions import ToolExecutionError

logger = get_logger(__name__)


class MySQLQueryInput(ToolInput):
    """
    MySQL 查询工具输入
    
    字段:
        query (str): SQL 查询语句
    """
    
    query: str = Field(..., description="要执行的 SQL 查询语句（仅支持 SELECT）")


class MySQLQueryTool(AgentTool):
    """
    MySQL 查询工具
    
    功能：
    - 执行 SELECT 查询
    - 限制查询类型（禁止 INSERT、UPDATE、DELETE、DROP 等危险操作）
    - 限制返回行数
    - 格式化查询结果
    """
    
    name: str = "mysql_query"
    description: str = """执行 MySQL 数据库查询。
    
使用场景：
- 查询数据库中的数据
- 统计分析数据
- 检查表结构

限制：
- 仅支持 SELECT 查询
- 最多返回 1000 行数据

示例：
- SELECT * FROM user LIMIT 10;
- SELECT COUNT(*) FROM conversation WHERE user_id = 1;
"""
    args_schema: Type[BaseModel] = MySQLQueryInput
    
    def __init__(self):
        """初始化 MySQL 工具"""
        super().__init__()
        
        # 从配置中获取数据库连接信息
        self.host = config.get("database.mysql.host", "localhost")
        self.port = config.get("database.mysql.port", 3306)
        self.user = config.get("database.mysql.user", "root")
        self.password = config.get("database.mysql.password", "")
        self.database = config.get("database.mysql.database", "agent_db")
        self.max_rows = config.get("tools.database.max_rows", 1000)
    
    def execute(self, query: str) -> Dict[str, Any]:
        """
        执行 MySQL 查询
        
        参数:
            query (str): SQL 查询语句
        
        返回:
            Dict[str, Any]: 查询结果
        
        异常:
            ToolExecutionError: 查询不安全或执行失败时抛出
        """
        # 安全检查：只允许 SELECT 查询
        if not self._is_safe_query(query):
            raise ToolExecutionError(
                "不安全的查询：仅支持 SELECT 语句",
                tool_name=self.name,
                details={"query": query}
            )
        
        # 执行查询
        connection = None
        try:
            # 连接数据库
            connection = pymysql.connect(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                database=self.database,
                charset='utf8mb4',
                cursorclass=pymysql.cursors.DictCursor  # 返回字典格式
            )
            
            with connection.cursor() as cursor:
                # 执行查询
                cursor.execute(query)
                
                # 获取结果（限制行数）
                results = cursor.fetchmany(self.max_rows)
                row_count = len(results)
                
                # 检查是否还有更多数据
                has_more = cursor.fetchone() is not None
                
                self.logger.info(
                    "MySQL 查询执行成功",
                    row_count=row_count,
                    has_more=has_more
                )
                
                return {
                    "success": True,
                    "data": results,
                    "row_count": row_count,
                    "has_more": has_more,
                    "message": f"查询成功，返回 {row_count} 行数据" + (" (还有更多数据)" if has_more else "")
                }
                
        except pymysql.Error as e:
            self.logger.error(
                "MySQL 查询失败",
                error=str(e),
                query=query
            )
            raise ToolExecutionError(
                f"MySQL 查询失败: {str(e)}",
                tool_name=self.name,
                details={"query": query, "error": str(e)}
            )
        finally:
            if connection:
                connection.close()
    
    def _is_safe_query(self, query: str) -> bool:
        """
        检查查询是否安全
        
        参数:
            query (str): SQL 查询语句
        
        返回:
            bool: 是否安全
        """
        # 转换为小写并移除多余空格
        query_lower = re.sub(r'\s+', ' ', query.strip().lower())
        
        # 危险关键字列表
        dangerous_keywords = [
            'insert', 'update', 'delete', 'drop', 'create', 'alter',
            'truncate', 'replace', 'rename', 'grant', 'revoke'
        ]
        
        # 检查是否包含危险关键字
        for keyword in dangerous_keywords:
            if re.search(rf'\b{keyword}\b', query_lower):
                self.logger.warning(
                    "检测到危险SQL关键字",
                    keyword=keyword,
                    query=query
                )
                return False
        
        # 必须是 SELECT 查询
        if not query_lower.startswith('select') and not query_lower.startswith('show') and not query_lower.startswith('desc'):
            return False
        
        return True

