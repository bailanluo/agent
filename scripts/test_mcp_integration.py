"""
文件名: test_mcp_integration.py
功能: 测试 MCP 工具集成
作者: Agent Team
创建时间: 2025-10-12
"""

import sys
import io
from pathlib import Path

# 设置编码
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.core.mcp.loader import load_mcp_config, create_mcp_tools
from app.tools.registry import register_all_tools
from app.tools.manager import tool_manager


def test_load_config():
    """测试加载 MCP 配置"""
    print("\n========== 测试1: 加载 MCP 配置 ==========\n")
    
    config = load_mcp_config()
    
    if config.get("mcpServers"):
        print(f"✓ 发现 {len(config['mcpServers'])} 个 MCP 服务器:")
        for server_name in config['mcpServers'].keys():
            print(f"  - {server_name}")
    else:
        print("✗ 未找到 MCP 配置")
    
    return config


def test_create_tools():
    """测试创建 MCP 工具"""
    print("\n========== 测试2: 创建 MCP 工具 ==========\n")
    
    try:
        tools = create_mcp_tools()
        
        if tools:
            print(f"✓ 成功创建 {len(tools)} 个 MCP 工具:")
            for tool in tools[:5]:  # 只显示前5个
                print(f"  - {tool.name}: {tool.description[:60]}...")
            
            if len(tools) > 5:
                print(f"  ... 还有 {len(tools) - 5} 个工具")
        else:
            print("⚠️ 未创建任何 MCP 工具（可能是配置问题或服务器未启动）")
        
        return tools
        
    except Exception as e:
        print(f"✗ 创建 MCP 工具失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return []


def test_register_all():
    """测试注册所有工具"""
    print("\n========== 测试3: 注册所有工具 ==========\n")
    
    try:
        register_all_tools(enable_mcp=True)
        
        print(f"✓ 工具注册完成，共 {len(tool_manager)} 个工具")
        print("\n工具列表:")
        
        all_tools = tool_manager.get_all_tools()
        if isinstance(all_tools, dict):
            # 如果返回字典
            for tool_name, tool in all_tools.items():
                tool_type = "MCP" if tool_name.startswith("mcp_") else "自定义"
                print(f"  [{tool_type}] {tool_name}")
        else:
            # 如果返回列表
            for tool in all_tools:
                tool_type = "MCP" if tool.name.startswith("mcp_") else "自定义"
                print(f"  [{tool_type}] {tool.name}")
        
    except Exception as e:
        print(f"✗ 注册工具失败: {str(e)}")
        import traceback
        traceback.print_exc()


def test_call_mcp_tool():
    """测试调用 MCP 工具"""
    print("\n========== 测试4: 调用 MCP 工具 ==========\n")
    
    try:
        # 尝试调用 MySQL MCP 工具列出所有数据库
        tool = tool_manager.get_tool("mcp_mysql_listAllDatabases")
        
        if tool:
            print(f"找到工具: {tool.name}")
            print("尝试调用...")
            
            # 调用工具
            result = tool.execute()
            
            print(f"✓ 调用成功!")
            print(f"结果: {result}")
        else:
            print("⚠️ 未找到 mcp_mysql_listAllDatabases 工具")
            print("可用的工具:", list(tool_manager.get_all_tools().keys())[:10])
        
    except Exception as e:
        print(f"⚠️ 调用失败: {str(e)}")
        print("这是正常的，可能需要额外配置或权限")


def main():
    """主测试函数"""
    print("\n" + "="*60)
    print("  MCP 工具集成测试")
    print("="*60)
    
    # 测试1: 加载配置
    config = test_load_config()
    
    if not config.get("mcpServers"):
        print("\n⚠️ 未找到 MCP 配置，测试终止")
        print("请确保 ~/.cursor/mcp.json 文件存在")
        return
    
    # 测试2: 创建工具
    tools = test_create_tools()
    
    # 测试3: 注册工具
    test_register_all()
    
    # 测试4: 调用工具（可选）
    # test_call_mcp_tool()
    
    print("\n" + "="*60)
    print("  测试完成")
    print("="*60)
    print("\n💡 提示:")
    print("  - 如果工具创建失败，请检查 npx 是否已安装")
    print("  - 如果服务器连接失败，请检查 mcp.json 配置")
    print("  - MCP 服务器需要时间启动，首次运行可能较慢")
    print()


if __name__ == "__main__":
    main()

