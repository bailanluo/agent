"""
记忆系统单元测试

测试记忆分类、重要性评分、记忆压缩和遗忘机制
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import Mock, AsyncMock, patch

from app.core.memory.memory_classifier import MemoryClassifier
from app.core.memory.importance_scorer import ImportanceScorer
from app.core.memory.memory_compressor import MemoryCompressor
from app.core.memory.forgetting_mechanism import ForgettingMechanism
from app.models.memory import MemoryStore


class TestMemoryClassifier:
    """测试记忆分类器"""
    
    @pytest.fixture
    def mock_llm(self):
        """模拟LLM"""
        llm = Mock()
        llm.achat = AsyncMock()
        return llm
    
    @pytest.fixture
    def classifier(self, mock_llm):
        """创建分类器实例"""
        return MemoryClassifier(mock_llm)
    
    @pytest.mark.asyncio
    async def test_classify_memory_short_term(self, classifier, mock_llm):
        """测试短期记忆分类"""
        mock_llm.achat.return_value = "short_term"
        
        result = await classifier.classify_memory("这是当前对话的上下文信息")
        
        assert result == "short_term"
        mock_llm.achat.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_classify_memory_long_term(self, classifier, mock_llm):
        """测试长期记忆分类"""
        mock_llm.achat.return_value = "long_term"
        
        result = await classifier.classify_memory("用户喜欢喝咖啡，不喜欢喝茶")
        
        assert result == "long_term"
    
    @pytest.mark.asyncio
    async def test_classify_memory_episodic(self, classifier, mock_llm):
        """测试情景记忆分类"""
        mock_llm.achat.return_value = "episodic"
        
        result = await classifier.classify_memory("用户今天完成了项目报告")
        
        assert result == "episodic"
    
    @pytest.mark.asyncio
    async def test_classify_memory_semantic(self, classifier, mock_llm):
        """测试语义记忆分类"""
        mock_llm.achat.return_value = "semantic"
        
        result = await classifier.classify_memory("Python是一种编程语言")
        
        assert result == "semantic"
    
    @pytest.mark.asyncio
    async def test_batch_classify(self, classifier, mock_llm):
        """测试批量分类"""
        mock_llm.achat.return_value = '["short_term", "long_term", "episodic"]'
        
        contents = [
            "当前对话上下文",
            "用户偏好信息",
            "今天发生的事件"
        ]
        
        results = await classifier.batch_classify(contents)
        
        assert len(results) == 3
        assert results == ["short_term", "long_term", "episodic"]
    
    @pytest.mark.asyncio
    async def test_classify_memory_fallback(self, classifier, mock_llm):
        """测试分类失败时的降级处理"""
        mock_llm.achat.side_effect = Exception("LLM调用失败")
        
        result = await classifier.classify_memory("测试内容")
        
        # 应该降级到规则分类
        assert result in ["short_term", "long_term", "episodic", "semantic"]
    
    def test_rule_based_classification(self, classifier):
        """测试基于规则的分类"""
        # 测试用户偏好
        result = classifier._rule_based_classification("用户喜欢咖啡")
        assert result == "long_term"
        
        # 测试事件
        result = classifier._rule_based_classification("用户今天完成了任务")
        assert result == "episodic"
        
        # 测试概念
        result = classifier._rule_based_classification("Python的定义")
        assert result == "semantic"
        
        # 测试默认
        result = classifier._rule_based_classification("普通对话内容")
        assert result == "short_term"


class TestImportanceScorer:
    """测试重要性评分器"""
    
    @pytest.fixture
    def mock_llm(self):
        """模拟LLM"""
        llm = Mock()
        llm.achat = AsyncMock()
        return llm
    
    @pytest.fixture
    def scorer(self, mock_llm):
        """创建评分器实例"""
        return ImportanceScorer(mock_llm)
    
    @pytest.fixture
    def sample_memory(self):
        """创建示例记忆"""
        return MemoryStore(
            id=1,
            conversation_id=1,
            content="这是一个重要的记忆内容",
            memory_type="long_term",
            importance_score=0.8,
            created_at=datetime.utcnow()
        )
    
    @pytest.mark.asyncio
    async def test_score_memory(self, scorer, sample_memory, mock_llm):
        """测试记忆评分"""
        # 模拟各个维度的评分
        mock_llm.achat.side_effect = ["0.8", "0.6", "0.7"]
        
        result = await scorer.score_memory(sample_memory)
        
        assert 0.0 <= result <= 1.0
        assert mock_llm.achat.call_count == 3  # 新颖性、情感、相关性
    
    def test_calculate_decay_score(self, scorer):
        """测试衰减分数计算"""
        original_score = 0.8
        created_at = datetime.utcnow() - timedelta(days=7)
        access_count = 5
        
        result = scorer.calculate_decay_score(original_score, created_at, access_count)
        
        assert 0.0 <= result <= 1.0
        assert result <= original_score  # 衰减后应该小于等于原始分数
    
    def test_calculate_frequency_score(self, scorer, sample_memory):
        """测试访问频率评分"""
        # 测试不同访问次数
        sample_memory.memory_metadata = {"access_count": 0}
        score1 = scorer._calculate_frequency_score(sample_memory)
        assert score1 == 0.1
        
        sample_memory.memory_metadata = {"access_count": 5}
        score2 = scorer._calculate_frequency_score(sample_memory)
        assert score2 > score1
        
        sample_memory.memory_metadata = {"access_count": 20}
        score3 = scorer._calculate_frequency_score(sample_memory)
        assert score3 > score2
    
    def test_calculate_recency_score(self, scorer, sample_memory):
        """测试时间因素评分"""
        # 测试不同时间间隔
        now = datetime.utcnow()
        
        # 1小时内
        sample_memory.created_at = now - timedelta(hours=0.5)
        score1 = scorer._calculate_recency_score(sample_memory)
        assert score1 == 1.0
        
        # 1周内
        sample_memory.created_at = now - timedelta(days=3)
        score2 = scorer._calculate_recency_score(sample_memory)
        assert score2 == 0.7
        
        # 1月内
        sample_memory.created_at = now - timedelta(days=15)
        score3 = scorer._calculate_recency_score(sample_memory)
        assert score3 == 0.5


class TestMemoryCompressor:
    """测试记忆压缩器"""
    
    @pytest.fixture
    def mock_llm(self):
        """模拟LLM"""
        llm = Mock()
        llm.achat = AsyncMock()
        return llm
    
    @pytest.fixture
    def compressor(self, mock_llm):
        """创建压缩器实例"""
        return MemoryCompressor(mock_llm)
    
    @pytest.fixture
    def sample_memories(self):
        """创建示例记忆列表"""
        return [
            MemoryStore(
                id=1,
                conversation_id=1,
                content="第一条记忆内容",
                memory_type="short_term",
                importance_score=0.6,
                created_at=datetime.utcnow()
            ),
            MemoryStore(
                id=2,
                conversation_id=1,
                content="第二条记忆内容",
                memory_type="short_term",
                importance_score=0.7,
                created_at=datetime.utcnow()
            ),
            MemoryStore(
                id=3,
                conversation_id=1,
                content="第三条记忆内容",
                memory_type="short_term",
                importance_score=0.8,
                created_at=datetime.utcnow()
            )
        ]
    
    @pytest.mark.asyncio
    async def test_compress_memories(self, compressor, sample_memories, mock_llm):
        """测试记忆压缩"""
        mock_llm.achat.return_value = "压缩后的记忆内容摘要"
        
        result = await compressor.compress_memories(sample_memories)
        
        assert result is not None
        assert result.content == "压缩后的记忆内容摘要"
        assert result.memory_type == "long_term"
        assert result.memory_metadata["compressed"] is True
        assert result.memory_metadata["original_count"] == 3
    
    @pytest.mark.asyncio
    async def test_compress_single_memory(self, compressor, sample_memories, mock_llm):
        """测试压缩单个记忆"""
        single_memory = [sample_memories[0]]
        
        result = await compressor.compress_memories(single_memory)
        
        # 单个记忆应该直接返回
        assert result == single_memory[0]
    
    @pytest.mark.asyncio
    async def test_extract_key_information(self, compressor, mock_llm):
        """测试关键信息提取"""
        mock_llm.achat.return_value = '{"summary": "摘要", "key_points": ["要点1", "要点2"]}'
        
        result = await compressor.extract_key_information("测试内容")
        
        assert isinstance(result, dict)
        assert "summary" in result
        assert "key_points" in result
    
    @pytest.mark.asyncio
    async def test_compress_memories_fallback(self, compressor, sample_memories, mock_llm):
        """测试压缩失败时的降级处理"""
        mock_llm.achat.side_effect = Exception("LLM调用失败")
        
        result = await compressor.compress_memories(sample_memories)
        
        # 应该降级到简单合并
        assert result is not None
        assert result.memory_metadata["compressed"] is True


class TestForgettingMechanism:
    """测试遗忘机制"""
    
    @pytest.fixture
    def forgetting_mechanism(self):
        """创建遗忘机制实例"""
        return ForgettingMechanism()
    
    @pytest.fixture
    def sample_memories(self):
        """创建示例记忆列表"""
        now = datetime.utcnow()
        return [
            MemoryStore(
                id=1,
                conversation_id=1,
                content="新记忆",
                memory_type="short_term",
                importance_score=0.3,
                created_at=now - timedelta(hours=1)
            ),
            MemoryStore(
                id=2,
                conversation_id=1,
                content="重要记忆",
                memory_type="long_term",
                importance_score=0.9,
                created_at=now - timedelta(days=7)
            ),
            MemoryStore(
                id=3,
                conversation_id=1,
                content="旧记忆",
                memory_type="short_term",
                importance_score=0.2,
                created_at=now - timedelta(days=30)
            )
        ]
    
    def test_calculate_retention_score(self, forgetting_mechanism, sample_memories):
        """测试保留分数计算"""
        current_time = datetime.utcnow()
        
        for memory in sample_memories:
            score = forgetting_mechanism.calculate_retention_score(memory, current_time)
            assert 0.0 <= score <= 1.0
    
    @pytest.mark.asyncio
    async def test_apply_forgetting(self, forgetting_mechanism, sample_memories):
        """测试应用遗忘机制"""
        result = await forgetting_mechanism.apply_forgetting(sample_memories, threshold=0.3)
        
        assert "total_memories" in result
        assert "forgotten_count" in result
        assert "retained_count" in result
        assert result["total_memories"] == 3
        assert result["forgotten_count"] + result["retained_count"] == 3
    
    def test_should_forget(self, forgetting_mechanism, sample_memories):
        """测试遗忘判断"""
        # 测试低重要性记忆
        low_importance_memory = sample_memories[0]
        should_forget = forgetting_mechanism.should_forget(
            low_importance_memory, 0.2, threshold=0.3
        )
        assert should_forget is True
        
        # 测试高重要性记忆
        high_importance_memory = sample_memories[1]
        should_forget = forgetting_mechanism.should_forget(
            high_importance_memory, 0.8, threshold=0.3
        )
        assert should_forget is False
    
    def test_update_access_info(self, forgetting_mechanism, sample_memories):
        """测试更新访问信息"""
        memory = sample_memories[0]
        original_importance = memory.importance_score
        
        updated_memory = forgetting_mechanism.update_access_info(memory)
        
        assert updated_memory.memory_metadata["access_count"] == 1
        assert updated_memory.memory_metadata["last_access_time"] is not None
        assert updated_memory.importance_score >= original_importance
    
    def test_get_memory_priority(self, forgetting_mechanism, sample_memories):
        """测试记忆优先级计算"""
        for memory in sample_memories:
            priority = forgetting_mechanism.get_memory_priority(memory)
            assert 0.0 <= priority <= 1.0
    
    def test_get_forgetting_schedule(self, forgetting_mechanism, sample_memories):
        """测试遗忘时间表"""
        schedule = forgetting_mechanism.get_forgetting_schedule(sample_memories, days_ahead=30)
        
        assert isinstance(schedule, list)
        for item in schedule:
            assert len(item) == 3  # (memory, forget_time, retention_score)
            assert isinstance(item[0], MemoryStore)
            assert isinstance(item[1], datetime)
            assert isinstance(item[2], float)


if __name__ == "__main__":
    pytest.main([__file__])
