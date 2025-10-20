"""
DAO 单元测试
测试数据访问对象的功能
"""

import pytest
from datetime import datetime, timedelta

from app.dao.task_dao import TaskDAO
from app.dao.memory_dao import MemoryDAO
from app.dao.knowledge_dao import KnowledgeDAO


class TestTaskDAO:
    """任务 DAO 测试"""
    
    def test_create_task(self, test_db, test_conversation):
        """测试创建任务"""
        dao = TaskDAO(test_db)
        
        task = dao.create_task(
            conversation_id=test_conversation.id,
            task_type="plan",
            description="Test task creation",
            priority=3,
            dependencies=[1, 2],
            metadata={"param1": "value1"}
        )
        
        assert task.id is not None
        assert task.conversation_id == test_conversation.id
        assert task.task_type == "plan"
        assert task.description == "Test task creation"
        assert task.priority == 3
        assert task.dependencies == [1, 2]
        assert task.metadata == {"param1": "value1"}
        assert task.status == "pending"
    
    def test_get_task_by_id(self, test_db, test_task):
        """测试根据ID获取任务"""
        dao = TaskDAO(test_db)
        
        # 获取存在的任务
        found_task = dao.get_task_by_id(test_task.id)
        assert found_task is not None
        assert found_task.id == test_task.id
        assert found_task.description == test_task.description
        
        # 获取不存在的任务
        not_found = dao.get_task_by_id(99999)
        assert not_found is None
    
    def test_get_tasks_by_conversation(self, test_db, test_conversation):
        """测试获取会话任务"""
        dao = TaskDAO(test_db)
        
        # 创建多个任务
        task1 = dao.create_task(
            conversation_id=test_conversation.id,
            task_type="plan",
            description="Task 1",
            priority=1
        )
        task2 = dao.create_task(
            conversation_id=test_conversation.id,
            task_type="execute",
            description="Task 2",
            priority=2
        )
        
        # 获取所有任务
        tasks = dao.get_tasks_by_conversation(test_conversation.id)
        assert len(tasks) >= 2
        
        # 按类型过滤
        plan_tasks = dao.get_tasks_by_conversation(test_conversation.id, task_type="plan")
        assert len(plan_tasks) >= 1
        assert all(task.task_type == "plan" for task in plan_tasks)
        
        # 按状态过滤
        pending_tasks = dao.get_tasks_by_conversation(test_conversation.id, status="pending")
        assert len(pending_tasks) >= 2
        assert all(task.status == "pending" for task in pending_tasks)
    
    def test_update_task_status(self, test_db, test_task):
        """测试更新任务状态"""
        dao = TaskDAO(test_db)
        
        # 更新为运行状态
        success = dao.update_task_status(test_task.id, "running")
        assert success
        
        # 验证状态更新
        updated_task = dao.get_task_by_id(test_task.id)
        assert updated_task.status == "running"
        assert updated_task.started_at is not None
        
        # 更新为完成状态
        success = dao.update_task_status(test_task.id, "completed", result="Task completed")
        assert success
        
        # 验证完成状态
        completed_task = dao.get_task_by_id(test_task.id)
        assert completed_task.status == "completed"
        assert completed_task.result == "Task completed"
        assert completed_task.completed_at is not None
        
        # 更新为失败状态
        success = dao.update_task_status(test_task.id, "failed", error_message="Task failed")
        assert success
        
        # 验证失败状态
        failed_task = dao.get_task_by_id(test_task.id)
        assert failed_task.status == "failed"
        assert failed_task.error_message == "Task failed"
        assert failed_task.retry_count == 1
    
    def test_get_pending_tasks(self, test_db, test_conversation):
        """测试获取待执行任务"""
        dao = TaskDAO(test_db)
        
        # 创建待执行任务
        pending_task = dao.create_task(
            conversation_id=test_conversation.id,
            task_type="plan",
            description="Pending task"
        )
        
        # 创建已完成任务
        completed_task = dao.create_task(
            conversation_id=test_conversation.id,
            task_type="execute",
            description="Completed task"
        )
        dao.update_task_status(completed_task.id, "completed")
        
        # 获取待执行任务
        pending_tasks = dao.get_pending_tasks(test_conversation.id)
        assert len(pending_tasks) >= 1
        assert all(task.status == "pending" for task in pending_tasks)
    
    def test_task_statistics(self, test_db, test_conversation):
        """测试任务统计"""
        dao = TaskDAO(test_db)
        
        # 创建不同状态的任务
        dao.create_task(test_conversation.id, "plan", "Task 1")
        dao.create_task(test_conversation.id, "execute", "Task 2")
        dao.create_task(test_conversation.id, "reflect", "Task 3")
        
        # 更新一些任务状态
        tasks = dao.get_tasks_by_conversation(test_conversation.id)
        if len(tasks) >= 2:
            dao.update_task_status(tasks[0].id, "completed")
            dao.update_task_status(tasks[1].id, "failed")
        
        # 获取统计信息
        stats = dao.get_task_statistics(test_conversation.id)
        
        assert "total" in stats
        assert "pending" in stats
        assert "running" in stats
        assert "completed" in stats
        assert "failed" in stats
        assert "cancelled" in stats
        assert stats["total"] >= 3


