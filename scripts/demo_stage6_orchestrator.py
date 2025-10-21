"""
阶段6：Agent编排器演示脚本

演示智能路由、状态机、异常处理等功能
"""

import asyncio
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.core.orchestrator.router import TaskRouter
from app.core.orchestrator.state_machine import StateMachine
from app.core.orchestrator.error_handler import ErrorHandler
from app.core.orchestrator.schemas import (
    ExecutionMode,
    ExecutionState,
    OrchestratorRequest,
    RouteDecision
)


async def demo_task_router():
    """演示任务路由器"""
    print("=" * 60)
    print("演示任务路由器")
    print("=" * 60)
    
    try:
        router = TaskRouter(llm=None)  # 不使用LLM，仅测试规则路由
        
        # 测试用例
        test_cases = [
            ("你好，今天天气怎么样？", ExecutionMode.SIMPLE),
            ("帮我规划一个学习Python的计划", ExecutionMode.PLANNING),
            ("生成一个复杂的SQL查询语句", ExecutionMode.REFLECTION),
            ("查询订单123的状态", ExecutionMode.SIMPLE),
            ("帮我分析并重构这个项目的数据库层", ExecutionMode.PLANNING),
        ]
        
        print("\n1. 测试智能路由决策:")
        for request, expected_mode in test_cases:
            decision = await router.route(request)
            match = "匹配" if decision.mode == expected_mode else "不匹配"
            print(f"   请求: {request}")
            print(f"   路由到: {decision.mode.value} ({match})")
            print(f"   原因: {decision.reason}")
            print(f"   置信度: {decision.confidence}")
            print()
        
        print("2. 测试路由缓存:")
        cache_stats = router.get_cache_stats()
        print(f"   缓存大小: {cache_stats['cache_size']}/{cache_stats['max_size']}")
        print(f"   模式分布: {cache_stats['mode_distribution']}")
        
        print("\n任务路由器演示完成")
        
    except Exception as e:
        print(f"任务路由器演示失败: {e}")
        import traceback
        traceback.print_exc()


def demo_state_machine():
    """演示状态机"""
    print("\n" + "=" * 60)
    print("演示状态机")
    print("=" * 60)
    
    try:
        state_machine = StateMachine()
        
        print(f"\n1. 初始状态: {state_machine.get_current_state().value}")
        
        # 测试正常流程
        print("\n2. 测试正常执行流程:")
        transitions = [
            (ExecutionState.ROUTING, {"action": "开始路由"}),
            (ExecutionState.EXECUTING, {"mode": "simple"}),
            (ExecutionState.COMPLETED, {"success": True})
        ]
        
        for new_state, context in transitions:
            can_transition = state_machine.can_transition(new_state)
            print(f"   {state_machine.get_current_state().value} -> {new_state.value}: {'允许' if can_transition else '禁止'}")
            
            if can_transition:
                state_machine.transition(new_state, context)
                print(f"   当前状态: {state_machine.get_current_state().value}")
        
        # 测试状态历史
        print("\n3. 状态转换历史:")
        history = state_machine.get_history()
        for i, record in enumerate(history, 1):
            print(f"   {i}. {record['from_state']} -> {record['to_state']}")
            print(f"      时间: {record['timestamp']}")
            print(f"      上下文: {record['context']}")
        
        # 测试执行时长
        print(f"\n4. 执行时长: {state_machine.get_execution_duration():.3f} 秒")
        
        # 测试错误流程
        print("\n5. 测试错误恢复流程:")
        state_machine.reset()
        state_machine.transition(ExecutionState.ROUTING)
        state_machine.transition(ExecutionState.EXECUTING)
        state_machine.transition(ExecutionState.ERROR, {"error": "模拟错误"})
        state_machine.transition(ExecutionState.RECOVERING, {"strategy": "retry"})
        state_machine.transition(ExecutionState.EXECUTING, {"retry": 1})
        state_machine.transition(ExecutionState.COMPLETED, {"recovered": True})
        
        print(f"   最终状态: {state_machine.get_current_state().value}")
        print(f"   是否完成: {state_machine.is_completed()}")
        
        print("\n状态机演示完成")
        
    except Exception as e:
        print(f"状态机演示失败: {e}")
        import traceback
        traceback.print_exc()


