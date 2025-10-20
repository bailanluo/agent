"""
阶段1演示脚本

展示任务规划系统的核心功能，包括：
- 任务分解
- 工作流执行
- 循环和并行执行
- 动态计划修改
"""

import asyncio
import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, Any

# 添加项目根目录到Python路径
project_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project_root))

from app.core.planning.schemas import (
    TaskPlan, TaskDefinition, TaskType, Condition, ConditionOperator,
    LoopConfig, LoopType, ParallelGroup, DAG, WorkflowContext
)
from app.core.planning.task_decomposer import TaskDecomposer
from app.core.planning.workflow_engine import WorkflowEngine
from app.core.planning.loop_executor import LoopExecutor
from app.core.planning.parallel_executor import ParallelExecutor
from app.core.planning.dynamic_planner import DynamicPlanner


class MockTaskDAO:
    """Mock TaskDAO for demonstration"""
    
    def __init__(self):
        self.tasks = {}
        self.next_id = 1
    
    def create_task(self, **kwargs):
        task_id = self.next_id
        self.next_id += 1
        task = MockTask(id=task_id, **kwargs)
        self.tasks[task_id] = task
        return task
    
    def update_task_status(self, task_id, status, **kwargs):
        if task_id in self.tasks:
            self.tasks[task_id].status = status
            return True
        return False
    
    def get_task_statistics(self, conversation_id=None):
        return {
            "total": len(self.tasks),
            "completed": sum(1 for t in self.tasks.values() if t.status == "completed"),
            "failed": sum(1 for t in self.tasks.values() if t.status == "failed"),
            "pending": sum(1 for t in self.tasks.values() if t.status == "pending"),
            "running": sum(1 for t in self.tasks.values() if t.status == "running")
        }
    
    def get_tasks_by_conversation_simple(self, conversation_id):
        return list(self.tasks.values())


class MockTask:
    """Mock Task for demonstration"""
    
    def __init__(self, id, **kwargs):
        self.id = id
        self.status = "pending"
        self.created_at = datetime.utcnow()
        for key, value in kwargs.items():
            setattr(self, key, value)


class MockToolManager:
    """Mock ToolManager for demonstration"""
    
    def get_tool(self, tool_name):
        return MockTool(tool_name)


class MockTool:
    """Mock Tool for demonstration"""
    
    def __init__(self, name):
        self.name = name
    
    async def execute(self, **kwargs):
        await asyncio.sleep(0.1)  # 模拟执行时间
        return {"success": True, "result": f"Tool {self.name} executed successfully"}


async def demo_task_decomposition():
    """演示任务分解功能"""
    print("=" * 60)
    print("演示1: 任务分解")
    print("=" * 60)
    
    # 模拟用户请求
    user_request = "帮我开发一个简单的博客系统"
    
    print(f"用户请求: {user_request}")
    print("\n正在分解任务...")
    
    # 模拟LLM响应（避免需要真实API密钥）
    mock_plan = TaskPlan(
        name="博客系统开发计划",
        description="开发一个简单的博客系统",
        tasks=[
            TaskDefinition(
                name="需求分析",
                description="分析博客系统的功能需求",
                task_type=TaskType.PLAN,
                priority=8,
                metadata={"estimated_time": 300}
            ),
            TaskDefinition(
                name="数据库设计",
                description="设计博客系统的数据库结构",
                task_type=TaskType.PLAN,
                priority=7,
                metadata={"estimated_time": 600}
            ),
            TaskDefinition(
                name="后端开发",
                description="开发博客系统的后端API",
                task_type=TaskType.EXECUTE,
                priority=5,
                metadata={"estimated_time": 1800}
            ),
            TaskDefinition(
                name="前端开发",
                description="开发博客系统的前端界面",
                task_type=TaskType.EXECUTE,
                priority=5,
                metadata={"estimated_time": 1200}
            ),
            TaskDefinition(
                name="系统测试",
                description="测试博客系统的功能",
                task_type=TaskType.REFLECT,
                priority=6,
                metadata={"estimated_time": 900}
            )
        ],
        dependencies={
            "数据库设计": ["需求分析"],
            "后端开发": ["数据库设计"],
            "前端开发": ["数据库设计"],
            "系统测试": ["后端开发", "前端开发"]
        },
        metadata={"complexity": "medium"}
    )
    
    print(f"任务分解完成！")
    print(f"计划名称: {mock_plan.name}")
    print(f"总任务数: {len(mock_plan.tasks)}")
    print("\n任务列表:")
    for i, task in enumerate(mock_plan.tasks, 1):
        print(f"  {i}. {task.name} ({task.task_type.value}) - 优先级: {task.priority}")
    
    print("\n依赖关系:")
    for task_name, deps in mock_plan.dependencies.items():
        print(f"  {task_name} 依赖: {', '.join(deps)}")
    
    return mock_plan


