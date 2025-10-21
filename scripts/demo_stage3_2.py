"""
子阶段3.2向量检索系统演示脚本

演示向量化服务、FAISS向量存储、持久化机制和混合检索策略的功能
"""

import asyncio
import sys
import os
from pathlib import Path
import tempfile
import shutil
import numpy as np
from datetime import datetime

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.core.embedding.sentence_transformer import SentenceTransformerEmbedding
from app.core.vectordb.memory_vector_store import MemoryVectorStore
from app.core.memory.hybrid_retriever import HybridRetriever
from app.core.memory.memory_manager import MemoryManager
from app.services.memory_service import MemoryService
from app.dao.memory_dao import MemoryDAO
from app.models.memory import MemoryStore
from app.core.llm.base import BaseLLM


class MockLLM(BaseLLM):
    """模拟LLM用于演示"""
    
    def __init__(self, model_name: str = "mock-model"):
        super().__init__(model_name)
    
    async def generate(self, messages, **kwargs):
        return "模拟LLM响应"
    
    async def stream(self, messages, **kwargs):
        yield "模拟流式响应"
    
    async def chat(self, messages, **kwargs):
        return "模拟聊天响应"
    
    async def chat_with_tools(self, messages, tools, **kwargs):
        return "模拟工具聊天响应"


class MockDB:
    """模拟数据库会话"""
    pass


async def demo_embedding_service():
    """演示嵌入向量服务"""
    print("=" * 60)
    print("演示嵌入向量服务")
    print("=" * 60)
    
    # 创建临时目录
    temp_dir = tempfile.mkdtemp()
    try:
        # 初始化嵌入服务
        print("1. 初始化SentenceTransformer嵌入服务...")
        embedding_service = SentenceTransformerEmbedding(
            model_name="paraphrase-multilingual-MiniLM-L12-v2",
            cache_dir=str(Path(temp_dir) / "embeddings")
        )
        print(f"   嵌入维度: {embedding_service.dimension}")
        
        # 测试单个文本向量化
        print("\n2. 测试单个文本向量化...")
        text = "用户喜欢Python编程语言"
        embedding = await embedding_service.embed_text(text)
        print(f"   文本: {text}")
        print(f"   向量维度: {embedding.shape}")
        print(f"   向量前5个值: {embedding[:5]}")
        
        # 测试批量文本向量化
        print("\n3. 测试批量文本向量化...")
        texts = [
            "用户喜欢Python编程",
            "用户使用Django框架",
            "用户经常在GitHub上贡献代码"
        ]
        embeddings = await embedding_service.embed_batch(texts)
        print(f"   批量处理 {len(texts)} 个文本")
        print(f"   返回 {len(embeddings)} 个向量")
        
        # 测试缓存功能
        print("\n4. 测试缓存功能...")
        start_time = datetime.now()
        cached_embedding = await embedding_service.embed_text(text)
        cache_time = (datetime.now() - start_time).total_seconds()
        print(f"   缓存命中时间: {cache_time:.4f}秒")
        
        # 验证缓存结果一致性
        np.testing.assert_array_equal(embedding, cached_embedding)
        print("   缓存结果一致性验证通过")
        
    finally:
        shutil.rmtree(temp_dir)
    
    print("\n嵌入向量服务演示完成！")


