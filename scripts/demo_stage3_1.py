"""
阶段3.1演示脚本

演示基础记忆系统的功能：
- 记忆的添加和分类
- 重要性评分
- 记忆压缩
- 遗忘机制
"""

import asyncio
import sys
import os
from datetime import datetime, timedelta
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from unittest.mock import Mock, AsyncMock
from app.core.memory import MemoryManager, MemoryClassifier, ImportanceScorer, MemoryCompressor, ForgettingMechanism
from app.models.memory import MemoryStore


class MockLLM:
    """模拟LLM类"""
    
    def __init__(self):
        self.call_count = 0
    
    async def achat(self, prompt: str) -> str:
        """模拟LLM聊天"""
        self.call_count += 1
        
        # 根据提示内容返回不同的响应
        if "分类" in prompt or "类型" in prompt:
            if "用户偏好" in prompt or "喜欢" in prompt:
                return "long_term"
            elif "今天" in prompt or "完成" in prompt:
                return "episodic"
            elif "定义" in prompt or "概念" in prompt:
                return "semantic"
            else:
                return "short_term"
        
        elif "新颖性" in prompt:
            if "新知识" in prompt or "重要" in prompt:
                return "0.8"
            else:
                return "0.4"
        
        elif "情感强度" in prompt:
            if "喜欢" in prompt or "重要" in prompt:
                return "0.7"
            else:
                return "0.3"
        
        elif "相关性" in prompt:
            if "任务" in prompt:
                return "0.6"
            else:
                return "0.5"
        
        elif "压缩" in prompt:
            return "这是压缩后的记忆摘要，包含了所有重要信息。"
        
        elif "关键信息" in prompt:
            return '{"summary": "内容摘要", "key_points": ["要点1", "要点2"], "entities": ["实体1"], "importance": 7}'
        
        else:
            return "默认响应"


class MockDAO:
    """模拟DAO类"""
    
    def __init__(self):
        self.memories = []
        self.next_id = 1
    
    def create(self, memory: MemoryStore) -> MemoryStore:
        """创建记忆"""
        memory.id = self.next_id
        self.next_id += 1
        self.memories.append(memory)
        return memory
    
    def get_by_conversation(self, conversation_id: int) -> list:
        """根据会话ID获取记忆"""
        return [m for m in self.memories if m.conversation_id == conversation_id]
    
    def update(self, memory: MemoryStore) -> MemoryStore:
        """更新记忆"""
        for i, m in enumerate(self.memories):
            if m.id == memory.id:
                self.memories[i] = memory
                return memory
        return memory
    
    def delete(self, memory_id: int) -> bool:
        """删除记忆"""
        self.memories = [m for m in self.memories if m.id != memory_id]
        return True


async def demo_memory_classification():
    """演示记忆分类功能"""
    print("\n=== 记忆分类演示 ===")
    
    # 创建分类器
    llm = MockLLM()
    classifier = MemoryClassifier(llm)
    
    # 测试不同类型的记忆
    test_contents = [
        "用户喜欢喝咖啡，不喜欢喝茶",
        "用户今天完成了项目报告",
        "Python是一种编程语言",
        "这是当前对话的上下文信息"
    ]
    
    for content in test_contents:
        memory_type = await classifier.classify_memory(content)
        print(f"内容: {content[:30]}...")
        print(f"分类: {memory_type}")
        print()
    
    # 批量分类
    print("批量分类结果:")
    batch_types = await classifier.batch_classify(test_contents)
    for i, (content, memory_type) in enumerate(zip(test_contents, batch_types)):
        print(f"{i+1}. {content[:30]}... -> {memory_type}")


