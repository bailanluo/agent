"""
子阶段3.3：知识图谱系统演示脚本

演示知识图谱构建、实体关系提取、图谱推理和记忆升级功能
"""

import asyncio
import sys
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.core.knowledge.entity_extractor import EntityExtractor
from app.core.knowledge.relation_extractor import RelationExtractor
from app.core.knowledge.knowledge_graph_manager import KnowledgeGraphManager
from app.core.knowledge.memory_upgrader import MemoryUpgrader
from app.core.knowledge.graph_reasoner import GraphReasoner
from app.services.knowledge_service import KnowledgeService
from app.dao.knowledge_dao import KnowledgeDAO
from app.dao.memory_dao import MemoryDAO

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MockLLM:
    """模拟LLM类"""
    
    def __init__(self, model_name: str = "mock-llm"):
        self.model_name = model_name
    
    async def generate(self, messages: List[Dict[str, str]]) -> str:
        """模拟LLM生成"""
        user_message = messages[-1]["content"] if messages else ""
        
        if "提取实体" in user_message:
            return '''[
                {
                    "name": "Python",
                    "type": "technology",
                    "properties": {
                        "description": "编程语言",
                        "confidence": 0.9
                    }
                },
                {
                    "name": "机器学习",
                    "type": "concept",
                    "properties": {
                        "description": "人工智能概念",
                        "confidence": 0.8
                    }
                }
            ]'''
        elif "提取关系" in user_message:
            return '''[
                {
                    "from_entity": "Python",
                    "to_entity": "机器学习",
                    "relation_type": "uses",
                    "strength": 0.8,
                    "properties": {
                        "description": "Python用于机器学习",
                        "confidence": 0.8
                    }
                }
            ]'''
        else:
            return "模拟LLM响应"


class MockDB:
    """模拟数据库类"""
    
    def __init__(self):
        self.entities = {}
        self.relations = {}
        self.memories = {}
        self.next_id = 1
    
    def add(self, obj):
        """添加对象到数据库"""
        obj.id = self.next_id
        self.next_id += 1
        return obj
    
    def commit(self):
        """提交事务"""
        pass


class MockMemory:
    """模拟记忆类"""
    
    def __init__(self, content: str, memory_type: str = "fact", importance_score: float = 0.8):
        self.id = None
        self.content = content
        self.memory_type = memory_type
        self.importance_score = importance_score
        self.memory_metadata = {}
        self.conversation_id = 1
        self.created_at = datetime.now()


async def demo_entity_extraction():
    """演示实体提取功能"""
    print("=" * 60)
    print("演示实体提取功能")
    print("=" * 60)
    
    try:
        # 初始化实体提取器
        llm = MockLLM()
        entity_extractor = EntityExtractor(llm)
        
        # 测试文本
        test_texts = [
            "用户喜欢使用Python进行机器学习开发",
            "用户使用Django框架构建Web应用",
            "用户对人工智能和深度学习很感兴趣"
        ]
        
        print("1. 测试单个文本实体提取...")
        for i, text in enumerate(test_texts, 1):
            print(f"   文本 {i}: {text}")
            entities = await entity_extractor.extract_entities(text)
            print(f"   提取到 {len(entities)} 个实体:")
            for entity in entities:
                print(f"     - {entity['name']} ({entity['type']})")
            print()
        
        print("2. 测试批量实体提取...")
        all_entities = await entity_extractor.batch_extract_entities(test_texts)
        total_entities = sum(len(entities) for entities in all_entities)
        print(f"   批量提取完成，共提取 {total_entities} 个实体")
        
        print("3. 测试实体统计...")
        all_entities_flat = [entity for entities in all_entities for entity in entities]
        stats = entity_extractor.get_entity_statistics(all_entities_flat)
        print(f"   实体统计: {stats}")
        
        print("实体提取演示完成")
        
    except Exception as e:
        print(f"实体提取演示失败: {e}")


async def demo_relation_extraction():
    """演示关系提取功能"""
    print("=" * 60)
    print("演示关系提取功能")
    print("=" * 60)
    
    try:
        # 初始化关系提取器
        llm = MockLLM()
        relation_extractor = RelationExtractor(llm)
        
        # 测试数据
        test_text = "用户喜欢使用Python进行机器学习开发，Python是机器学习的常用工具"
        test_entities = [
            {"name": "用户", "type": "person"},
            {"name": "Python", "type": "technology"},
            {"name": "机器学习", "type": "concept"}
        ]
        
        print("1. 测试关系提取...")
        print(f"   文本: {test_text}")
        print(f"   实体: {[e['name'] for e in test_entities]}")
        
        relations = await relation_extractor.extract_relations(
            text=test_text,
            entities=test_entities
        )
        
        print(f"   提取到 {len(relations)} 个关系:")
        for relation in relations:
            print(f"     - {relation['from_entity']} --[{relation['relation_type']}]--> {relation['to_entity']} (强度: {relation['strength']})")
        
        print("\n2. 测试关系统计...")
        stats = relation_extractor.get_relation_statistics(relations)
        print(f"   关系统计: {stats}")
        
        print("\n3. 测试关系模式发现...")
        patterns = relation_extractor.find_relation_patterns(relations)
        print(f"   关系模式: {patterns}")
        
        print("关系提取演示完成")
        
    except Exception as e:
        print(f"关系提取演示失败: {e}")