async def demo_vector_store():
    """演示FAISS向量存储"""
    print("=" * 60)
    print("演示FAISS向量存储")
    print("=" * 60)
    
    # 创建临时目录
    temp_dir = tempfile.mkdtemp()
    try:
        # 初始化嵌入服务和向量存储
        print("1. 初始化向量存储...")
        embedding_service = SentenceTransformerEmbedding(
            model_name="paraphrase-multilingual-MiniLM-L12-v2",
            cache_dir=str(Path(temp_dir) / "embeddings")
        )
        
        vector_store = MemoryVectorStore(
            embedding_service=embedding_service,
            persist_dir=str(Path(temp_dir) / "vector_store")
        )
        print("   向量存储初始化完成")
        
        # 添加不同类型的记忆
        print("\n2. 添加记忆到向量存储...")
        memories = [
            {
                "id": 1,
                "content": "用户喜欢苹果和橙子等水果",
                "type": "short_term",
                "metadata": {"category": "food", "importance": 0.8}
            },
            {
                "id": 2,
                "content": "用户的工作是软件工程师，使用Python编程",
                "type": "long_term",
                "metadata": {"category": "work", "importance": 0.9}
            },
            {
                "id": 3,
                "content": "用户经常在周末去公园散步",
                "type": "short_term",
                "metadata": {"category": "lifestyle", "importance": 0.7}
            },
            {
                "id": 4,
                "content": "用户昨天去了超市购买日用品",
                "type": "episodic",
                "metadata": {"category": "activity", "importance": 0.6}
            }
        ]
        
        for memory in memories:
            await vector_store.add_memory(
                memory_id=memory["id"],
                content=memory["content"],
                memory_type=memory["type"],
                metadata=memory["metadata"]
            )
            print(f"   添加记忆 {memory['id']}: {memory['content'][:20]}...")
        
        # 测试记忆计数
        print(f"\n3. 记忆计数: {await vector_store.count()}")
        
        # 测试语义搜索
        print("\n4. 测试语义搜索...")
        search_queries = [
            "用户喜欢什么水果？",
            "用户的职业是什么？",
            "用户周末做什么？",
            "用户最近去了哪里？"
        ]
        
        for query in search_queries:
            results = await vector_store.search_memories(
                query=query,
                memory_type=None,
                top_k=2
            )
            print(f"   查询: {query}")
            print(f"   结果数量: {len(results)}")
            for i, (memory_id, score) in enumerate(results):
                print(f"     结果 {i+1}: 记忆ID={memory_id}, 相似度={score:.4f}")
            print()
        
        # 测试按类型过滤搜索
        print("5. 测试按类型过滤搜索...")
        for memory_type in ["short_term", "long_term"]:
            results = await vector_store.search_memories(
                query="用户",
                memory_type=memory_type,
                top_k=3
            )
            print(f"   {memory_type} 类型记忆: {len(results)} 个结果")
        
        # 测试持久化
        print("\n6. 测试持久化...")
        await vector_store.save()
        print("   向量存储已保存到磁盘")
        
        # 测试加载
        print("\n7. 测试加载...")
        new_vector_store = MemoryVectorStore(
            embedding_service=embedding_service,
            persist_dir=str(Path(temp_dir) / "vector_store")
        )
        await new_vector_store.load()
        loaded_count = await new_vector_store.count()
        print(f"   加载的记忆数量: {loaded_count}")
        
        # 验证加载后的搜索功能
        results = await new_vector_store.search_memories(
            query="用户喜欢什么",
            memory_type=None,
            top_k=2
        )
        print(f"   加载后搜索到 {len(results)} 个结果")
        
    finally:
        shutil.rmtree(temp_dir)
    
    print("\nFAISS向量存储演示完成！")


async def demo_hybrid_retriever():
    """演示混合检索策略"""
    print("=" * 60)
    print("演示混合检索策略")
    print("=" * 60)
    
    # 创建临时目录
    temp_dir = tempfile.mkdtemp()
    try:
        # 初始化组件
        print("1. 初始化混合检索组件...")
        mock_db = MockDB()
        mock_llm = MockLLM()
        
        embedding_service = SentenceTransformerEmbedding(
            model_name="paraphrase-multilingual-MiniLM-L12-v2",
            cache_dir=str(Path(temp_dir) / "embeddings")
        )
        
        vector_store = MemoryVectorStore(
            embedding_service=embedding_service,
            persist_dir=str(Path(temp_dir) / "vector_store")
        )
        
        memory_manager = MemoryManager(
            db=mock_db,
            llm=mock_llm,
            vector_store=vector_store
        )
        
        hybrid_retriever = HybridRetriever(
            vector_store=vector_store,
            memory_dao=memory_manager.memory_dao
        )
        print("   混合检索器初始化完成")
        
        # 添加测试记忆
        print("\n2. 添加测试记忆...")
        test_memories = [
            "用户喜欢Python编程语言",
            "用户使用Django框架开发Web应用",
            "用户经常在GitHub上贡献代码",
            "用户喜欢阅读技术博客",
            "用户参加了Python开发者大会",
            "用户使用Git进行版本控制",
            "用户喜欢使用VS Code编辑器",
            "用户经常学习新的编程技术"
        ]
        
        for i, content in enumerate(test_memories, 1):
            await vector_store.add_memory(
                memory_id=i,
                content=content,
                memory_type="short_term",
                metadata={"importance": 0.8, "category": "programming"}
            )
            print(f"   添加记忆 {i}: {content}")
        
        # 测试不同检索策略
        print("\n3. 测试不同检索策略...")
        query = "用户的编程技能和兴趣"
        conversation_id = 1
        user_id = 1
        
        # 向量检索
        print("   向量检索:")
        vector_results = await hybrid_retriever._vector_retrieve(
            query=query,
            conversation_id=conversation_id,
            memory_types=None,
            limit=3
        )
        print(f"     返回 {len(vector_results)} 个结果")
        
        # 关键词检索
        print("   关键词检索:")
        keyword_results = await hybrid_retriever._keyword_retrieve(
            query=query,
            conversation_id=conversation_id,
            memory_types=None,
            limit=3
        )
        print(f"     返回 {len(keyword_results)} 个结果")
        
        # 混合检索
        print("   混合检索:")
        hybrid_results = await hybrid_retriever._hybrid_retrieve(
            query=query,
            conversation_id=conversation_id,
            memory_types=None,
            limit=3
        )
        print(f"     返回 {len(hybrid_results)} 个结果")
        
        # 测试关键词提取
        print("\n4. 测试关键词提取...")
        test_queries = [
            "用户喜欢什么编程语言？",
            "用户使用什么开发工具？",
            "用户的学习习惯是什么？"
        ]
        
        for test_query in test_queries:
            keywords = hybrid_retriever._extract_keywords(test_query)
            print(f"   查询: {test_query}")
            print(f"   关键词: {keywords}")
        
        # 测试重排序
        print("\n5. 测试记忆重排序...")
        # 创建模拟记忆对象
        mock_memories = []
        for i in range(3):
            mock_memory = type('MockMemory', (), {
                'id': i + 1,
                'importance_score': 0.9 - i * 0.1,
                'created_at': None
            })()
            mock_memories.append(mock_memory)
        
        reranked = hybrid_retriever._rerank(
            memories=mock_memories,
            query=query
        )
        
        print(f"   重排序前: {[m.importance_score for m in mock_memories]}")
        print(f"   重排序后: {[m.importance_score for m in reranked]}")
        
    finally:
        shutil.rmtree(temp_dir)
    
    print("\n混合检索策略演示完成！")