async def demo_error_handler():
    """演示异常处理器"""
    print("\n" + "=" * 60)
    print("演示异常处理器")
    print("=" * 60)
    
    try:
        error_handler = ErrorHandler()
        
        # 测试不同类型的错误处理
        print("\n1. 测试工具调用错误:")
        tool_error = Exception("Tool execution failed")
        recovery = await error_handler.handle_error(
            tool_error,
            {"task_id": "test_1", "tool_name": "mysql_query"}
        )
        print(f"   恢复策略: {recovery['strategy']}")
        print(f"   可恢复: {recovery['can_recover']}")
        print(f"   原因: {recovery['reason']}")
        
        print("\n2. 测试LLM错误:")
        llm_error = Exception("LLM timeout")
        recovery = await error_handler.handle_error(
            llm_error,
            {"task_id": "test_2", "model": "deepseek"}
        )
        print(f"   恢复策略: {recovery['strategy']}")
        print(f"   可恢复: {recovery['can_recover']}")
        print(f"   原因: {recovery['reason']}")
        
        print("\n3. 测试超时错误:")
        timeout_error = Exception("Request timeout after 60s")
        recovery = await error_handler.handle_error(
            timeout_error,
            {"task_id": "test_3"}
        )
        print(f"   恢复策略: {recovery['strategy']}")
        print(f"   可恢复: {recovery['can_recover']}")
        print(f"   原因: {recovery['reason']}")
        
        print("\n4. 错误统计:")
        stats = error_handler.get_error_statistics()
        print(f"   总错误数: {stats['total_errors']}")
        print(f"   错误类型: {stats['error_types']}")
        
        print("\n异常处理器演示完成")
        
    except Exception as e:
        print(f"异常处理器演示失败: {e}")
        import traceback
        traceback.print_exc()


def demo_integration():
    """演示整体集成效果"""
    print("\n" + "=" * 60)
    print("演示编排器集成效果")
    print("=" * 60)
    
    print("\n编排器架构:")
    print("   用户请求")
    print("      |")
    print("      v")
    print("   Orchestrator (智能路由)")
    print("      |")
    print("   +--+--+")
    print("   |  |  |")
    print("   v  v  v")
    print(" Simple Planning Reflection")
    print("   |  |  |")
    print("   +--+--+")
    print("      |")
    print("      v")
    print("   统一响应")
    
    print("\n\n编排器优势:")
    print("   1. 智能路由 - 自动选择最佳执行模式")
    print("   2. 状态管理 - 完整的状态转换追踪")
    print("   3. 异常恢复 - 多级降级和重试机制")
    print("   4. 统一接口 - 简化API层逻辑")
    print("   5. 可观测性 - 详细的执行历史和统计")


def main():
    """主函数"""
    print("阶段6：Agent编排器系统演示")
    print("=" * 80)
    print("本演示将展示以下功能:")
    print("1. 任务路由器（智能路由决策）")
    print("2. 状态机（状态转换管理）")
    print("3. 异常处理器（错误恢复策略）")
    print("4. 编排器集成效果")
    print("=" * 80)
    
    try:
        # 运行各个演示
        asyncio.run(demo_task_router())
        demo_state_machine()
        asyncio.run(demo_error_handler())
        demo_integration()
        
        print("\n" + "=" * 80)
        print("阶段6演示完成！")
        print("Agent编排器已成功实现，包括:")
        print("- 智能任务路由（规则+LLM）")
        print("- 状态机管理（状态转换追踪）")
        print("- 异常处理与恢复（多级降级策略）")
        print("- 统一编排接口（集成到RoleService）")
        print("=" * 80)
        
    except Exception as e:
        print(f"演示过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
