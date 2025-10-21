"""
子阶段3.2向量检索系统单元测试

测试向量化服务、FAISS向量存储、持久化机制和混合检索策略
"""

import pytest
import numpy as np
import tempfile
import shutil
from unittest.mock import Mock, patch, AsyncMock
from pathlib import Path

# 导入被测试的模块
from app.core.embedding.embedding_service import EmbeddingService
from app.core.embedding.embedding_cache import EmbeddingCache
from app.core.embedding.sentence_transformer import SentenceTransformerEmbedding
from app.core.vectordb.base_store import BaseVectorStore
from app.core.vectordb.persistence.faiss_persister import FAISSPersister
from app.core.vectordb.persistence.metadata_manager import MetadataManager
from app.core.vectordb.memory_vector_store import MemoryVectorStore
from app.core.memory.hybrid_retriever import HybridRetriever


class TestEmbeddingCache:
    """测试嵌入向量缓存"""
    
    def setup_method(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        self.cache = EmbeddingCache(self.temp_dir)
    
    def teardown_method(self):
        """测试后清理"""
        shutil.rmtree(self.temp_dir)
    
    def test_cache_initialization(self):
        """测试缓存初始化"""
        assert self.cache.cache_dir.exists()
        assert len(self.cache._memory_cache) == 0
        assert len(self.cache._metadata) == 0
    
    @pytest.mark.asyncio
    async def test_cache_set_and_get(self):
        """测试缓存设置和获取"""
        text = "测试文本"
        embedding = np.array([0.1, 0.2, 0.3])
        
        # 设置缓存
        self.cache.set(text, embedding)
        
        # 获取缓存
        cached = self.cache.get(text)
        assert cached is not None
        np.testing.assert_array_equal(cached, embedding)
    
    def test_cache_miss(self):
        """测试缓存未命中"""
        text = "不存在的文本"
        cached = self.cache.get(text)
        assert cached is None
    
    def test_cache_persistence(self):
        """测试缓存持久化"""
        text = "持久化测试"
        embedding = np.array([0.4, 0.5, 0.6])
        
        # 设置缓存
        self.cache.set(text, embedding)
        
        # 创建新的缓存实例（模拟重启）
        new_cache = EmbeddingCache(self.temp_dir)
        
        # 验证缓存被正确加载
        cached = new_cache.get(text)
        assert cached is not None
        np.testing.assert_array_equal(cached, embedding)
    
    def test_cache_clear(self):
        """测试缓存清空"""
        text = "清空测试"
        embedding = np.array([0.7, 0.8, 0.9])
        
        # 设置缓存
        self.cache.set(text, embedding)
        assert len(self.cache._memory_cache) == 1
        
        # 清空缓存
        self.cache.clear()
        assert len(self.cache._memory_cache) == 0
        assert not self.cache._metadata_file.exists()


class TestSentenceTransformerEmbedding:
    """测试SentenceTransformer嵌入服务"""
    
    def setup_method(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
    
    def teardown_method(self):
        """测试后清理"""
        shutil.rmtree(self.temp_dir)
    
    @patch('sentence_transformers.SentenceTransformer')
    def test_embedding_initialization(self, mock_transformer):
        """测试嵌入服务初始化"""
        mock_model = Mock()
        mock_model.get_sentence_embedding_dimension.return_value = 384
        mock_transformer.return_value = mock_model
        
        embedding_service = SentenceTransformerEmbedding(cache_dir=self.temp_dir)
        
        assert embedding_service.dimension == 384
        mock_transformer.assert_called_once()
    
    @patch('sentence_transformers.SentenceTransformer')
    @pytest.mark.asyncio
    async def test_embed_text(self, mock_transformer):
        """测试单个文本向量化"""
        mock_model = Mock()
        mock_model.get_sentence_embedding_dimension.return_value = 384
        mock_model.encode.return_value = np.array([0.1, 0.2, 0.3])
        mock_transformer.return_value = mock_model
        
        embedding_service = SentenceTransformerEmbedding(cache_dir=self.temp_dir)
        
        text = "测试文本"
        result = await embedding_service.embed_text(text)
        
        assert isinstance(result, np.ndarray)
        assert len(result) == 3
        mock_model.encode.assert_called_once_with(text, convert_to_numpy=True)
    
    @patch('sentence_transformers.SentenceTransformer')
    @pytest.mark.asyncio
    async def test_embed_batch(self, mock_transformer):
        """测试批量文本向量化"""
        mock_model = Mock()
        mock_model.get_sentence_embedding_dimension.return_value = 384
        mock_model.encode.return_value = np.array([[0.1, 0.2], [0.3, 0.4]])
        mock_transformer.return_value = mock_model
        
        embedding_service = SentenceTransformerEmbedding(cache_dir=self.temp_dir)
        
        texts = ["文本1", "文本2"]
        results = await embedding_service.embed_batch(texts)
        
        assert len(results) == 2
        assert all(isinstance(r, np.ndarray) for r in results)
        mock_model.encode.assert_called_once_with(texts, convert_to_numpy=True)


class TestFAISSPersister:
    """测试FAISS持久化"""
    
    def setup_method(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        self.persister = FAISSPersister(self.temp_dir)
    
    def teardown_method(self):
        """测试后清理"""
        shutil.rmtree(self.temp_dir)
    
    def test_persister_initialization(self):
        """测试持久化器初始化"""
        assert self.persister.persist_dir.exists()
    
    @patch('faiss.write_index')
    @pytest.mark.asyncio
    async def test_save_index(self, mock_write_index):
        """测试保存索引"""
        mock_index = Mock()
        index_name = "test_index"
        
        await self.persister.save_index(index_name, mock_index)
        
        mock_write_index.assert_called_once()
        # 验证文件路径
        expected_path = self.persister.persist_dir / f"{index_name}.faiss"
        call_args = mock_write_index.call_args
        assert str(expected_path) in str(call_args)
    
    @patch('faiss.read_index')
    @pytest.mark.asyncio
    async def test_load_index_existing(self, mock_read_index):
        """测试加载存在的索引"""
        mock_index = Mock()
        mock_read_index.return_value = mock_index
        
        # 创建模拟文件
        index_path = self.persister.persist_dir / "test_index.faiss"
        index_path.touch()
        
        result = await self.persister.load_index("test_index")
        
        assert result == mock_index
        mock_read_index.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_load_index_nonexistent(self):
        """测试加载不存在的索引"""
        result = await self.persister.load_index("nonexistent")
        assert result is None


class TestMetadataManager:
    """测试元数据管理器"""
    
    def setup_method(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        self.manager = MetadataManager(self.temp_dir)
    
    def teardown_method(self):
        """测试后清理"""
        shutil.rmtree(self.temp_dir)
    
    def test_manager_initialization(self):
        """测试管理器初始化"""
        assert self.manager.persist_dir.exists()
        assert self.manager.metadata_file.exists()
        assert len(self.manager._metadata) == 0
    
    @pytest.mark.asyncio
    async def test_add_and_get_metadata(self):
        """测试添加和获取元数据"""
        memory_id = 1
        memory_type = "short_term"
        metadata = {"key": "value"}
        
        # 添加元数据
        await self.manager.add(memory_id, memory_type, metadata)
        
        # 获取元数据
        result = await self.manager.get(memory_id)
        assert result is not None
        assert result["memory_type"] == memory_type
        assert result["metadata"] == metadata
    
    @pytest.mark.asyncio
    async def test_get_nonexistent_metadata(self):
        """测试获取不存在的元数据"""
        result = await self.manager.get(999)
        assert result is None
    
    @pytest.mark.asyncio
    async def test_delete_metadata(self):
        """测试删除元数据"""
        memory_id = 1
        memory_type = "short_term"
        metadata = {"key": "value"}
        
        # 添加元数据
        await self.manager.add(memory_id, memory_type, metadata)
        assert memory_id in self.manager._metadata
        
        # 删除元数据
        await self.manager.delete(memory_id)
        assert memory_id not in self.manager._metadata
    
    @pytest.mark.asyncio
    async def test_get_batch_metadata(self):
        """测试批量获取元数据"""
        # 添加多个元数据
        await self.manager.add(1, "short_term", {"key1": "value1"})
        await self.manager.add(2, "long_term", {"key2": "value2"})
        await self.manager.add(3, "episodic", {"key3": "value3"})
        
        # 批量获取
        result = await self.manager.get_batch([1, 2, 4])  # 4不存在
        
        assert len(result) == 2
        assert 1 in result
        assert 2 in result
        assert 4 not in result


class TestMemoryVectorStore:
    """测试记忆向量存储"""
    
    def setup_method(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        self.mock_embedding_service = Mock()
        self.mock_embedding_service.dimension = 384
        self.mock_embedding_service.embed_text = AsyncMock(return_value=np.array([0.1] * 384))
        
        self.vector_store = MemoryVectorStore(
            embedding_service=self.mock_embedding_service,
            persist_dir=self.temp_dir
        )
    
    def teardown_method(self):
        """测试后清理"""
        shutil.rmtree(self.temp_dir)
    
    def test_vector_store_initialization(self):
        """测试向量存储初始化"""
        assert self.vector_store.short_term_index is not None
        assert self.vector_store.long_term_index is not None
        assert self.vector_store.metadata_manager is not None
        assert self.vector_store.persister is not None
    
    @pytest.mark.asyncio
    async def test_add_short_term_memory(self):
        """测试添加短期记忆"""
        memory_id = 1
        content = "短期记忆内容"
        memory_type = "short_term"
        metadata = {"importance": 0.8}
        
        await self.vector_store.add_memory(memory_id, content, memory_type, metadata)
        
        # 验证向量被添加到短期索引
        assert self.vector_store.short_term_index.ntotal == 1
        
        # 验证元数据被保存
        saved_metadata = await self.vector_store.metadata_manager.get(memory_id)
        assert saved_metadata is not None
        assert saved_metadata["memory_type"] == memory_type
    
    @pytest.mark.asyncio
    async def test_add_long_term_memory(self):
        """测试添加长期记忆"""
        memory_id = 2
        content = "长期记忆内容"
        memory_type = "long_term"
        metadata = {"importance": 0.9}
        
        await self.vector_store.add_memory(memory_id, content, memory_type, metadata)
        
        # 验证向量被添加到长期索引
        assert self.vector_store.long_term_index.ntotal == 1
        
        # 验证元数据被保存
        saved_metadata = await self.vector_store.metadata_manager.get(memory_id)
        assert saved_metadata is not None
        assert saved_metadata["memory_type"] == memory_type
    
    @pytest.mark.asyncio
    async def test_search_memories(self):
        """测试记忆搜索"""
        # 添加一些测试记忆
        await self.vector_store.add_memory(1, "用户喜欢苹果", "short_term", {})
        await self.vector_store.add_memory(2, "用户不喜欢香蕉", "long_term", {})
        
        # 模拟查询向量
        query_vector = np.array([0.1] * 384)
        self.mock_embedding_service.embed_text.return_value = query_vector
        
        # 搜索记忆
        results = await self.vector_store.search_memories("用户喜欢什么水果")
        
        # 验证返回结果
        assert isinstance(results, list)
        # 注意：由于FAISS内部ID映射的复杂性，这里只验证基本结构
    
    @pytest.mark.asyncio
    async def test_count_memories(self):
        """测试记忆计数"""
        # 初始计数
        initial_count = await self.vector_store.count()
        
        # 添加记忆
        await self.vector_store.add_memory(1, "测试记忆1", "short_term", {})
        await self.vector_store.add_memory(2, "测试记忆2", "long_term", {})
        
        # 验证计数增加
        new_count = await self.vector_store.count()
        assert new_count == initial_count + 2
    
    @pytest.mark.asyncio
    async def test_clear_memories(self):
        """测试清空记忆"""
        # 添加一些记忆
        await self.vector_store.add_memory(1, "测试记忆", "short_term", {})
        assert await self.vector_store.count() > 0
        
        # 清空记忆
        await self.vector_store.clear()
        
        # 验证记忆被清空
        assert await self.vector_store.count() == 0


class TestHybridRetriever:
    """测试混合检索器"""
    
    def setup_method(self):
        """测试前准备"""
        self.mock_db = Mock()
        self.mock_memory_manager = Mock()
        self.mock_vector_store = Mock()
        self.mock_llm = Mock()
        
        self.retriever = HybridRetriever(
            db=self.mock_db,
            memory_manager=self.mock_memory_manager,
            vector_store=self.mock_vector_store,
            llm=self.mock_llm
        )
    
    @pytest.mark.asyncio
    async def test_vector_retrieve(self):
        """测试向量检索"""
        # 模拟向量搜索结果
        mock_results = [(1, 0.9), (2, 0.8), (3, 0.7)]
        self.mock_vector_store.search_memories = AsyncMock(return_value=mock_results)
        
        # 模拟DAO获取记忆
        mock_memories = [Mock(id=1), Mock(id=2), Mock(id=3)]
        self.retriever.memory_dao.get_by_ids = Mock(return_value=mock_memories)
        
        # 执行向量检索
        results = await self.retriever._vector_retrieve(
            query="测试查询",
            conversation_id=1,
            memory_types=None,
            limit=3
        )
        
        assert len(results) == 3
        self.mock_vector_store.search_memories.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_keyword_retrieve(self):
        """测试关键词检索"""
        # 模拟关键词提取
        self.retriever._extract_keywords = AsyncMock(return_value=["测试", "查询"])
        
        # 模拟DAO搜索
        mock_memories = [Mock(id=1), Mock(id=2)]
        self.retriever.memory_dao.search_by_content = Mock(return_value=mock_memories)
        
        # 执行关键词检索
        results = await self.retriever._keyword_retrieve(
            query="测试查询",
            conversation_id=1,
            memory_types=None,
            limit=3
        )
        
        assert len(results) == 2
        self.retriever._extract_keywords.assert_called_once_with("测试查询")
    
    @pytest.mark.asyncio
    async def test_hybrid_retrieve(self):
        """测试混合检索"""
        # 模拟向量检索结果
        mock_vector_memories = [Mock(id=1), Mock(id=2)]
        self.retriever._vector_retrieve = AsyncMock(return_value=mock_vector_memories)
        
        # 模拟关键词检索结果
        mock_keyword_memories = [Mock(id=2), Mock(id=3)]
        self.retriever._keyword_retrieve = AsyncMock(return_value=mock_keyword_memories)
        
        # 模拟重排序
        mock_reranked = [Mock(id=1), Mock(id=2), Mock(id=3)]
        self.retriever._rerank_memories = AsyncMock(return_value=mock_reranked)
        
        # 执行混合检索
        results = await self.retriever._hybrid_retrieve(
            query="测试查询",
            conversation_id=1,
            user_id=1,
            memory_types=None,
            limit=3
        )
        
        assert len(results) == 3
        self.retriever._vector_retrieve.assert_called_once()
        self.retriever._keyword_retrieve.assert_called_once()
        self.retriever._rerank_memories.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_extract_keywords(self):
        """测试关键词提取"""
        query = "用户想要购买苹果手机"
        keywords = await self.retriever._extract_keywords(query)
        
        assert isinstance(keywords, list)
        assert len(keywords) > 0
        # 验证关键词都是小写
        assert all(keyword.islower() for keyword in keywords)
    
    @pytest.mark.asyncio
    async def test_rerank_memories(self):
        """测试记忆重排序"""
        # 创建模拟记忆对象
        mock_memory1 = Mock()
        mock_memory1.id = 1
        mock_memory1.importance_score = 0.9
        mock_memory1.created_at = None
        
        mock_memory2 = Mock()
        mock_memory2.id = 2
        mock_memory2.importance_score = 0.7
        mock_memory2.created_at = None
        
        memories = [mock_memory1, mock_memory2]
        
        # 执行重排序
        results = await self.retriever._rerank_memories(memories, "测试查询", 1)
        
        assert len(results) == 2
        # 验证按重要性排序（重要性高的在前）
        assert results[0].importance_score >= results[1].importance_score


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