async def demo_dag_operations():
    """演示DAG操作"""
    print("\n" + "=" * 60)
    print("演示2: DAG操作")
    print("=" * 60)
    
    # 创建DAG
    dag = DAG()
    
    # 添加节点
    dag.add_node(1, "需求分析")
    dag.add_node(2, "数据库设计")
    dag.add_node(3, "后端开发")
    dag.add_node(4, "前端开发")
    dag.add_node(5, "系统测试")
    
    # 添加边
    dag.add_edge(1, 2)  # 需求分析 -> 数据库设计
    dag.add_edge(2, 3)  # 数据库设计 -> 后端开发
    dag.add_edge(2, 4)  # 数据库设计 -> 前端开发
    dag.add_edge(3, 5)  # 后端开发 -> 系统测试
    dag.add_edge(4, 5)  # 前端开发 -> 系统测试
    
    print("DAG结构:")
    print("  需求分析 -> 数据库设计")
    print("  数据库设计 -> 后端开发")
    print("  数据库设计 -> 前端开发")
    print("  后端开发 -> 系统测试")
    print("  前端开发 -> 系统测试")
    
    # 拓扑排序
    sorted_order = dag.topological_sort()
    print(f"\n拓扑排序结果: {sorted_order}")
    
    # 获取执行层级
    levels = dag.get_execution_levels()
    print(f"\n执行层级:")
    for i, level in enumerate(levels):
        task_names = [dag.node_data[task_id] for task_id in level]
        print(f"  第{i+1}层: {', '.join(task_names)}")
    
    # 检查环
    has_cycle = dag.detect_cycle()
    print(f"\n是否存在环: {has_cycle}")


async def demo_condition_evaluation():
    """演示条件评估"""
    print("\n" + "=" * 60)
    print("演示3: 条件评估")
    print("=" * 60)
    
    # 创建条件
    conditions = [
        Condition(
            field="environment",
            operator=ConditionOperator.EQUALS,
            value="production"
        ),
        Condition(
            field="test_result.status",
            operator=ConditionOperator.EQUALS,
            value="passed"
        ),
        Condition(
            field="deployment_ready",
            operator=ConditionOperator.EQUALS,
            value=True
        )
    ]
    
    # 测试不同的上下文
    test_contexts = [
        {
            "environment": "production",
            "test_result": {"status": "passed"},
            "deployment_ready": True
        },
        {
            "environment": "development",
            "test_result": {"status": "failed"},
            "deployment_ready": False
        },
        {
            "environment": "production",
            "test_result": {"status": "passed"},
            "deployment_ready": False
        }
    ]
    
    for i, context in enumerate(test_contexts, 1):
        print(f"\n测试上下文 {i}:")
        print(f"  {json.dumps(context, indent=2, ensure_ascii=False)}")
        
        all_conditions_met = True
        for j, condition in enumerate(conditions, 1):
            result = condition.evaluate(context)
            print(f"  条件{j}: {condition.field} {condition.operator} {condition.value} -> {result}")
            if not result:
                all_conditions_met = False
        
        print(f"  所有条件满足: {all_conditions_met}")


async def demo_loop_execution():
    """演示循环执行"""
    print("\n" + "=" * 60)
    print("演示4: 循环执行")
    print("=" * 60)
    
    # 创建循环执行器
    loop_executor = LoopExecutor()
    
    # 创建测试任务
    task = TaskDefinition(
        name="处理文件",
        description="处理单个文件",
        task_type=TaskType.EXECUTE,
        priority=5
    )
    
    # Mock任务执行函数
    async def mock_task_executor(task_def, context, extra_context):
        item = extra_context.get("loop_item", "unknown")
        await asyncio.sleep(0.1)  # 模拟处理时间
        return {
            "success": True,
            "message": f"成功处理 {item}",
            "data": {"processed_item": item}
        }
    
    # 测试for循环
    print("For循环执行:")
    items = ["file1.txt", "file2.txt", "file3.txt"]
    context = WorkflowContext(conversation_id=1, user_id=1)
    
    results = await loop_executor.execute_for_loop(
        tasks=[task],
        items=items,
        loop_id="file_processing",
        context=context,
        task_executor=mock_task_executor
    )
    
    print(f"  处理了 {len(results)} 个文件:")
    for result in results:
        status = "✅" if result["success"] else "❌"
        print(f"    {status} {result['item']}: {result.get('message', 'N/A')}")


