"""
阶段2演示脚本 - 反思与自我纠错系统

演示内容：
1. 质量评分示例
2. 批评者评估示例
3. 自我纠错示例
4. 完整反思循环示例
5. 改进效果对比
"""

import sys
import asyncio
from pathlib import Path
from datetime import datetime
from typing import Dict, Any

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.core.reflection.schemas import (
    ExecutionContext, ReflectionConfig, QualityDimension, QualityScore,
    CriticFeedback, CorrectionSuggestion
)
from app.core.reflection.quality_scorer import QualityScorer
from app.core.reflection.critic import Critic
from app.core.reflection.self_corrector import SelfCorrector
from app.core.agent.executor_agent import ExecutorAgent
from app.services.reflection_service import ReflectionService
from app.tools.manager import ToolManager


class MockLLM:
    """Mock LLM用于演示"""
    
    def __init__(self):
        self.call_count = 0
    
    async def achat(self, prompt: str) -> str:
        """模拟LLM响应"""
        self.call_count += 1
        
        if "质量评估" in prompt or "评估输出质量" in prompt:
            return '''{
                "overall_score": 0.75,
                "dimension_scores": [
                    {"dimension": "correctness", "score": 0.8, "explanation": "算法基本正确"},
                    {"dimension": "completeness", "score": 0.7, "explanation": "缺少详细注释"},
                    {"dimension": "efficiency", "score": 0.8, "explanation": "效率良好"},
                    {"dimension": "clarity", "score": 0.7, "explanation": "结构可以更清晰"}
                ],
                "issues": ["缺少注释", "变量命名不够清晰"],
                "strengths": ["算法正确", "逻辑清晰"],
                "needs_correction": true
            }'''
        
        elif "批评" in prompt or "严格评估" in prompt:
            return '''{
                "overall_score": 0.7,
                "dimension_scores": [
                    {"dimension": "correctness", "score": 0.8, "explanation": "算法实现正确"},
                    {"dimension": "completeness", "score": 0.6, "explanation": "缺少详细说明"},
                    {"dimension": "efficiency", "score": 0.8, "explanation": "时间复杂度符合要求"},
                    {"dimension": "clarity", "score": 0.6, "explanation": "代码可读性有待提高"}
                ],
                "issues": ["缺少函数注释", "变量命名不够语义化", "缺少使用示例"],
                "strengths": ["算法逻辑正确", "边界条件处理得当"],
                "needs_correction": true,
                "correction_priority": "medium",
                "detailed_feedback": "整体实现正确，但需要改进代码可读性和文档完整性"
            }'''
        
        elif "纠错" in prompt or "改进建议" in prompt:
            return '''{
                "correction_suggestions": [
                    {
                        "issue": "缺少函数注释",
                        "suggestion": "添加详细的函数说明、参数描述和返回值说明",
                        "priority": 4,
                        "expected_improvement": "提高代码可读性和可维护性"
                    },
                    {
                        "issue": "变量命名不够语义化",
                        "suggestion": "使用更有意义的变量名，如将'a'改为'array'，'p'改为'pivot'",
                        "priority": 3,
                        "expected_improvement": "提高代码可读性"
                    },
                    {
                        "issue": "缺少使用示例",
                        "suggestion": "在函数后添加使用示例和测试用例",
                        "priority": 2,
                        "expected_improvement": "帮助用户理解函数用法"
                    }
                ],
                "retry_strategy": {
                    "approach": "重新组织代码结构，添加完整文档",
                    "focus_areas": ["代码注释", "变量命名", "使用示例"],
                    "avoid_previous_mistakes": true,
                    "additional_considerations": "保持算法正确性的同时提高代码质量"
                },
                "should_retry": true,
                "confidence": 0.8,
                "estimated_improvement": 0.25
            }'''
        
        elif "快速评估" in prompt:
            return "YES"
        
        else:
            # 默认执行响应
            if self.call_count == 1:
                return '''def quick_sort(arr):
    if len(arr) <= 1:
        return arr
    p = arr[len(arr)//2]
    l = [x for x in arr if x < p]
    m = [x for x in arr if x == p]
    r = [x for x in arr if x > p]
    return quick_sort(l) + m + quick_sort(r)'''
            else:
                return '''def quick_sort(array):
    """
    快速排序算法
    
    参数:
        array: 待排序的列表
    
    返回:
        排序后的列表
    
    时间复杂度: O(n log n)
    空间复杂度: O(log n)
    
    示例:
        >>> arr = [3, 6, 8, 10, 1, 2, 1]
        >>> quick_sort(arr)
        [1, 1, 2, 3, 6, 8, 10]
    """
    if len(array) <= 1:
        return array
    
    # 选择中间元素作为基准
    pivot = array[len(array) // 2]
    
    # 分割数组
    left_part = [x for x in array if x < pivot]
    middle_part = [x for x in array if x == pivot]
    right_part = [x for x in array if x > pivot]
    
    # 递归排序并合并
    return quick_sort(left_part) + middle_part + quick_sort(right_part)'''