async def demo_importance_scoring():
    """演示重要性评分功能"""
    print("\n=== 重要性评分演示 ===")
    
    # 创建评分器
    llm = MockLLM()
    scorer = ImportanceScorer(llm)
    
    # 创建测试记忆
    memories = [
        MemoryStore(
            id=1,
            conversation_id=1,
            content="用户喜欢喝咖啡，这是一个重要的偏好信息",
            memory_type="long_term",
            importance_score=0.0,
            created_at=datetime.utcnow()
        ),
        MemoryStore(
            id=2,
            conversation_id=1,
            content="用户今天完成了重要的项目报告",
            memory_type="episodic",
            importance_score=0.0,
            created_at=datetime.utcnow()
        ),
        MemoryStore(
            id=3,
            conversation_id=1,
            content="这是一条普通的对话信息",
            memory_type="short_term",
            importance_score=0.0,
            created_at=datetime.utcnow()
        )
    ]
    
    for memory in memories:
        score = await scorer.score_memory(memory)
        memory.importance_score = score
        
        print(f"记忆内容: {memory.content[:40]}...")
        print(f"记忆类型: {memory.memory_type}")
        print(f"重要性分数: {score:.3f}")
        print()
    
    # 演示时间衰减
    print("时间衰减演示:")
    old_memory = MemoryStore(
        id=4,
        conversation_id=1,
        content="旧的重要记忆",
        memory_type="long_term",
        importance_score=0.8,
        created_at=datetime.utcnow() - timedelta(days=30)
    )
    
    decayed_score = scorer.calculate_decay_score(
        original_score=0.8,
        created_at=old_memory.created_at,
        access_count=0
    )
    
    print(f"原始分数: 0.800")
    print(f"衰减后分数: {decayed_score:.3f}")
    print(f"衰减比例: {(1 - decayed_score/0.8)*100:.1f}%")


async def demo_memory_compression():
    """演示记忆压缩功能"""
    print("\n=== 记忆压缩演示 ===")
    
    # 创建压缩器
    llm = MockLLM()
    compressor = MemoryCompressor(llm)
    
    # 创建要压缩的记忆
    memories_to_compress = [
        MemoryStore(
            id=1,
            conversation_id=1,
            content="用户喜欢喝咖啡，每天早上都要喝一杯",
            memory_type="short_term",
            importance_score=0.6,
            created_at=datetime.utcnow()
        ),
        MemoryStore(
            id=2,
            conversation_id=1,
            content="用户不喜欢喝茶，觉得茶的味道太淡",
            memory_type="short_term",
            importance_score=0.7,
            created_at=datetime.utcnow()
        ),
        MemoryStore(
            id=3,
            conversation_id=1,
            content="用户偏好热饮，不喜欢冷饮",
            memory_type="short_term",
            importance_score=0.5,
            created_at=datetime.utcnow()
        )
    ]
    
    print("原始记忆:")
    for i, memory in enumerate(memories_to_compress, 1):
        print(f"{i}. [{memory.memory_type}] {memory.content} (重要性: {memory.importance_score:.2f})")
    
    # 压缩记忆
    compressed_memory = await compressor.compress_memories(memories_to_compress)
    
    print(f"\n压缩后的记忆:")
    print(f"内容: {compressed_memory.content}")
    print(f"类型: {compressed_memory.memory_type}")
    print(f"重要性: {compressed_memory.importance_score:.2f}")
    print(f"元数据: {compressed_memory.memory_metadata}")
    
    # 演示关键信息提取
    print(f"\n关键信息提取演示:")
    key_info = await compressor.extract_key_information("用户喜欢喝咖啡，每天早上都要喝一杯")
    print(f"提取的关键信息: {key_info}")


async def demo_forgetting_mechanism():
    """演示遗忘机制"""
    print("\n=== 遗忘机制演示 ===")
    
    # 创建遗忘机制
    forgetting = ForgettingMechanism()
    
    # 创建不同年龄的记忆
    now = datetime.utcnow()
    memories = [
        MemoryStore(
            id=1,
            conversation_id=1,
            content="新记忆 - 刚刚创建",
            memory_type="short_term",
            importance_score=0.3,
            created_at=now - timedelta(hours=1),
            memory_metadata={"access_count": 0}
        ),
        MemoryStore(
            id=2,
            conversation_id=1,
            content="重要记忆 - 高重要性",
            memory_type="long_term",
            importance_score=0.9,
            created_at=now - timedelta(days=7),
            memory_metadata={"access_count": 5}
        ),
        MemoryStore(
            id=3,
            conversation_id=1,
            content="旧记忆 - 低重要性",
            memory_type="short_term",
            importance_score=0.2,
            created_at=now - timedelta(days=30),
            memory_metadata={"access_count": 1}
        ),
        MemoryStore(
            id=4,
            conversation_id=1,
            content="频繁访问的记忆",
            memory_type="long_term",
            importance_score=0.6,
            created_at=now - timedelta(days=15),
            memory_metadata={"access_count": 20}
        )
    ]
    
    print("记忆列表:")
    for memory in memories:
        age_days = (now - memory.created_at).days
        print(f"ID: {memory.id}, 年龄: {age_days}天, 重要性: {memory.importance_score:.2f}, "
              f"访问次数: {memory.memory_metadata.get('access_count', 0)}")
        print(f"内容: {memory.content}")
        print()
    
    # 计算保留分数
    print("保留分数计算:")
    for memory in memories:
        retention_score = forgetting.calculate_retention_score(memory, now)
        should_forget = forgetting.should_forget(memory, retention_score, threshold=0.3)
        print(f"记忆ID {memory.id}: 保留分数={retention_score:.3f}, 是否遗忘={should_forget}")
    
    # 应用遗忘机制
    print(f"\n应用遗忘机制:")
    forget_result = await forgetting.apply_forgetting(memories, threshold=0.3)
    
    print(f"总记忆数: {forget_result['total_memories']}")
    print(f"遗忘数量: {forget_result['forgotten_count']}")
    print(f"保留数量: {forget_result['retained_count']}")
    print(f"遗忘率: {forget_result['forgetting_rate']:.1%}")
    
    # 演示访问信息更新
    print(f"\n访问信息更新演示:")
    memory = memories[0]
    print(f"更新前 - 访问次数: {memory.memory_metadata.get('access_count', 0)}, "
          f"重要性: {memory.importance_score:.3f}")
    
    updated_memory = forgetting.update_access_info(memory)
    print(f"更新后 - 访问次数: {updated_memory.memory_metadata.get('access_count', 0)}, "
          f"重要性: {updated_memory.importance_score:.3f}")