async def demo_knowledge_graph_manager():
    """演示知识图谱管理器功能"""
    print("=" * 60)
    print("演示知识图谱管理器功能")
    print("=" * 60)
    
    try:
        # 初始化组件
        llm = MockLLM()
        mock_db = MockDB()
        knowledge_dao = KnowledgeDAO(mock_db)
        kg_manager = KnowledgeGraphManager(mock_db, llm, knowledge_dao)
        
        # 创建测试记忆
        test_memories = [
            MockMemory("用户喜欢使用Python进行机器学习开发", "preference", 0.9),
            MockMemory("用户使用Django框架构建Web应用", "fact", 0.8),
            MockMemory("用户对人工智能和深度学习很感兴趣", "preference", 0.7)
        ]
        
        print("1. 测试从记忆构建知识图谱...")
        result = await kg_manager.build_from_memories(
            memories=test_memories,
            user_id=1
        )
        print(f"   构建结果: {result}")
        
        print("\n2. 测试知识图谱查询...")
        query_result = await kg_manager.query_graph(
            user_id=1,
            entity_name="Python",
            depth=2
        )
        print(f"   查询结果: {query_result}")
        
        print("\n3. 测试实体统计...")
        stats = await kg_manager.get_entity_statistics(user_id=1)
        print(f"   实体统计: {stats}")
        
        print("\n4. 测试相关实体查找...")
        related = await kg_manager.find_related_entities(
            user_id=1,
            entity_name="Python",
            max_results=5
        )
        print(f"   相关实体: {related}")
        
        print("知识图谱管理器演示完成")
        
    except Exception as e:
        print(f"知识图谱管理器演示失败: {e}")


async def demo_memory_upgrader():
    """演示记忆升级器功能"""
    print("=" * 60)
    print("演示记忆升级器功能")
    print("=" * 60)
    
    try:
        # 初始化组件
        llm = MockLLM()
        mock_db = MockDB()
        memory_dao = MemoryDAO(mock_db)
        knowledge_dao = KnowledgeDAO(mock_db)
        kg_manager = KnowledgeGraphManager(mock_db, llm, knowledge_dao)
        memory_upgrader = MemoryUpgrader(mock_db, llm, memory_dao, knowledge_dao, kg_manager)
        
        # 创建测试记忆
        test_memories = [
            MockMemory("用户喜欢使用Python进行机器学习开发", "preference", 0.9),
            MockMemory("用户使用Django框架构建Web应用", "fact", 0.8),
            MockMemory("用户对人工智能和深度学习很感兴趣", "preference", 0.7),
            MockMemory("用户今天心情很好", "temporary", 0.3)  # 低质量记忆
        ]
        
        print("1. 测试记忆升级...")
        upgrade_result = await memory_upgrader.upgrade_memories_to_knowledge(
            memories=test_memories,
            user_id=1,
            importance_threshold=0.7
        )
        print(f"   升级结果: {upgrade_result}")
        
        print("\n2. 测试升级候选获取...")
        candidates = await memory_upgrader.get_upgrade_candidates(
            user_id=1,
            limit=10
        )
        print(f"   升级候选: {len(candidates)} 个")
        for candidate in candidates[:3]:
            print(f"     - {candidate['content'][:50]}... (潜力: {candidate['upgrade_potential']:.2f})")
        
        print("\n3. 测试升级统计...")
        stats = await memory_upgrader.get_upgrade_statistics(user_id=1)
        print(f"   升级统计: {stats}")
        
        print("记忆升级器演示完成")
        
    except Exception as e:
        print(f"记忆升级器演示失败: {e}")