class MockDB:
    """Mock数据库会话"""
    pass


class MockToolManager:
    """Mock工具管理器"""
    
    def get_all_tools(self):
        return []


async def demo_quality_scorer():
    """演示质量评分器"""
    print("=" * 60)
    print("🎯 演示1: 质量评分器")
    print("=" * 60)
    
    # 创建组件
    mock_llm = MockLLM()
    quality_scorer = QualityScorer(mock_llm)
    
    # 创建执行上下文
    context = ExecutionContext(
        task_description="生成一个Python快速排序函数",
        expected_goal="创建一个高效的排序算法，包含详细注释",
        constraints=["使用Python", "时间复杂度O(n log n)", "包含详细注释"],
        context_info={"language": "python", "complexity": "medium"}
    )
    
    # 测试输出
    test_output = '''def quick_sort(arr):
    if len(arr) <= 1:
        return arr
    p = arr[len(arr)//2]
    l = [x for x in arr if x < p]
    m = [x for x in arr if x == p]
    r = [x for x in arr if x > p]
    return quick_sort(l) + m + quick_sort(r)'''
    
    print(f"📝 任务描述: {context.task_description}")
    print(f"🎯 期望目标: {context.expected_goal}")
    print(f"📋 约束条件: {', '.join(context.constraints)}")
    print(f"\n📤 测试输出:\n{test_output}")
    
    # 执行质量评分
    print(f"\n🔍 开始质量评估...")
    feedback = await quality_scorer.score_output(test_output, context)
    
    print(f"\n📊 评估结果:")
    print(f"   总体评分: {feedback.overall_score:.2f}/1.0")
    print(f"   需要纠错: {'是' if feedback.needs_correction else '否'}")
    
    print(f"\n📈 各维度评分:")
    for score in feedback.dimension_scores:
        emoji = {"correctness": "🎯", "completeness": "📋", "efficiency": "⚡", "clarity": "💡"}.get(score.dimension.value, "📊")
        print(f"   {emoji} {score.dimension.value}: {score.score:.2f} - {score.explanation}")
    
    if feedback.issues:
        print(f"\n❌ 发现的问题:")
        for issue in feedback.issues:
            print(f"   • {issue}")
    
    if feedback.strengths:
        print(f"\n✅ 优点:")
        for strength in feedback.strengths:
            print(f"   • {strength}")
    
    print(f"\n💬 详细反馈:\n{feedback.feedback_text}")


