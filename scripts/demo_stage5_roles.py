"""
阶段5：多角色支持系统演示脚本

演示角色配置加载、工具权限过滤、记忆策略应用等功能
"""

import asyncio
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.core.roles.role_manager import role_manager
from app.core.roles.role_config import RoleConfig
from app.tools.manager import tool_manager
from app.tools.registry import register_all_tools


def demo_role_loading():
    """演示角色配置加载"""
    print("=" * 60)
    print("演示角色配置加载")
    print("=" * 60)
    
    try:
        # 列出所有角色
        roles = role_manager.list_roles()
        print(f"\n1. 加载的角色列表 (共 {len(roles)} 个):")
        for role in roles:
            print(f"   - {role['name']} ({role['type']})")
            print(f"     描述: {role['description']}")
        
        # 获取通用助手配置
        print("\n2. 通用助手配置:")
        general_role = role_manager.get_role("general")
        if general_role:
            print(f"   名称: {general_role.name}")
            print(f"   类型: {general_role.type}")
            print(f"   系统提示词: {general_role.system_prompt[:100]}...")
            print(f"   允许的工具: {general_role.allowed_tools}")
            print(f"   记忆策略: {general_role.memory_strategy.model_dump()}")
        
        # 获取电商客服配置
        print("\n3. 电商客服配置:")
        cs_role = role_manager.get_role("customer_service")
        if cs_role:
            print(f"   名称: {cs_role.name}")
            print(f"   类型: {cs_role.type}")
            print(f"   系统提示词: {cs_role.system_prompt[:100]}...")
            print(f"   允许的工具: {cs_role.allowed_tools}")
            print(f"   记忆策略: {cs_role.memory_strategy.model_dump()}")
        
        print("\n角色配置加载演示完成")
        
    except Exception as e:
        print(f"角色配置加载演示失败: {e}")
        import traceback
        traceback.print_exc()


def demo_tool_filtering():
    """演示工具权限过滤"""
    print("\n" + "=" * 60)
    print("演示工具权限过滤")
    print("=" * 60)
    
    try:
        # 注册所有工具
        register_all_tools(enable_mcp=False)
        all_tools = tool_manager.get_all_tools()
        print(f"\n1. 系统所有工具 (共 {len(all_tools)} 个):")
        for tool in all_tools[:5]:  # 只显示前5个
            print(f"   - {tool.name}: {tool.description[:50]}...")
        if len(all_tools) > 5:
            print(f"   ... 还有 {len(all_tools) - 5} 个工具")
        
        # 通用助手的工具
        print("\n2. 通用助手可用工具:")
        general_tools = role_manager.filter_tools("general", all_tools)
        print(f"   过滤结果: {len(all_tools)} -> {len(general_tools)} (允许所有工具)")
        
        # 电商客服的工具
        print("\n3. 电商客服可用工具:")
        cs_tools = role_manager.filter_tools("customer_service", all_tools)
        print(f"   过滤结果: {len(all_tools)} -> {len(cs_tools)}")
        print(f"   允许的工具:")
        for tool in cs_tools:
            print(f"   - {tool.name}")
        
        # 测试工具权限检查
        print("\n4. 测试工具权限检查:")
        cs_role = role_manager.get_role("customer_service")
        test_tools = ["mysql_query", "web_search", "file_read", "code_execute"]
        for tool_name in test_tools:
            allowed = cs_role.is_tool_allowed(tool_name)
            status = "允许" if allowed else "禁止"
            print(f"   {tool_name}: {status}")
        
        print("\n工具权限过滤演示完成")
        
    except Exception as e:
        print(f"工具权限过滤演示失败: {e}")
        import traceback
        traceback.print_exc()


