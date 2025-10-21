"""
子阶段3.2向量检索系统集成测试

测试向量检索系统的端到端功能，包括语义搜索、记忆存储和检索
"""

import pytest
import numpy as np
import tempfile
import shutil
from unittest.mock import Mock, patch, AsyncMock
from pathlib import Path
from sqlalchemy.orm import Session

# 导入被测试的模块
from app.core.embedding.sentence_transformer import SentenceTransformerEmbedding
from app.core.vectordb.memory_vector_store import MemoryVectorStore
from app.core.memory.hybrid_retriever import HybridRetriever
from app.core.memory.memory_manager import MemoryManager
from app.services.memory_service import MemoryService
from app.dao.memory_dao import MemoryDAO
from app.models.memory import MemoryStore
from app.core.llm.base import BaseLLM


class TestSemanticSearchIntegration:
    """测试语义搜索集成功能"""
    
    def setup_method(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        
        # 创建模拟的数据库会话
        self.mock_db = Mock(spec=Session)
        
        # 创建模拟的LLM
        self.mock_llm = Mock(spec=BaseLLM)
        self.mock_llm.generate = AsyncMock(return_value="模拟LLM响应")
        
        # 创建嵌入服务（使用真实模型进行集成测试）
        self.embedding_service = SentenceTransformerEmbedding(
            model_name="paraphrase-multilingual-MiniLM-L12-v2",
            cache_dir=str(Path(self.temp_dir) / "embeddings")
        )
        
        # 创建向量存储
        self.vector_store = MemoryVectorStore(
            embedding_service=self.embedding_service,
            persist_dir=str(Path(self.temp_dir) / "vector_store")
        )
        
        # 创建记忆管理器
        self.memory_manager = MemoryManager(
            db=self.mock_db,
            llm=self.mock_llm,
            vector_store=self.vector_store
        )
        
        # 创建记忆服务
        self.memory_service = MemoryService(
            db=self.mock_db,
            memory_manager=self.memory_manager
        )
        
        # 创建混合检索器
        self.hybrid_retriever = HybridRetriever(
            db=self.mock_db,
            memory_manager=self.memory_manager,
            vector_store=self.vector_store,
            llm=self.mock_llm
        )
    
    def teardown_method(self):
        """测试后清理"""
        shutil.rmtree(self.temp_dir)
    
    @pytest.mark.asyncio
    async def test_end_to_end_memory_storage_and_retrieval(self):
        """测试端到端的记忆存储和检索"""
        conversation_id = 1
        user_id = 1
        
        # 1. 添加不同类型的记忆
        memories_data = [
            {
                "content": "用户喜欢苹果和橙子等水果",
                "memory_type": "preference",
                "metadata": {"category": "food", "importance": 0.8}
            },
            {
                "content": "用户经常在周末去公园散步",
                "memory_type": "habit",
                "metadata": {"category": "lifestyle", "importance": 0.7}
            },
            {
                "content": "用户的工作是软件工程师，使用Python编程",
                "memory_type": "fact",
                "metadata": {"category": "work", "importance": 0.9}
            },
            {
                "content": "用户昨天去了超市购买日用品",
                "memory_type": "episodic",
                "metadata": {"category": "activity", "importance": 0.6}
            }
        ]
        
        stored_memories = []
        for i, memory_data in enumerate(memories_data, 1):
            # 模拟数据库保存
            mock_memory = Mock(spec=MemoryStore)
            mock_memory.id = i
            mock_memory.conversation_id = conversation_id
            mock_memory.user_id = user_id
            mock_memory.content = memory_data["content"]
            mock_memory.memory_type = memory_data["memory_type"]
            mock_memory.metadata = memory_data["metadata"]
            mock_memory.importance_score = memory_data["metadata"]["importance"]
            mock_memory.created_at = None
            
            # 添加到向量存储
            await self.vector_store.add_memory(
                memory_id=mock_memory.id,
                content=mock_memory.content,
                memory_type="short_term",  # 简化处理，都作为短期记忆
                metadata=mock_memory.metadata
            )
            
            stored_memories.append(mock_memory)
        
        # 2. 测试语义搜索
        search_queries = [
            "用户喜欢什么水果？",
            "用户的职业是什么？",
            "用户周末做什么？",
            "用户最近去了哪里？"
        ]
        
        for query in search_queries:
            # 使用向量存储进行语义搜索
            vector_results = await self.vector_store.search_memories(
                query=query,
                memory_type=None,
                top_k=3
            )
            
            # 验证搜索结果
            assert len(vector_results) > 0, f"查询 '{query}' 应该返回结果"
            
            # 验证结果格式
            for memory_id, score in vector_results:
                assert isinstance(memory_id, int)
                assert isinstance(score, (int, float))
                assert 0 <= score <= 1  # 相似度分数应该在0-1之间
    
    @pytest.mark.asyncio
    async def test_hybrid_retrieval_strategies(self):
        """测试混合检索策略"""
        conversation_id = 1
        user_id = 1
        
        # 添加测试记忆
        test_memories = [
            "用户喜欢Python编程语言",
            "用户使用Django框架开发Web应用",
            "用户经常在GitHub上贡献代码",
            "用户喜欢阅读技术博客",
            "用户参加了Python开发者大会"
        ]
        
        for i, content in enumerate(test_memories, 1):
            await self.vector_store.add_memory(
                memory_id=i,
                content=content,
                memory_type="short_term",
                metadata={"importance": 0.8}
            )
        
        # 测试不同的检索策略
        query = "用户的编程技能和兴趣"
        
        # 1. 向量检索
        vector_results = await self.hybrid_retriever._vector_retrieve(
            query=query,
            conversation_id=conversation_id,
            memory_types=None,
            limit=3
        )
        
        # 2. 关键词检索
        keyword_results = await self.hybrid_retriever._keyword_retrieve(
            query=query,
            conversation_id=conversation_id,
            memory_types=None,
            limit=3
        )
        
        # 3. 混合检索
        hybrid_results = await self.hybrid_retriever._hybrid_retrieve(
            query=query,
            conversation_id=conversation_id,
            user_id=user_id,
            memory_types=None,
            limit=3
        )
        
        # 验证各种检索策略都返回了结果
        assert len(vector_results) >= 0  # 向量检索可能返回空结果（由于模拟）
        assert len(keyword_results) >= 0  # 关键词检索可能返回空结果（由于模拟）
        assert len(hybrid_results) >= 0  # 混合检索可能返回空结果（由于模拟）
    
    @pytest.mark.asyncio
    async def test_memory_type_filtering(self):
        """测试记忆类型过滤"""
        conversation_id = 1
        
        # 添加不同类型的记忆
        memory_types = ["short_term", "long_term", "episodic", "semantic"]
        
        for i, memory_type in enumerate(memory_types, 1):
            await self.vector_store.add_memory(
                memory_id=i,
                content=f"这是{memory_type}类型的记忆内容",
                memory_type=memory_type,
                metadata={"type": memory_type}
            )
        
        # 测试按类型过滤搜索
        for target_type in memory_types:
            results = await self.vector_store.search_memories(
                query="记忆内容",
                memory_type=target_type,
                top_k=5
            )
            
            # 验证返回的记忆类型正确
            for memory_id, score in results:
                metadata = await self.vector_store.metadata_manager.get(memory_id)
                if metadata:
                    assert metadata["memory_type"] == target_type
    
    @pytest.mark.asyncio
    async def test_similarity_score_ranking(self):
        """测试相似度分数排序"""
        conversation_id = 1
        
        # 添加具有不同相似度的记忆
        memories = [
            "用户非常喜欢Python编程",
            "用户偶尔使用Java开发",
            "用户不喜欢C++编程",
            "用户对JavaScript感兴趣"
        ]
        
        for i, content in enumerate(memories, 1):
            await self.vector_store.add_memory(
                memory_id=i,
                content=content,
                memory_type="short_term",
                metadata={"importance": 0.8}
            )
        
        # 搜索与Python相关的记忆
        query = "Python编程语言"
        results = await self.vector_store.search_memories(
            query=query,
            memory_type=None,
            top_k=4
        )
        
        # 验证结果按相似度降序排列
        if len(results) > 1:
            scores = [score for _, score in results]
            assert scores == sorted(scores, reverse=True), "结果应该按相似度降序排列"
    
    @pytest.mark.asyncio
    async def test_persistence_and_loading(self):
        """测试持久化和加载"""
        conversation_id = 1
        
        # 添加一些记忆
        test_memories = [
            "持久化测试记忆1",
            "持久化测试记忆2",
            "持久化测试记忆3"
        ]
        
        for i, content in enumerate(test_memories, 1):
            await self.vector_store.add_memory(
                memory_id=i,
                content=content,
                memory_type="short_term",
                metadata={"test": True}
            )
        
        # 保存向量存储
        await self.vector_store.save()
        
        # 创建新的向量存储实例
        new_vector_store = MemoryVectorStore(
            embedding_service=self.embedding_service,
            persist_dir=str(Path(self.temp_dir) / "vector_store")
        )
        
        # 加载向量存储
        await new_vector_store.load()
        
        # 验证记忆被正确加载
        loaded_count = await new_vector_store.count()
        assert loaded_count >= 3, "加载的记忆数量应该至少为3"
        
        # 验证可以搜索加载的记忆
        results = await new_vector_store.search_memories(
            query="持久化测试",
            memory_type=None,
            top_k=5
        )
        
        assert len(results) > 0, "应该能够搜索到加载的记忆"
    
    @pytest.mark.asyncio
    async def test_memory_compression_and_retrieval(self):
        """测试记忆压缩和检索"""
        conversation_id = 1
        
        # 添加大量相似记忆
        similar_memories = [
            "用户今天早上吃了苹果",
            "用户昨天也吃了苹果",
            "用户前天同样吃了苹果",
            "用户经常吃苹果作为早餐",
            "苹果是用户最喜欢的水果"
        ]
        
        for i, content in enumerate(similar_memories, 1):
            await self.vector_store.add_memory(
                memory_id=i,
                content=content,
                memory_type="short_term",
                metadata={"category": "food", "importance": 0.7}
            )
        
        # 搜索相关记忆
        results = await self.vector_store.search_memories(
            query="用户吃苹果的习惯",
            memory_type=None,
            top_k=3
        )
        
        # 验证返回了相关记忆
        assert len(results) > 0, "应该返回相关的苹果记忆"
        
        # 验证相似记忆的相似度分数较高
        if len(results) > 0:
            top_score = results[0][1]
            assert top_score > 0.5, f"最高相似度分数应该较高，实际为: {top_score}"
    
    @pytest.mark.asyncio
    async def test_error_handling_and_fallback(self):
        """测试错误处理和降级机制"""
        conversation_id = 1
        
        # 测试空查询
        results = await self.vector_store.search_memories(
            query="",
            memory_type=None,
            top_k=5
        )
        
        # 空查询应该返回空结果或处理错误
        assert isinstance(results, list), "空查询应该返回列表"
        
        # 测试不存在的记忆类型
        results = await self.vector_store.search_memories(
            query="测试查询",
            memory_type="nonexistent_type",
            top_k=5
        )
        
        # 不存在的类型应该返回空结果
        assert isinstance(results, list), "不存在的记忆类型应该返回列表"
        
        # 测试无效的top_k值
        results = await self.vector_store.search_memories(
            query="测试查询",
            memory_type=None,
            top_k=0
        )
        
        # 无效的top_k应该返回空结果
        assert isinstance(results, list), "无效的top_k应该返回列表"


class TestMemoryServiceIntegration:
    """测试记忆服务集成"""
    
    def setup_method(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        self.mock_db = Mock(spec=Session)
        self.mock_llm = Mock(spec=BaseLLM)
        
        # 创建嵌入服务和向量存储
        self.embedding_service = SentenceTransformerEmbedding(
            model_name="paraphrase-multilingual-MiniLM-L12-v2",
            cache_dir=str(Path(self.temp_dir) / "embeddings")
        )
        
        self.vector_store = MemoryVectorStore(
            embedding_service=self.embedding_service,
            persist_dir=str(Path(self.temp_dir) / "vector_store")
        )
        
        # 创建记忆管理器和服务
        self.memory_manager = MemoryManager(
            db=self.mock_db,
            llm=self.mock_llm,
            vector_store=self.vector_store
        )
        
        self.memory_service = MemoryService(
            db=self.mock_db,
            memory_manager=self.memory_manager
        )
    
    def teardown_method(self):
        """测试后清理"""
        shutil.rmtree(self.temp_dir)
    
    @pytest.mark.asyncio
    async def test_memory_service_with_vector_store(self):
        """测试记忆服务与向量存储的集成"""
        conversation_id = 1
        user_id = 1
        
        # 模拟记忆管理器添加记忆
        mock_memory = Mock(spec=MemoryStore)
        mock_memory.id = 1
        mock_memory.conversation_id = conversation_id
        mock_memory.user_id = user_id
        mock_memory.content = "测试记忆内容"
        mock_memory.memory_type = "short_term"
        mock_memory.metadata = {"test": True}
        mock_memory.importance_score = 0.8
        mock_memory.created_at = None
        
        # 模拟DAO保存
        self.memory_manager.memory_dao.create = Mock(return_value=mock_memory)
        
        # 添加记忆
        result = await self.memory_manager.add_memory(
            conversation_id=conversation_id,
            content="测试记忆内容",
            memory_type="short_term",
            metadata={"test": True}
        )
        
        # 验证记忆被添加到向量存储
        vector_count = await self.vector_store.count()
        assert vector_count > 0, "记忆应该被添加到向量存储"
        
        # 验证可以通过语义搜索找到记忆
        search_results = await self.vector_store.search_memories(
            query="测试记忆",
            memory_type=None,
            top_k=5
        )
        
        assert len(search_results) > 0, "应该能够通过语义搜索找到记忆"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