async def demo_critic():
    """演示批评者"""
    print("\n" + "=" * 60)
    print("🔍 演示2: 批评者评估")
    print("=" * 60)
    
    # 创建组件
    mock_llm = MockLLM()
    critic = Critic(mock_llm)
    
    # 创建执行上下文
    context = ExecutionContext(
        task_description="生成一个Python快速排序函数",
        expected_goal="创建一个高效的排序算法，包含详细注释",
        constraints=["使用Python", "时间复杂度O(n log n)", "包含详细注释"],
        context_info={"language": "python", "complexity": "medium"}
    )
    
    # 测试输出
    test_output = '''def quick_sort(arr):
    if len(arr) <= 1:
        return arr
    p = arr[len(arr)//2]
    l = [x for x in arr if x < p]
    m = [x for x in arr if x == p]
    r = [x for x in arr if x > p]
    return quick_sort(l) + m + quick_sort(r)'''
    
    print(f"📝 任务描述: {context.task_description}")
    print(f"\n📤 测试输出:\n{test_output}")
    
    # 执行批评评估
    print(f"\n🔍 开始批评评估...")
    feedback = await critic.evaluate(test_output, context)
    
    print(f"\n📊 批评结果:")
    print(f"   总体评分: {feedback.overall_score:.2f}/1.0")
    print(f"   需要纠错: {'是' if feedback.needs_correction else '否'}")
    
    print(f"\n📈 各维度评分:")
    for score in feedback.dimension_scores:
        emoji = {"correctness": "🎯", "completeness": "📋", "efficiency": "⚡", "clarity": "💡"}.get(score.dimension.value, "📊")
        print(f"   {emoji} {score.dimension.value}: {score.score:.2f} - {score.explanation}")
    
    if feedback.issues:
        print(f"\n❌ 发现的问题:")
        for issue in feedback.issues:
            print(f"   • {issue}")
    
    if feedback.strengths:
        print(f"\n✅ 优点:")
        for strength in feedback.strengths:
            print(f"   • {strength}")
    
    print(f"\n💬 详细反馈:\n{feedback.feedback_text}")


async def demo_self_corrector():
    """演示自我纠错器"""
    print("\n" + "=" * 60)
    print("🔧 演示3: 自我纠错器")
    print("=" * 60)
    
    # 创建组件
    mock_llm = MockLLM()
    self_corrector = SelfCorrector(mock_llm)
    
    # 创建批评反馈
    feedback = CriticFeedback(
        overall_score=0.7,
        dimension_scores=[
            QualityScore(
                dimension=QualityDimension.CORRECTNESS,
                score=0.8,
                explanation="算法实现正确"
            ),
            QualityScore(
                dimension=QualityDimension.COMPLETENESS,
                score=0.6,
                explanation="缺少详细说明"
            ),
            QualityScore(
                dimension=QualityDimension.EFFICIENCY,
                score=0.8,
                explanation="时间复杂度符合要求"
            ),
            QualityScore(
                dimension=QualityDimension.CLARITY,
                score=0.6,
                explanation="代码可读性有待提高"
            )
        ],
        issues=["缺少函数注释", "变量命名不够语义化", "缺少使用示例"],
        strengths=["算法逻辑正确", "边界条件处理得当"],
        needs_correction=True,
        feedback_text="整体实现正确，但需要改进代码可读性和文档完整性"
    )
    
    # 创建执行上下文
    context = ExecutionContext(
        task_description="生成一个Python快速排序函数",
        expected_goal="创建一个高效的排序算法，包含详细注释",
        constraints=["使用Python", "时间复杂度O(n log n)", "包含详细注释"],
        context_info={"language": "python", "complexity": "medium"}
    )
    
    previous_output = '''def quick_sort(arr):
    if len(arr) <= 1:
        return arr
    p = arr[len(arr)//2]
    l = [x for x in arr if x < p]
    m = [x for x in arr if x == p]
    r = [x for x in arr if x > p]
    return quick_sort(l) + m + quick_sort(r)'''
    
    print(f"📝 任务描述: {context.task_description}")
    print(f"📊 当前评分: {feedback.overall_score:.2f}/1.0")
    print(f"❌ 发现的问题: {', '.join(feedback.issues)}")
    print(f"\n📤 之前的输出:\n{previous_output}")
    
    # 生成纠错建议
    print(f"\n🔧 生成纠错建议...")
    suggestions = await self_corrector.generate_corrections(feedback, context, previous_output, 0)
    
    print(f"\n💡 纠错建议 (共{len(suggestions)}条):")
    for i, suggestion in enumerate(suggestions, 1):
        priority_emoji = {5: "🔴", 4: "🟠", 3: "🟡", 2: "🟢", 1: "⚪"}.get(suggestion.priority, "⚪")
        print(f"   {i}. {priority_emoji} 优先级{suggestion.priority}: {suggestion.issue}")
        print(f"      💡 建议: {suggestion.suggestion}")
        print(f"      🎯 预期改进: {suggestion.expected_improvement}")
        print()
    
    # 创建重试计划
    retry_plan = self_corrector.create_retry_plan(suggestions, context, 0)
    
    print(f"📋 重试计划:")
    print(f"   重试次数: {retry_plan['retry_count']}")
    print(f"   策略: {retry_plan['strategy']}")
    print(f"   高优先级修复: {retry_plan['high_priority_fixes']}")
    print(f"   重点领域: {retry_plan['focus_areas']}")
    print(f"   预期改进: {retry_plan['estimated_improvement']:.2f}")