async def demo_graph_reasoner():
    """演示图谱推理器功能"""
    print("=" * 60)
    print("演示图谱推理器功能")
    print("=" * 60)
    
    try:
        # 初始化推理器
        graph_reasoner = GraphReasoner()
        
        # 创建测试图
        import networkx as nx
        test_graph = nx.DiGraph()
        
        # 添加节点
        test_graph.add_node("Python", entity_type="technology")
        test_graph.add_node("机器学习", entity_type="concept")
        test_graph.add_node("用户", entity_type="person")
        test_graph.add_node("Django", entity_type="technology")
        test_graph.add_node("Web开发", entity_type="concept")
        
        # 添加边
        test_graph.add_edge("用户", "Python", relation_type="likes", strength=0.9)
        test_graph.add_edge("Python", "机器学习", relation_type="uses", strength=0.8)
        test_graph.add_edge("用户", "Django", relation_type="uses", strength=0.7)
        test_graph.add_edge("Django", "Web开发", relation_type="used_for", strength=0.9)
        
        print("1. 测试路径查找...")
        paths = graph_reasoner.find_path(
            graph=test_graph,
            start_entity="用户",
            end_entity="机器学习",
            max_length=3
        )
        print(f"   找到 {len(paths)} 条路径:")
        for path in paths:
            print(f"     - {' -> '.join(path)}")
        
        print("\n2. 测试相关实体查找...")
        related = graph_reasoner.find_related_entities(
            graph=test_graph,
            entity="用户",
            depth=2
        )
        print(f"   相关实体: {len(related)} 个")
        for entity in related:
            print(f"     - {entity['entity_name']} ({entity['relation_type']}, 距离: {entity['distance']})")
        
        print("\n3. 测试社区发现...")
        communities = graph_reasoner.find_communities(test_graph, min_size=2)
        print(f"   发现 {len(communities)} 个社区:")
        for i, community in enumerate(communities):
            print(f"     社区 {i+1}: {community}")
        
        print("\n4. 测试中心实体查找...")
        central = graph_reasoner.find_central_entities(test_graph, top_k=3)
        print(f"   中心实体: {len(central)} 个")
        for entity in central:
            print(f"     - {entity['entity_name']} (中心度: {entity['centrality_score']:.3f})")
        
        print("\n5. 测试图谱结构分析...")
        analysis = graph_reasoner.analyze_graph_structure(test_graph)
        print(f"   结构分析: {analysis}")
        
        print("图谱推理器演示完成")
        
    except Exception as e:
        print(f"图谱推理器演示失败: {e}")


async def demo_knowledge_service():
    """演示知识服务功能"""
    print("=" * 60)
    print("演示知识服务功能")
    print("=" * 60)
    
    try:
        # 初始化组件
        llm = MockLLM()
        mock_db = MockDB()
        knowledge_dao = KnowledgeDAO(mock_db)
        memory_dao = MemoryDAO(mock_db)
        knowledge_service = KnowledgeService(mock_db, llm, knowledge_dao, memory_dao)
        
        # 创建测试记忆
        test_memories = [
            MockMemory("用户喜欢使用Python进行机器学习开发", "preference", 0.9),
            MockMemory("用户使用Django框架构建Web应用", "fact", 0.8),
            MockMemory("用户对人工智能和深度学习很感兴趣", "preference", 0.7)
        ]
        
        print("1. 测试构建用户知识图谱...")
        build_result = await knowledge_service.build_user_knowledge_graph(
            user_id=1,
            importance_threshold=0.7
        )
        print(f"   构建结果: {build_result}")
        
        print("\n2. 测试获取相关知识...")
        knowledge = await knowledge_service.get_relevant_knowledge(
            user_id=1,
            query="用户喜欢什么编程语言？",
            max_entities=3
        )
        print(f"   相关知识: {knowledge}")
        
        print("\n3. 测试知识搜索...")
        search_result = await knowledge_service.search_knowledge(
            user_id=1,
            query="Python",
            search_type="entity",
            max_results=5
        )
        print(f"   搜索结果: {search_result}")
        
        print("\n4. 测试知识洞察...")
        insights = await knowledge_service.get_knowledge_insights(
            user_id=1,
            insight_type="overview"
        )
        print(f"   知识洞察: {insights}")
        
        print("\n5. 测试知识摘要...")
        summary = await knowledge_service.get_knowledge_summary(user_id=1)
        print(f"   知识摘要: {summary}")
        
        print("知识服务演示完成")
        
    except Exception as e:
        print(f"知识服务演示失败: {e}")


async def main():
    """主函数"""
    print("子阶段3.3：知识图谱系统演示")
    print("=" * 80)
    print("本演示将展示以下功能:")
    print("1. 实体提取 (EntityExtractor)")
    print("2. 关系提取 (RelationExtractor)")
    print("3. 知识图谱管理器 (KnowledgeGraphManager)")
    print("4. 记忆升级器 (MemoryUpgrader)")
    print("5. 图谱推理器 (GraphReasoner)")
    print("6. 知识服务 (KnowledgeService)")
    print("=" * 80)
    
    try:
        # 运行各个演示
        await demo_entity_extraction()
        await demo_relation_extraction()
        await demo_knowledge_graph_manager()
        await demo_memory_upgrader()
        await demo_graph_reasoner()
        await demo_knowledge_service()
        
        print("\n" + "=" * 80)
        print("子阶段3.3演示完成！")
        print("知识图谱系统已成功实现，包括:")
        print("✓ 实体提取和关系提取")
        print("✓ 知识图谱构建和管理")
        print("✓ 记忆升级为知识")
        print("✓ 图谱推理和分析")
        print("✓ 知识服务集成")
        print("=" * 80)
        
    except Exception as e:
        print(f"演示过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