class TestMemoryDAO:
    """记忆 DAO 测试"""
    
    def test_create_memory(self, test_db, test_conversation):
        """测试创建记忆"""
        dao = MemoryDAO(test_db)
        
        memory = dao.create_memory(
            conversation_id=test_conversation.id,
            memory_type="short_term",
            content="Test memory content",
            importance_score=0.7,
            metadata={"source": "user_input"}
        )
        
        assert memory.id is not None
        assert memory.conversation_id == test_conversation.id
        assert memory.memory_type == "short_term"
        assert memory.content == "Test memory content"
        assert memory.importance_score == 0.7
        assert memory.metadata == {"source": "user_input"}
        assert memory.access_count == 0
    
    def test_get_memory_by_id(self, test_db, test_memory):
        """测试根据ID获取记忆"""
        dao = MemoryDAO(test_db)
        
        # 获取存在的记忆
        found_memory = dao.get_memory_by_id(test_memory.id)
        assert found_memory is not None
        assert found_memory.id == test_memory.id
        assert found_memory.content == test_memory.content
        
        # 获取不存在的记忆
        not_found = dao.get_memory_by_id(99999)
        assert not_found is None
    
    def test_get_memories_by_conversation(self, test_db, test_conversation):
        """测试获取会话记忆"""
        dao = MemoryDAO(test_db)
        
        # 创建不同类型的记忆
        short_memory = dao.create_memory(
            conversation_id=test_conversation.id,
            memory_type="short_term",
            content="Short term memory"
        )
        long_memory = dao.create_memory(
            conversation_id=test_conversation.id,
            memory_type="long_term",
            content="Long term memory"
        )
        
        # 获取所有记忆
        memories = dao.get_memories_by_conversation(test_conversation.id)
        assert len(memories) >= 2
        
        # 按类型过滤
        short_memories = dao.get_memories_by_conversation(
            test_conversation.id, memory_type="short_term"
        )
        assert len(short_memories) >= 1
        assert all(memory.memory_type == "short_term" for memory in short_memories)
    
    def test_mark_memory_accessed(self, test_db, test_memory):
        """测试标记记忆访问"""
        dao = MemoryDAO(test_db)
        
        initial_count = test_memory.access_count
        
        # 标记访问
        success = dao.mark_memory_accessed(test_memory.id)
        assert success
        
        # 验证访问次数增加
        updated_memory = dao.get_memory_by_id(test_memory.id)
        assert updated_memory.access_count == initial_count + 1
        assert updated_memory.last_accessed_at is not None
    
    def test_update_importance_score(self, test_db, test_memory):
        """测试更新重要性评分"""
        dao = MemoryDAO(test_db)
        
        # 更新重要性评分
        success = dao.update_importance_score(test_memory.id, 0.9)
        assert success
        
        # 验证评分更新
        updated_memory = dao.get_memory_by_id(test_memory.id)
        assert updated_memory.importance_score == 0.9
        
        # 测试无效评分
        with pytest.raises(ValueError):
            dao.update_importance_score(test_memory.id, 1.5)
    
    def test_get_important_memories(self, test_db, test_conversation):
        """测试获取重要记忆"""
        dao = MemoryDAO(test_db)
        
        # 创建不同重要性的记忆
        important_memory = dao.create_memory(
            conversation_id=test_conversation.id,
            memory_type="long_term",
            content="Important memory",
            importance_score=0.8
        )
        normal_memory = dao.create_memory(
            conversation_id=test_conversation.id,
            memory_type="short_term",
            content="Normal memory",
            importance_score=0.3
        )
        
        # 获取重要记忆
        important_memories = dao.get_important_memories(
            test_conversation.id, min_importance=0.5
        )
        assert len(important_memories) >= 1
        assert all(memory.importance_score >= 0.5 for memory in important_memories)
    
    def test_memory_statistics(self, test_db, test_conversation):
        """测试记忆统计"""
        dao = MemoryDAO(test_db)
        
        # 创建不同类型的记忆
        dao.create_memory(test_conversation.id, "short_term", "Memory 1", 0.3)
        dao.create_memory(test_conversation.id, "long_term", "Memory 2", 0.7)
        dao.create_memory(test_conversation.id, "episodic", "Memory 3", 0.5)
        
        # 获取统计信息
        stats = dao.get_memory_statistics(test_conversation.id)
        
        assert "total" in stats
        assert "by_type" in stats
        assert "by_importance" in stats
        assert "expired" in stats
        assert "total_access_count" in stats
        assert "avg_importance" in stats
        assert stats["total"] >= 3