async def demo_complete_reflection_cycle():
    """演示完整反思循环"""
    print("\n" + "=" * 60)
    print("🔄 演示4: 完整反思循环")
    print("=" * 60)
    
    # 创建组件
    mock_llm = MockLLM()
    mock_db = MockDB()
    mock_tool_manager = MockToolManager()
    
    reflection_service = ReflectionService(mock_db, mock_llm, mock_tool_manager)
    
    # 执行反思任务
    task = "生成一个Python快速排序函数，要求包含详细注释和使用示例"
    print(f"📝 任务: {task}")
    
    print(f"\n🚀 开始执行反思任务...")
    result = await reflection_service.execute_with_reflection(
        task=task,
        conversation_id=1,
        user_id=1,
        max_retries=3
    )
    
    print(f"\n📊 执行结果:")
    print(f"   成功: {'是' if result['success'] else '否'}")
    print(f"   重试次数: {result['retry_count']}")
    print(f"   执行时间: {result['execution_time']:.2f}秒")
    print(f"   反思启用: {'是' if result['reflection_enabled'] else '否'}")
    
    if result['success']:
        print(f"\n📤 最终输出:\n{result['output']}")
        
        if result.get('final_feedback'):
            feedback = result['final_feedback']
            print(f"\n📊 最终评估:")
            print(f"   总体评分: {feedback['overall_score']:.2f}/1.0")
            print(f"   需要纠错: {'是' if feedback['needs_correction'] else '否'}")
    else:
        print(f"\n❌ 执行失败: {result.get('error', '未知错误')}")
    
    # 显示反思历史
    history = reflection_service.get_reflection_history(task_id=1)
    if history:
        print(f"\n📚 反思历史 (共{len(history)}条记录):")
        for i, record in enumerate(history, 1):
            print(f"   第{i}次迭代:")
            print(f"     输出长度: {len(record.output)}字符")
            print(f"     评分: {record.feedback.overall_score:.2f}")
            print(f"     问题数: {len(record.feedback.issues)}")
            print(f"     优点数: {len(record.feedback.strengths)}")
    
    # 分析改进效果
    if len(history) > 1:
        analysis = reflection_service.analyze_improvement(task_id=1)
        print(f"\n📈 改进效果分析:")
        print(f"   总迭代次数: {analysis['total_iterations']}")
        print(f"   初始评分: {analysis['initial_score']:.2f}")
        print(f"   最终评分: {analysis['final_score']:.2f}")
        print(f"   总体改进: {analysis['overall_improvement']:.2f}")
        print(f"   效果评分: {analysis['effectiveness_score']:.2f}")
        
        if analysis['resolved_issues']:
            print(f"   解决的问题: {', '.join(analysis['resolved_issues'])}")
        
        if analysis['remaining_issues']:
            print(f"   剩余问题: {', '.join(analysis['remaining_issues'])}")