async def demo_parallel_execution():
    """演示并行执行"""
    print("\n" + "=" * 60)
    print("演示5: 并行执行")
    print("=" * 60)
    
    # 创建并行执行器
    parallel_executor = ParallelExecutor(max_workers=3)
    
    # 创建测试任务
    tasks = [
        TaskDefinition(
            name="任务A",
            description="并行任务A",
            task_type=TaskType.EXECUTE,
            priority=5
        ),
        TaskDefinition(
            name="任务B",
            description="并行任务B",
            task_type=TaskType.EXECUTE,
            priority=5
        ),
        TaskDefinition(
            name="任务C",
            description="并行任务C",
            task_type=TaskType.EXECUTE,
            priority=5
        )
    ]
    
    # Mock任务执行函数
    async def mock_task_executor(task_def, context, extra_context):
        await asyncio.sleep(0.2)  # 模拟执行时间
        return {
            "success": True,
            "message": f"{task_def.name} 执行完成",
            "data": {"task_name": task_def.name}
        }
    
    context = WorkflowContext(conversation_id=1, user_id=1)
    
    print("并行执行3个任务...")
    start_time = datetime.utcnow()
    
    results = await parallel_executor.execute_parallel(
        tasks=tasks,
        execution_id="parallel_demo",
        context=context,
        task_executor=mock_task_executor
    )
    
    end_time = datetime.utcnow()
    execution_time = (end_time - start_time).total_seconds()
    
    print(f"并行执行完成，耗时: {execution_time:.2f}秒")
    print("执行结果:")
    for result in results:
        status = "✅" if result["success"] else "❌"
        print(f"  {status} {result['task_name']}: {result.get('message', 'N/A')}")
    
    # 分析并行潜力
    dependencies = {}  # 无依赖，可以完全并行
    analysis = parallel_executor.analyze_parallel_potential(tasks, dependencies)
    print(f"\n并行分析:")
    print(f"  总任务数: {analysis['total_tasks']}")
    print(f"  执行层级: {analysis['execution_levels']}")
    print(f"  并行层级: {analysis['parallel_levels']}")
    print(f"  最大并行任务数: {analysis['max_parallel_tasks']}")
    print(f"  理论加速比: {analysis['theoretical_speedup']:.1f}x")


async def demo_dynamic_planning():
    """演示动态规划"""
    print("\n" + "=" * 60)
    print("演示6: 动态规划")
    print("=" * 60)
    
    # 创建动态规划器（使用Mock避免LLM依赖）
    dynamic_planner = DynamicPlanner()
    # 移除LLM依赖
    dynamic_planner.decomposer = None
    
    # 创建基础计划
    plan = TaskPlan(
        name="基础计划",
        description="基础任务计划",
        tasks=[
            TaskDefinition(
                name="初始任务",
                description="初始任务",
                task_type=TaskType.EXECUTE,
                priority=5
            )
        ],
        dependencies={}
    )
    
    print(f"初始计划: {plan.name}")
    print(f"初始任务数: {len(plan.tasks)}")
    
    # 动态添加任务
    new_task = TaskDefinition(
        name="动态添加的任务",
        description="运行时添加的任务",
        task_type=TaskType.EXECUTE,
        priority=3
    )
    
    context = WorkflowContext(conversation_id=1, user_id=1)
    
    modified_plan = await dynamic_planner.add_task_runtime(
        parent_task_id=1,
        new_task=new_task,
        plan=plan,
        context=context
    )
    
    print(f"\n动态修改后:")
    print(f"任务数: {len(modified_plan.tasks)}")
    print("任务列表:")
    for task in modified_plan.tasks:
        print(f"  - {task.name} (优先级: {task.priority})")
    
    # 选择最优路径
    constraints = {
        "max_time": 3600,  # 1小时
        "max_resources": {"memory": 0.8, "cpu": 0.9}
    }
    
    optimized_plan = dynamic_planner.select_optimal_path(
        plan=modified_plan,
        context=context,
        constraints=constraints
    )
    
    print(f"\n优化后:")
    print("任务优先级:")
    for task in optimized_plan.tasks:
        print(f"  - {task.name}: {task.priority}")


async def main():
    """主演示函数"""
    print("🚀 阶段1：任务规划系统演示")
    print("=" * 60)
    
    try:
        # 演示各个功能
        await demo_task_decomposition()
        await demo_dag_operations()
        await demo_condition_evaluation()
        await demo_loop_execution()
        await demo_parallel_execution()
        await demo_dynamic_planning()
        
        print("\n" + "=" * 60)
        print("✅ 演示完成！")
        print("=" * 60)
        print("\n阶段1的核心功能演示完毕，包括:")
        print("1. 智能任务分解")
        print("2. DAG工作流管理")
        print("3. 条件执行")
        print("4. 循环执行")
        print("5. 并行执行")
        print("6. 动态计划修改")
        print("\n这些功能为构建智能Agent系统奠定了坚实基础！")
        
    except Exception as e:
        print(f"❌ 演示过程中出现错误: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
