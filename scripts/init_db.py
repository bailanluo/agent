"""
文件名: init_db.py
功能: 数据库初始化脚本，创建所有表并插入测试数据
作者: Agent Team
创建时间: 2025-10-12
"""

import sys
import io
from pathlib import Path

# 设置 Windows 控制台编码为 UTF-8
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import pymysql
from app.utils.config import config
from app.utils.logger import get_logger
from app.utils.exceptions import DatabaseError
from app.models import init_database, SessionLocal, User

# 获取日志记录器
logger = get_logger(__name__)


def create_database_if_not_exists():
    """
    如果数据库不存在则创建数据库
    """
    try:
        # 获取数据库连接信息
        host = config.get("database.mysql.host", "localhost")
        port = config.get("database.mysql.port", 3306)
        user = config.get("database.mysql.user", "root")
        password = config.get("database.mysql.password", "")
        database = config.get("database.mysql.database", "agent_db")
        
        logger.info("正在检查数据库是否存在...", database=database)
        
        # 连接到 MySQL（不指定数据库）
        connection = pymysql.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            charset='utf8mb4'
        )
        
        try:
            with connection.cursor() as cursor:
                # 创建数据库（如果不存在）
                create_db_sql = f"""
                CREATE DATABASE IF NOT EXISTS `{database}`
                CHARACTER SET utf8mb4
                COLLATE utf8mb4_unicode_ci
                """
                cursor.execute(create_db_sql)
                connection.commit()
                
                logger.info("数据库检查完成", database=database)
                
        finally:
            connection.close()
            
    except Exception as e:
        logger.error("创建数据库失败", error=str(e), exc_info=True)
        raise DatabaseError(f"创建数据库失败: {str(e)}")


def create_tables():
    """
    创建所有数据库表
    """
    try:
        logger.info("开始创建数据库表...")
        
        # 调用初始化函数创建所有表
        init_database()
        
        logger.info("数据库表创建完成")
        
    except Exception as e:
        logger.error("创建数据库表失败", error=str(e), exc_info=True)
        raise DatabaseError(f"创建数据库表失败: {str(e)}")


def insert_test_data():
    """
    插入测试数据
    """
    db = SessionLocal()
    try:
        logger.info("开始插入测试数据...")
        
        # 检查是否已有测试用户
        existing_user = db.query(User).filter_by(username="test_user").first()
        
        if existing_user:
            logger.info("测试用户已存在，跳过插入", user_id=existing_user.id)
            return
        
        # 创建测试用户
        test_user = User(
            username="test_user",
            nickname="测试用户",
            avatar=None,
            status=1
        )
        db.add(test_user)
        db.commit()
        db.refresh(test_user)
        
        logger.info("测试用户创建成功", user_id=test_user.id, username=test_user.username)
        
    except Exception as e:
        db.rollback()
        logger.error("插入测试数据失败", error=str(e), exc_info=True)
        raise DatabaseError(f"插入测试数据失败: {str(e)}")
    finally:
        db.close()


def main():
    """
    主函数
    """
    print("\n" + "=" * 60)
    print("Agent 项目数据库初始化")
    print("=" * 60 + "\n")
    
    try:
        # 步骤1: 创建数据库（如果不存在）
        print("步骤 1/3: 检查并创建数据库...")
        create_database_if_not_exists()
        print("✓ 数据库就绪\n")
        
        # 步骤2: 创建所有表
        print("步骤 2/3: 创建数据库表...")
        create_tables()
        print("✓ 数据库表创建完成\n")
        
        # 步骤3: 插入测试数据
        print("步骤 3/3: 插入测试数据...")
        insert_test_data()
        print("✓ 测试数据插入完成\n")
        
        print("=" * 60)
        print("✅ 数据库初始化完成！")
        print("=" * 60)
        print("\n数据库信息:")
        print(f"  - 数据库: {config.get('database.mysql.database')}")
        print(f"  - 主机: {config.get('database.mysql.host')}")
        print(f"  - 端口: {config.get('database.mysql.port')}")
        print(f"  - 表: user, conversation, message")
        print(f"  - 测试用户: test_user")
        print()
        
    except Exception as e:
        print(f"\n❌ 数据库初始化失败: {e}")
        logger.error("数据库初始化失败", error=str(e), exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()

