"""
文件名: run_dev.py
功能: 开发环境启动脚本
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

import uvicorn
from app.utils.config import config
from app.utils.logger import get_logger

logger = get_logger(__name__)


def main():
    """启动开发服务器"""
    print("\n" + "=" * 60)
    print("Agent 项目 - 开发服务器启动")
    print("=" * 60)
    
    # 从配置中获取服务器参数
    host = config.get("app.host", "0.0.0.0")
    port = config.get("app.port", 8000)
    debug = config.get("app.debug", True)
    
    print(f"\n服务配置:")
    print(f"  - 主机: {host}")
    print(f"  - 端口: {port}")
    print(f"  - 调试模式: {debug}")
    print(f"\n访问地址:")
    print(f"  - Web 界面: http://localhost:{port}/")
    print(f"  - API 文档: http://localhost:{port}/docs")
    print(f"  - 健康检查: http://localhost:{port}/health")
    print(f"\n按 Ctrl+C 停止服务器")
    print("=" * 60 + "\n")
    
    logger.info(
        "启动开发服务器",
        host=host,
        port=port,
        debug=debug
    )
    
    # 启动服务器
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=debug,  # 开发模式下自动重载
        log_level="info"
    )


if __name__ == "__main__":
    main()