async def demo_memory_manager():
    """演示记忆管理器"""
    print("\n=== 记忆管理器演示 ===")
    
    # 创建记忆管理器
    llm = MockLLM()
    mock_dao = MockDAO()
    
    # 模拟MemoryManager的初始化
    with Mock() as mock_db:
        memory_manager = MemoryManager(mock_db, llm)
        memory_manager.memory_dao = mock_dao
    
    # 添加不同类型的记忆
    print("添加记忆:")
    memories_added = []
    
    test_memories = [
        ("用户喜欢喝咖啡", None),
        ("用户今天完成了项目", None),
        ("Python是编程语言", "semantic"),
        ("这是对话上下文", "short_term")
    ]
    
    for content, memory_type in test_memories:
        memory = await memory_manager.add_memory(
            conversation_id=1,
            content=content,
            memory_type=memory_type
        )
        memories_added.append(memory)
        print(f"添加记忆: {content} -> 类型: {memory.memory_type}, 重要性: {memory.importance_score:.3f}")
    
    # 获取相关记忆
    print(f"\n获取相关记忆:")
    relevant_memories = await memory_manager.get_relevant_memories(
        conversation_id=1,
        query="用户偏好",
        limit=3
    )
    
    print(f"找到 {len(relevant_memories)} 条相关记忆:")
    for memory in relevant_memories:
        print(f"- {memory.content} (类型: {memory.memory_type}, 重要性: {memory.importance_score:.3f})")
    
    # 记忆维护
    print(f"\n记忆维护:")
    maintenance_result = await memory_manager.maintain_memories(conversation_id=1)
    
    print(f"维护结果:")
    print(f"- 升级数量: {maintenance_result['upgraded_count']}")
    print(f"- 压缩数量: {maintenance_result['compressed_count']}")
    print(f"- 遗忘数量: {maintenance_result['forgotten_count']}")
    print(f"- 总记忆数: {maintenance_result['total_memories']}")
    
    # 获取统计信息
    print(f"\n记忆统计:")
    stats = memory_manager.get_memory_statistics(conversation_id=1)
    print(f"总记忆数: {stats['total_memories']}")
    print(f"类型分布: {stats['type_distribution']}")
    print(f"平均重要性: {stats['average_importance']:.3f}")
    print(f"总访问次数: {stats['total_access_count']}")


async def main():
    """主演示函数"""
    print("阶段3.1 - 基础记忆系统演示")
    print("=" * 50)
    
    try:
        # 演示各个组件
        await demo_memory_classification()
        await demo_importance_scoring()
        await demo_memory_compression()
        await demo_forgetting_mechanism()
        await demo_memory_manager()
        
        print("\n" + "=" * 50)
        print("阶段3.1演示完成！")
        print("\n主要功能:")
        print("- 记忆自动分类 (短期/长期/情景/语义)")
        print("- 重要性评分 (多维度评估)")
        print("- 记忆压缩 (LLM驱动的摘要生成)")
        print("- 遗忘机制 (基于Ebbinghaus遗忘曲线)")
        print("- 记忆管理器 (统一管理记忆生命周期)")
        
    except Exception as e:
        print(f"演示过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