class TestKnowledgeDAO:
    """知识图谱 DAO 测试"""
    
    def test_create_entity(self, test_db, test_user):
        """测试创建知识实体"""
        dao = KnowledgeDAO(test_db)
        
        entity = dao.create_entity(
            user_id=test_user.id,
            entity_type="person",
            entity_name="John Doe",
            properties={"age": 30, "city": "Beijing"}
        )
        
        assert entity.id is not None
        assert entity.user_id == test_user.id
        assert entity.entity_type == "person"
        assert entity.entity_name == "John Doe"
        assert entity.properties == {"age": 30, "city": "Beijing"}
    
    def test_get_entity_by_id(self, test_db, test_knowledge_entity):
        """测试根据ID获取实体"""
        dao = KnowledgeDAO(test_db)
        
        # 获取存在的实体
        found_entity = dao.get_entity_by_id(test_knowledge_entity.id)
        assert found_entity is not None
        assert found_entity.id == test_knowledge_entity.id
        assert found_entity.entity_name == test_knowledge_entity.entity_name
        
        # 获取不存在的实体
        not_found = dao.get_entity_by_id(99999)
        assert not_found is None
    
    def test_get_entities_by_user(self, test_db, test_user):
        """测试获取用户实体"""
        dao = KnowledgeDAO(test_db)
        
        # 创建不同类型的实体
        person = dao.create_entity(test_user.id, "person", "John Doe")
        product = dao.create_entity(test_user.id, "product", "iPhone")
        
        # 获取所有实体
        entities = dao.get_entities_by_user(test_user.id)
        assert len(entities) >= 2
        
        # 按类型过滤
        person_entities = dao.get_entities_by_user(test_user.id, entity_type="person")
        assert len(person_entities) >= 1
        assert all(entity.entity_type == "person" for entity in person_entities)
    
    def test_search_entities(self, test_db, test_user):
        """测试搜索实体"""
        dao = KnowledgeDAO(test_db)
        
        # 创建实体
        entity1 = dao.create_entity(test_user.id, "person", "John Doe")
        entity2 = dao.create_entity(test_user.id, "person", "Jane Smith")
        entity3 = dao.create_entity(test_user.id, "product", "iPhone")
        
        # 搜索包含 "John" 的实体
        results = dao.search_entities(test_user.id, "John")
        assert len(results) >= 1
        assert any("John" in entity.entity_name for entity in results)
        
        # 按类型搜索
        person_results = dao.search_entities(test_user.id, "John", entity_type="person")
        assert len(person_results) >= 1
        assert all(entity.entity_type == "person" for entity in person_results)
    
    def test_create_relation(self, test_db, test_knowledge_entity):
        """测试创建知识关系"""
        dao = KnowledgeDAO(test_db)
        
        # 创建另一个实体
        entity2 = dao.create_entity(
            test_knowledge_entity.user_id,
            "product",
            "iPhone"
        )
        
        # 创建关系
        relation = dao.create_relation(
            from_entity_id=test_knowledge_entity.id,
            to_entity_id=entity2.id,
            relation_type="owns",
            weight=0.8,
            properties={"since": "2023-01-01"}
        )
        
        assert relation.id is not None
        assert relation.from_entity_id == test_knowledge_entity.id
        assert relation.to_entity_id == entity2.id
        assert relation.relation_type == "owns"
        assert relation.weight == 0.8
        assert relation.properties == {"since": "2023-01-01"}
    
    def test_get_relations_by_entity(self, test_db, test_knowledge_relation):
        """测试获取实体关系"""
        dao = KnowledgeDAO(test_db)
        
        # 获取关系
        relations = dao.get_relations_by_entity(test_knowledge_relation.from_entity_id)
        assert len(relations) >= 1
        assert any(rel.id == test_knowledge_relation.id for rel in relations)
    
    def test_get_related_entities(self, test_db, test_knowledge_relation):
        """测试获取相关实体"""
        dao = KnowledgeDAO(test_db)
        
        # 获取相关实体
        related_entities = dao.get_related_entities(test_knowledge_relation.from_entity_id)
        assert len(related_entities) >= 1
        
        # 按关系类型过滤
        owned_entities = dao.get_related_entities(
            test_knowledge_relation.from_entity_id,
            relation_type="owns"
        )
        assert len(owned_entities) >= 1
    
    def test_knowledge_statistics(self, test_db, test_user):
        """测试知识图谱统计"""
        dao = KnowledgeDAO(test_db)
        
        # 创建实体和关系
        entity1 = dao.create_entity(test_user.id, "person", "John Doe")
        entity2 = dao.create_entity(test_user.id, "product", "iPhone")
        relation = dao.create_relation(entity1.id, entity2.id, "owns", 0.8)
        
        # 获取统计信息
        stats = dao.get_knowledge_statistics(test_user.id)
        
        assert "total_entities" in stats
        assert "total_relations" in stats
        assert "entities_by_type" in stats
        assert "relations_by_type" in stats
        assert "avg_relation_weight" in stats
        assert stats["total_entities"] >= 2
        assert stats["total_relations"] >= 1
