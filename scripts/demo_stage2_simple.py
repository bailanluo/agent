"""
阶段2演示脚本 - 反思与自我纠错系统（简化版）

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
                    }
                ],
                "retry_strategy": {
                    "approach": "重新组织代码结构，添加完整文档",
                    "focus_areas": ["代码注释", "变量命名"],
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
    print("演示1: 质量评分器")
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
    
    print(f"任务描述: {context.task_description}")
    print(f"期望目标: {context.expected_goal}")
    print(f"约束条件: {', '.join(context.constraints)}")
    print(f"\n测试输出:\n{test_output}")
    
    # 执行质量评分
    print(f"\n开始质量评估...")
    feedback = await quality_scorer.score_output(test_output, context)
    
    print(f"\n评估结果:")
    print(f"   总体评分: {feedback.overall_score:.2f}/1.0")
    print(f"   需要纠错: {'是' if feedback.needs_correction else '否'}")
    
    print(f"\n各维度评分:")
    for score in feedback.dimension_scores:
        print(f"   {score.dimension.value}: {score.score:.2f} - {score.explanation}")
    
    if feedback.issues:
        print(f"\n发现的问题:")
        for issue in feedback.issues:
            print(f"   - {issue}")
    
    if feedback.strengths:
        print(f"\n优点:")
        for strength in feedback.strengths:
            print(f"   - {strength}")


async def demo_critic():
    """演示批评者"""
    print("\n" + "=" * 60)
    print("演示2: 批评者评估")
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
    
    print(f"任务描述: {context.task_description}")
    print(f"\n测试输出:\n{test_output}")
    
    # 执行批评评估
    print(f"\n开始批评评估...")
    feedback = await critic.evaluate(test_output, context)
    
    print(f"\n批评结果:")
    print(f"   总体评分: {feedback.overall_score:.2f}/1.0")
    print(f"   需要纠错: {'是' if feedback.needs_correction else '否'}")
    
    print(f"\n各维度评分:")
    for score in feedback.dimension_scores:
        print(f"   {score.dimension.value}: {score.score:.2f} - {score.explanation}")
    
    if feedback.issues:
        print(f"\n发现的问题:")
        for issue in feedback.issues:
            print(f"   - {issue}")
    
    if feedback.strengths:
        print(f"\n优点:")
        for strength in feedback.strengths:
            print(f"   - {strength}")


async def demo_self_corrector():
    """演示自我纠错器"""
    print("\n" + "=" * 60)
    print("演示3: 自我纠错器")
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
    
    print(f"任务描述: {context.task_description}")
    print(f"当前评分: {feedback.overall_score:.2f}/1.0")
    print(f"发现的问题: {', '.join(feedback.issues)}")
    print(f"\n之前的输出:\n{previous_output}")
    
    # 生成纠错建议
    print(f"\n生成纠错建议...")
    suggestions = await self_corrector.generate_corrections(feedback, context, previous_output, 0)
    
    print(f"\n纠错建议 (共{len(suggestions)}条):")
    for i, suggestion in enumerate(suggestions, 1):
        print(f"   {i}. 优先级{suggestion.priority}: {suggestion.issue}")
        print(f"      建议: {suggestion.suggestion}")
        print(f"      预期改进: {suggestion.expected_improvement}")
        print()
    
    # 创建重试计划
    retry_plan = self_corrector.create_retry_plan(suggestions, context, 0)
    
    print(f"重试计划:")
    print(f"   重试次数: {retry_plan['retry_count']}")
    print(f"   策略: {retry_plan['strategy']}")
    print(f"   高优先级修复: {retry_plan['high_priority_fixes']}")
    print(f"   重点领域: {retry_plan['focus_areas']}")
    print(f"   预期改进: {retry_plan['estimated_improvement']:.2f}")


async def demo_complete_reflection_cycle():
    """演示完整反思循环"""
    print("\n" + "=" * 60)
    print("演示4: 完整反思循环")
    print("=" * 60)
    
    # 创建组件
    mock_llm = MockLLM()
    mock_db = MockDB()
    mock_tool_manager = MockToolManager()
    
    reflection_service = ReflectionService(mock_db, mock_llm, mock_tool_manager)
    
    # 执行反思任务
    task = "生成一个Python快速排序函数，要求包含详细注释和使用示例"
    print(f"任务: {task}")
    
    print(f"\n开始执行反思任务...")
    result = await reflection_service.execute_with_reflection(
        task=task,
        conversation_id=1,
        user_id=1,
        max_retries=3
    )
    
    print(f"\n执行结果:")
    print(f"   成功: {'是' if result['success'] else '否'}")
    print(f"   重试次数: {result['retry_count']}")
    print(f"   执行时间: {result['execution_time']:.2f}秒")
    print(f"   反思启用: {'是' if result['reflection_enabled'] else '否'}")
    
    if result['success']:
        print(f"\n最终输出:\n{result['output']}")
        
        if result.get('final_feedback'):
            feedback = result['final_feedback']
            print(f"\n最终评估:")
            if hasattr(feedback, 'overall_score'):
                print(f"   总体评分: {feedback.overall_score:.2f}/1.0")
                print(f"   需要纠错: {'是' if feedback.needs_correction else '否'}")
            else:
                print(f"   反馈信息: {feedback}")
    else:
        print(f"\n执行失败: {result.get('error', '未知错误')}")
    
    # 显示反思历史
    history = reflection_service.get_reflection_history(task_id=1)
    if history:
        print(f"\n反思历史 (共{len(history)}条记录):")
        for i, record in enumerate(history, 1):
            print(f"   第{i}次迭代:")
            print(f"     输出长度: {len(record.output)}字符")
            print(f"     评分: {record.feedback.overall_score:.2f}")
            print(f"     问题数: {len(record.feedback.issues)}")
            print(f"     优点数: {len(record.feedback.strengths)}")


async def main():
    """主演示函数"""
    print("阶段2演示: 反思与自我纠错系统")
    print("=" * 80)
    print("本演示将展示以下功能:")
    print("1. 质量评分器 - 多维度评估输出质量")
    print("2. 批评者 - 识别输出中的问题")
    print("3. 自我纠错器 - 生成改进建议")
    print("4. 完整反思循环 - 端到端反思执行")
    print("=" * 80)
    
    try:
        # 演示各个组件
        await demo_quality_scorer()
        await demo_critic()
        await demo_self_corrector()
        await demo_complete_reflection_cycle()
        
        print("\n" + "=" * 80)
        print("阶段2演示完成!")
        print("=" * 80)
        print("所有反思与自我纠错功能演示成功")
        print("系统具备以下能力:")
        print("   - 多维度质量评估")
        print("   - 智能问题识别")
        print("   - 自动纠错建议")
        print("   - 迭代改进执行")
        print("系统已准备好进入阶段3: 分层记忆管理")
        
    except Exception as e:
        print(f"\n演示过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