def demo_memory_strategy():
    """演示记忆策略差异"""
    print("\n" + "=" * 60)
    print("演示记忆策略差异")
    print("=" * 60)
    
    try:
        # 通用助手的记忆策略
        print("\n1. 通用助手的记忆策略:")
        general_strategy = role_manager.get_memory_strategy("general")
        print(f"   短期记忆: {general_strategy.get('short_term')}")
        print(f"   长期记忆: {general_strategy.get('long_term')}")
        print(f"   知识图谱: {general_strategy.get('knowledge_graph')}")
        print(f"   用户隔离: {general_strategy.get('user_isolated')}")
        print(f"   RAG启用: {general_strategy.get('rag_enabled')}")
        print(f"   保留天数: {general_strategy.get('retention_days')}")
        
        # 电商客服的记忆策略
        print("\n2. 电商客服的记忆策略:")
        cs_strategy = role_manager.get_memory_strategy("customer_service")
        print(f"   短期记忆: {cs_strategy.get('short_term')}")
        print(f"   长期记忆: {cs_strategy.get('long_term')}")
        print(f"   知识图谱: {cs_strategy.get('knowledge_graph')}")
        print(f"   用户隔离: {cs_strategy.get('user_isolated')}")
        print(f"   RAG启用: {cs_strategy.get('rag_enabled')}")
        print(f"   保留天数: {cs_strategy.get('retention_days')}")
        
        # 对比分析
        print("\n3. 策略对比分析:")
        print("   通用助手:")
        print("     - 支持完整记忆能力（短期+长期+知识图谱）")
        print("     - 用户隔离，记住每个用户的偏好")
        print("     - 适合个性化服务场景")
        print("\n   电商客服:")
        print("     - 仅使用会话级短期记忆")
        print("     - 不记忆用户信息（多用户共享场景）")
        print("     - 预留RAG知识库（商品/政策文档）")
        print("     - 适合快速响应场景")
        
        print("\n记忆策略演示完成")
        
    except Exception as e:
        print(f"记忆策略演示失败: {e}")
        import traceback
        traceback.print_exc()


def demo_system_prompts():
    """演示系统提示词差异"""
    print("\n" + "=" * 60)
    print("演示系统提示词差异")
    print("=" * 60)
    
    try:
        # 通用助手提示词
        print("\n1. 通用助手系统提示词:")
        general_prompt = role_manager.get_system_prompt("general")
        print(f"   {general_prompt[:200]}...")
        
        # 电商客服提示词
        print("\n2. 电商客服系统提示词:")
        cs_prompt = role_manager.get_system_prompt("customer_service")
        print(f"   {cs_prompt[:200]}...")
        
        print("\n系统提示词演示完成")
        
    except Exception as e:
        print(f"系统提示词演示失败: {e}")
        import traceback
        traceback.print_exc()


def demo_role_comparison():
    """演示角色对比"""
    print("\n" + "=" * 60)
    print("演示角色对比总结")
    print("=" * 60)
    
    print("\n角色功能对比:")
    print("-" * 60)
    print(f"{'功能':<20} {'通用助手':<15} {'电商客服':<15}")
    print("-" * 60)
    
    general = role_manager.get_role("general")
    cs = role_manager.get_role("customer_service")
    
    if general and cs:
        features = [
            ("短期记忆", general.memory_strategy.short_term, cs.memory_strategy.short_term),
            ("长期记忆", general.memory_strategy.long_term, cs.memory_strategy.long_term),
            ("知识图谱", general.memory_strategy.knowledge_graph, cs.memory_strategy.knowledge_graph),
            ("用户隔离", general.memory_strategy.user_isolated, cs.memory_strategy.user_isolated),
            ("RAG知识库", general.memory_strategy.rag_enabled, cs.memory_strategy.rag_enabled),
            ("工具数量", "*（全部）", f"{len(cs.allowed_tools)}个"),
        ]
        
        for feature, gen_val, cs_val in features:
            gen_str = "Y" if gen_val is True else ("N" if gen_val is False else str(gen_val))
            cs_str = "Y" if cs_val is True else ("N" if cs_val is False else str(cs_val))
            print(f"{feature:<20} {gen_str:<15} {cs_str:<15}")
    
    print("-" * 60)


def main():
    """主函数"""
    print("阶段5：多角色支持系统演示")
    print("=" * 80)
    print("本演示将展示以下功能:")
    print("1. 角色配置加载")
    print("2. 工具权限过滤")
    print("3. 记忆策略差异")
    print("4. 系统提示词差异")
    print("5. 角色对比总结")
    print("=" * 80)
    
    try:
        # 运行各个演示
        demo_role_loading()
        demo_tool_filtering()
        demo_memory_strategy()
        demo_system_prompts()
        demo_role_comparison()
        
        print("\n" + "=" * 80)
        print("阶段5演示完成！")
        print("多角色支持系统已成功实现，包括:")
        print("- 角色配置管理（YAML文件）")
        print("- 工具权限过滤（基于角色）")
        print("- 记忆策略控制（不同角色不同策略）")
        print("- 独立API接口（/api/v1/general, /api/v1/customer_service）")
        print("=" * 80)
        
    except Exception as e:
        print(f"演示过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