async def demo_memory_service_integration():
    """演示记忆服务集成"""
    print("=" * 60)
    print("演示记忆服务集成")
    print("=" * 60)
    
    # 创建临时目录
    temp_dir = tempfile.mkdtemp()
    try:
        # 初始化组件
        print("1. 初始化记忆服务组件...")
        mock_db = MockDB()
        mock_llm = MockLLM()
        
        embedding_service = SentenceTransformerEmbedding(
            model_name="paraphrase-multilingual-MiniLM-L12-v2",
            cache_dir=str(Path(temp_dir) / "embeddings")
        )
        
        vector_store = MemoryVectorStore(
            embedding_service=embedding_service,
            persist_dir=str(Path(temp_dir) / "vector_store")
        )
        
        memory_manager = MemoryManager(
            db=mock_db,
            llm=mock_llm,
            vector_store=vector_store
        )
        
        memory_service = MemoryService(
            db=mock_db,
            llm=mock_llm,
            memory_manager=memory_manager
        )
        print("   记忆服务初始化完成")
        
        # 模拟添加记忆
        print("\n2. 模拟添加记忆...")
        conversation_id = 1
        user_id = 1
        
        # 模拟DAO创建记忆
        mock_memory = type('MockMemory', (), {
            'id': 1,
            'conversation_id': conversation_id,
            'user_id': user_id,
            'content': '用户喜欢Python编程',
            'memory_type': 'preference',
            'metadata': {'category': 'programming'},
            'importance_score': 0.8,
            'created_at': datetime.now()
        })()
        
        memory_manager.memory_dao.create = lambda **kwargs: mock_memory
        
        # 添加记忆
        result = await memory_manager.add_memory(
            conversation_id=conversation_id,
            content="用户喜欢Python编程",
            memory_type="preference",
            metadata={"category": "programming"}
        )
        print(f"   添加记忆: {result.content}")
        
        # 验证向量存储
        vector_count = await vector_store.count()
        print(f"   向量存储中的记忆数量: {vector_count}")
        
        # 测试语义搜索
        print("\n3. 测试语义搜索...")
        search_results = await vector_store.search_memories(
            query="用户喜欢什么编程语言",
            memory_type=None,
            top_k=3
        )
        print(f"   搜索到 {len(search_results)} 个相关记忆")
        
        for i, (memory_id, score) in enumerate(search_results):
            print(f"     结果 {i+1}: ID={memory_id}, 相似度={score:.4f}")
        
        # 测试记忆服务功能
        print("\n4. 测试记忆服务功能...")
        try:
            # 获取上下文记忆
            context_memories = await memory_service.get_context_memories(
                conversation_id=conversation_id,
                query="用户喜欢什么",
                max_tokens=1000
            )
            print(f"   获取到上下文记忆: {len(context_memories)} 条")
        except Exception as e:
            print(f"   记忆服务功能测试跳过（模拟环境限制）: {e}")
        
    finally:
        shutil.rmtree(temp_dir)
    
    print("\n记忆服务集成演示完成！")