async def demo_stream_execution():
    """演示流式执行"""
    print("\n" + "=" * 60)
    print("🌊 演示5: 流式反思执行")
    print("=" * 60)
    
    # 创建组件
    mock_llm = MockLLM()
    mock_db = MockDB()
    mock_tool_manager = MockToolManager()
    
    reflection_service = ReflectionService(mock_db, mock_llm, mock_tool_manager)
    
    # 执行流式反思任务
    task = "生成一个Python快速排序函数，要求包含详细注释"
    print(f"📝 任务: {task}")
    
    print(f"\n🌊 开始流式执行...")
    
    chunk_count = 0
    async for chunk in reflection_service.execute_with_reflection_stream(
        task=task,
        conversation_id=2,
        user_id=1,
        max_retries=3
    ):
        chunk_count += 1
        chunk_type = chunk.get('type', 'unknown')
        message = chunk.get('message', '')
        timestamp = chunk.get('timestamp', '')
        
        type_emoji = {
            'start': '🚀',
            'retry': '🔄',
            'execution': '⚡',
            'evaluation': '🔍',
            'correction': '🔧',
            'complete': '✅',
            'max_retries': '⏰',
            'error': '❌',
            'end': '🏁'
        }.get(chunk_type, '📝')
        
        print(f"   {type_emoji} [{chunk_type.upper()}] {message}")
        
        # 显示详细信息
        if chunk_type == 'evaluation' and 'feedback' in chunk:
            feedback = chunk['feedback']
            print(f"      📊 评分: {feedback['overall_score']:.2f}")
            print(f"      🔄 需要纠错: {'是' if feedback['needs_correction'] else '否'}")
        
        elif chunk_type == 'correction' and 'suggestions' in chunk:
            suggestions = chunk['suggestions']
            print(f"      💡 建议数: {len(suggestions)}")
            for suggestion in suggestions[:2]:  # 只显示前2条
                print(f"         • {suggestion['issue']}")
        
        elif chunk_type == 'complete':
            print(f"      🎉 任务完成!")
            if 'output' in chunk:
                output = chunk['output']
                print(f"      📤 输出长度: {len(output)}字符")
                print(f"      📊 成功: {'是' if chunk.get('success') else '否'}")
    
    print(f"\n📊 流式执行完成，共处理{chunk_count}个数据块")


async def demo_performance_stats():
    """演示性能统计"""
    print("\n" + "=" * 60)
    print("📊 演示6: 性能统计")
    print("=" * 60)
    
    # 创建组件
    mock_llm = MockLLM()
    mock_db = MockDB()
    mock_tool_manager = MockToolManager()
    
    reflection_service = ReflectionService(mock_db, mock_llm, mock_tool_manager)
    
    # 获取性能统计
    stats = reflection_service.get_performance_stats()
    
    print(f"📈 反思系统性能统计:")
    print(f"   Agent统计:")
    agent_stats = stats['agent_stats']
    print(f"     总执行次数: {agent_stats['total_executions']}")
    print(f"     成功执行次数: {agent_stats['successful_executions']}")
    print(f"     成功率: {agent_stats['success_rate']:.2%}")
    print(f"     平均评分: {agent_stats['average_score']:.2f}")
    
    print(f"   反思统计:")
    reflection_stats = stats['reflection_stats']
    print(f"     总反思次数: {reflection_stats['total_reflections']}")
    print(f"     成功反思次数: {reflection_stats['successful_reflections']}")
    print(f"     反思成功率: {reflection_stats['success_rate']:.2%}")
    print(f"     平均改进: {reflection_stats['average_improvement']:.2f}")
    
    # 导出反思数据
    export_data = reflection_service.export_reflection_data()
    print(f"\n📤 数据导出:")
    print(f"   导出时间: {export_data['export_time']}")
    print(f"   总记录数: {export_data['total_records']}")
    print(f"   包含性能统计: {'是' if 'performance_stats' in export_data else '否'}")


async def main():
    """主演示函数"""
    print("阶段2演示: 反思与自我纠错系统")
    print("=" * 80)
    print("本演示将展示以下功能:")
    print("1. 质量评分器 - 多维度评估输出质量")
    print("2. 批评者 - 识别输出中的问题")
    print("3. 自我纠错器 - 生成改进建议")
    print("4. 完整反思循环 - 端到端反思执行")
    print("5. 流式反思执行 - 实时反馈")
    print("6. 性能统计 - 系统运行指标")
    print("=" * 80)
    
    try:
        # 演示各个组件
        await demo_quality_scorer()
        await demo_critic()
        await demo_self_corrector()
        await demo_complete_reflection_cycle()
        await demo_stream_execution()
        await demo_performance_stats()
        
        print("\n" + "=" * 80)
        print("阶段2演示完成!")
        print("=" * 80)
        print("所有反思与自我纠错功能演示成功")
        print("系统具备以下能力:")
        print("   • 多维度质量评估")
        print("   • 智能问题识别")
        print("   • 自动纠错建议")
        print("   • 迭代改进执行")
        print("   • 实时流式反馈")
        print("   • 性能监控统计")
        print("系统已准备好进入阶段3: 分层记忆管理")
        
    except Exception as e:
        print(f"\n演示过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
