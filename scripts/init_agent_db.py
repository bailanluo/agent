"""
文件名: init_agent_db.py
功能: 执行智能体系统数据库初始化脚本
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.models.database import engine, SessionLocal
from app.utils.logger import get_logger
from sqlalchemy import text

logger = get_logger(__name__)


def execute_sql_file(sql_file_path: str) -> bool:
    """
    执行 SQL 文件
    
    参数:
        sql_file_path (str): SQL 文件路径
    
    返回:
        bool: 执行是否成功
    """
    try:
        with open(sql_file_path, 'r', encoding='utf-8') as f:
            sql_content = f.read()
        
        # 分割 SQL 语句（按分号分割）
        sql_statements = [stmt.strip() for stmt in sql_content.split(';') if stmt.strip()]
        
        with engine.connect() as conn:
            for statement in sql_statements:
                if statement.upper().startswith('SELECT'):
                    # 对于 SELECT 语句，执行并打印结果
                    result = conn.execute(text(statement))
                    for row in result:
                        logger.info(f"SQL 结果: {row}")
                else:
                    # 对于 DDL 语句，直接执行
                    conn.execute(text(statement))
            
            conn.commit()
        
        logger.info(f"SQL 文件执行成功: {sql_file_path}")
        return True
        
    except Exception as e:
        logger.error(f"SQL 文件执行失败: {sql_file_path}", error=str(e))
        return False


def verify_tables_created() -> bool:
    """
    验证表是否创建成功
    
    返回:
        bool: 验证是否通过
    """
    expected_tables = ['task', 'memory_store', 'knowledge_graph', 'knowledge_relation']
    
    try:
        with engine.connect() as conn:
            # 查询所有表名
            result = conn.execute(text("SHOW TABLES"))
            existing_tables = [row[0] for row in result]
            
            # 检查期望的表是否存在
            missing_tables = []
            for table in expected_tables:
                if table not in existing_tables:
                    missing_tables.append(table)
            
            if missing_tables:
                logger.error(f"缺少表: {missing_tables}")
                return False
            
            logger.info(f"所有表创建成功: {expected_tables}")
            return True
            
    except Exception as e:
        logger.error("验证表创建失败", error=str(e))
        return False


def main():
    """主函数"""
    logger.info("开始初始化智能体系统数据库...")
    
    # SQL 文件路径
    sql_file = project_root / "scripts" / "migrations" / "001_add_agent_tables.sql"
    
    if not sql_file.exists():
        logger.error(f"SQL 文件不存在: {sql_file}")
        return False
    
    # 执行 SQL 文件
    if not execute_sql_file(str(sql_file)):
        logger.error("SQL 文件执行失败")
        return False
    
    # 验证表创建
    if not verify_tables_created():
        logger.error("表创建验证失败")
        return False
    
    logger.info("智能体系统数据库初始化完成！")
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