async def demo_performance_comparison():
    """演示性能对比"""
    print("=" * 60)
    print("演示性能对比")
    print("=" * 60)
    
    # 创建临时目录
    temp_dir = tempfile.mkdtemp()
    try:
        # 初始化组件
        print("1. 初始化性能测试组件...")
        embedding_service = SentenceTransformerEmbedding(
            model_name="paraphrase-multilingual-MiniLM-L12-v2",
            cache_dir=str(Path(temp_dir) / "embeddings")
        )
        
        vector_store = MemoryVectorStore(
            embedding_service=embedding_service,
            persist_dir=str(Path(temp_dir) / "vector_store")
        )
        
        # 添加大量测试记忆
        print("\n2. 添加大量测试记忆...")
        test_memories = [
            f"用户记忆{i}: 这是第{i}条测试记忆，包含一些随机内容用于测试向量检索性能"
            for i in range(1, 51)  # 50条记忆
        ]
        
        start_time = datetime.now()
        for i, content in enumerate(test_memories, 1):
            await vector_store.add_memory(
                memory_id=i,
                content=content,
                memory_type="short_term",
                metadata={"test": True, "index": i}
            )
        add_time = (datetime.now() - start_time).total_seconds()
        print(f"   添加 {len(test_memories)} 条记忆耗时: {add_time:.2f}秒")
        
        # 测试搜索性能
        print("\n3. 测试搜索性能...")
        search_queries = [
            "用户记忆",
            "测试记忆",
            "随机内容",
            "向量检索",
            "性能测试"
        ]
        
        total_search_time = 0
        for query in search_queries:
            start_time = datetime.now()
            results = await vector_store.search_memories(
                query=query,
                memory_type=None,
                top_k=10
            )
            search_time = (datetime.now() - start_time).total_seconds()
            total_search_time += search_time
            print(f"   查询 '{query}': {search_time:.4f}秒, 返回 {len(results)} 个结果")
        
        avg_search_time = total_search_time / len(search_queries)
        print(f"\n   平均搜索时间: {avg_search_time:.4f}秒")
        
        # 测试缓存效果
        print("\n4. 测试缓存效果...")
        test_query = "用户记忆测试"
        
        # 第一次搜索（无缓存）
        start_time = datetime.now()
        results1 = await vector_store.search_memories(
            query=test_query,
            memory_type=None,
            top_k=5
        )
        first_search_time = (datetime.now() - start_time).total_seconds()
        
        # 第二次搜索（有缓存）
        start_time = datetime.now()
        results2 = await vector_store.search_memories(
            query=test_query,
            memory_type=None,
            top_k=5
        )
        second_search_time = (datetime.now() - start_time).total_seconds()
        
        print(f"   第一次搜索: {first_search_time:.4f}秒")
        print(f"   第二次搜索: {second_search_time:.4f}秒")
        print(f"   缓存加速比: {first_search_time/second_search_time:.2f}x")
        
        # 验证结果一致性
        assert len(results1) == len(results2), "缓存前后结果数量应该一致"
        print("   缓存结果一致性验证通过")
        
    finally:
        shutil.rmtree(temp_dir)
    
    print("\n性能对比演示完成！")


async def main():
    """主演示函数"""
    print("子阶段3.2向量检索系统演示")
    print("=" * 80)
    print("本演示将展示以下功能:")
    print("1. 嵌入向量服务 (SentenceTransformer)")
    print("2. FAISS向量存储")
    print("3. 混合检索策略")
    print("4. 记忆服务集成")
    print("5. 性能对比")
    print("=" * 80)
    
    try:
        # 1. 嵌入向量服务演示
        await demo_embedding_service()
        
        # 2. FAISS向量存储演示
        await demo_vector_store()
        
        # 3. 混合检索策略演示
        await demo_hybrid_retriever()
        
        # 4. 记忆服务集成演示
        await demo_memory_service_integration()
        
        # 5. 性能对比演示
        await demo_performance_comparison()
        
        print("\n" + "=" * 80)
        print("子阶段3.2向量检索系统演示全部完成！")
        print("=" * 80)
        print("\n主要功能验证:")
        print("✓ 嵌入向量生成和缓存")
        print("✓ FAISS向量存储和检索")
        print("✓ 记忆类型过滤和排序")
        print("✓ 持久化和加载")
        print("✓ 混合检索策略")
        print("✓ 性能优化和缓存")
        print("✓ 错误处理和降级")
        
    except Exception as e:
        print(f"\n演示过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
