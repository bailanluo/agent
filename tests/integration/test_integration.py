"""
集成测试
测试各个模块之间的集成功能
"""

import pytest
from datetime import datetime, timedelta

from app.dao.task_dao import TaskDAO
from app.dao.memory_dao import MemoryDAO
from app.dao.knowledge_dao import KnowledgeDAO


class TestTaskMemoryIntegration:
    """任务和记忆集成测试"""
    
    def test_task_execution_with_memory(self, test_db, test_conversation):
        """测试任务执行过程中的记忆管理"""
        task_dao = TaskDAO(test_db)
        memory_dao = MemoryDAO(test_db)
        
        # 创建任务
        task = task_dao.create_task(
            conversation_id=test_conversation.id,
            task_type="plan",
            description="Plan a project",
            metadata={"project_name": "Test Project"}
        )
        
        # 创建任务相关的记忆
        planning_memory = memory_dao.create_memory(
            conversation_id=test_conversation.id,
            memory_type="episodic",
            content=f"Started planning task: {task.description}",
            importance_score=0.8,
            metadata={"task_id": task.id, "task_type": task.task_type}
        )
        
        # 更新任务状态
        task_dao.update_task_status(task.id, "running")
        
        # 创建执行过程中的记忆
        execution_memory = memory_dao.create_memory(
            conversation_id=test_conversation.id,
            memory_type="short_term",
            content="Task execution in progress",
            importance_score=0.6,
            metadata={"task_id": task.id, "status": "running"}
        )
        
        # 完成任务
        task_dao.update_task_status(task.id, "completed", result="Project planned successfully")
        
        # 创建完成记忆
        completion_memory = memory_dao.create_memory(
            conversation_id=test_conversation.id,
            memory_type="long_term",
            content="Task completed successfully",
            importance_score=0.9,
            metadata={"task_id": task.id, "result": "Project planned successfully"}
        )
        
        # 验证任务状态
        completed_task = task_dao.get_task_by_id(task.id)
        assert completed_task.status == "completed"
        assert completed_task.result == "Project planned successfully"
        
        # 验证记忆创建
        memories = memory_dao.get_memories_by_conversation(test_conversation.id)
        assert len(memories) >= 3
        
        # 验证记忆类型分布
        memory_types = [memory.memory_type for memory in memories]
        assert "episodic" in memory_types
        assert "short_term" in memory_types
        assert "long_term" in memory_types
    
    def test_task_dependency_with_memory(self, test_db, test_conversation):
        """测试任务依赖关系中的记忆管理"""
        task_dao = TaskDAO(test_db)
        memory_dao = MemoryDAO(test_db)
        
        # 创建父任务
        parent_task = task_dao.create_task(
            conversation_id=test_conversation.id,
            task_type="plan",
            description="Parent task",
            priority=1
        )
        
        # 创建子任务
        child_task = task_dao.create_task(
            conversation_id=test_conversation.id,
            task_type="execute",
            description="Child task",
            parent_task_id=parent_task.id,
            dependencies=[parent_task.id],
            priority=2
        )
        
        # 创建依赖关系记忆
        dependency_memory = memory_dao.create_memory(
            conversation_id=test_conversation.id,
            memory_type="semantic",
            content=f"Task {child_task.id} depends on task {parent_task.id}",
            importance_score=0.7,
            metadata={
                "parent_task_id": parent_task.id,
                "child_task_id": child_task.id,
                "dependency_type": "blocking"
            }
        )
        
        # 完成父任务
        task_dao.update_task_status(parent_task.id, "completed")
        
        # 验证依赖检查
        can_start = task_dao.check_dependencies_completed(child_task.id)
        assert can_start
        
        # 开始子任务
        task_dao.update_task_status(child_task.id, "running")
        
        # 验证任务状态
        parent = task_dao.get_task_by_id(parent_task.id)
        child = task_dao.get_task_by_id(child_task.id)
        
        assert parent.status == "completed"
        assert child.status == "running"
        
        # 验证记忆
        memories = memory_dao.get_memories_by_conversation(test_conversation.id)
        dependency_memories = [m for m in memories if m.metadata and "dependency_type" in m.metadata]
        assert len(dependency_memories) >= 1


class TestMemoryKnowledgeIntegration:
    """记忆和知识图谱集成测试"""
    
    def test_memory_to_knowledge_extraction(self, test_db, test_conversation, test_user):
        """测试从记忆中提取知识实体"""
        memory_dao = MemoryDAO(test_db)
        knowledge_dao = KnowledgeDAO(test_db)
        
        # 创建包含实体信息的记忆
        memory = memory_dao.create_memory(
            conversation_id=test_conversation.id,
            memory_type="episodic",
            content="User John Doe owns an iPhone 15 Pro",
            importance_score=0.8,
            metadata={"extracted_entities": ["John Doe", "iPhone 15 Pro"]}
        )
        
        # 从记忆中提取实体
        person_entity = knowledge_dao.create_entity(
            user_id=test_user.id,
            entity_type="person",
            entity_name="John Doe",
            properties={"source": "memory", "memory_id": memory.id}
        )
        
        product_entity = knowledge_dao.create_entity(
            user_id=test_user.id,
            entity_type="product",
            entity_name="iPhone 15 Pro",
            properties={"source": "memory", "memory_id": memory.id}
        )
        
        # 创建实体间的关系
        ownership_relation = knowledge_dao.create_relation(
            from_entity_id=person_entity.id,
            to_entity_id=product_entity.id,
            relation_type="owns",
            weight=0.9,
            properties={"source": "memory", "memory_id": memory.id}
        )
        
        # 验证实体创建
        entities = knowledge_dao.get_entities_by_user(test_user.id)
        assert len(entities) >= 2
        
        # 验证关系创建
        relations = knowledge_dao.get_relations_by_entity(person_entity.id)
        assert len(relations) >= 1
        assert relations[0].relation_type == "owns"
        
        # 验证记忆和知识的关联
        person_entities = [e for e in entities if e.entity_type == "person"]
        product_entities = [e for e in entities if e.entity_type == "product"]
        
        assert len(person_entities) >= 1
        assert len(product_entities) >= 1
        assert person_entities[0].entity_name == "John Doe"
        assert product_entities[0].entity_name == "iPhone 15 Pro"
    
    def test_knowledge_enhanced_memory_retrieval(self, test_db, test_conversation, test_user):
        """测试基于知识图谱的记忆检索"""
        memory_dao = MemoryDAO(test_db)
        knowledge_dao = KnowledgeDAO(test_db)
        
        # 创建知识实体
        person_entity = knowledge_dao.create_entity(
            user_id=test_user.id,
            entity_type="person",
            entity_name="Alice",
            properties={"age": 25, "city": "Shanghai"}
        )
        
        product_entity = knowledge_dao.create_entity(
            user_id=test_user.id,
            entity_type="product",
            entity_name="MacBook Pro",
            properties={"brand": "Apple", "model": "M3"}
        )
        
        # 创建关系
        knowledge_dao.create_relation(
            from_entity_id=person_entity.id,
            to_entity_id=product_entity.id,
            relation_type="owns",
            weight=0.8
        )
        
        # 创建相关记忆
        memory1 = memory_dao.create_memory(
            conversation_id=test_conversation.id,
            memory_type="episodic",
            content="Alice bought a MacBook Pro yesterday",
            importance_score=0.7,
            metadata={"entities": ["Alice", "MacBook Pro"]}
        )
        
        memory2 = memory_dao.create_memory(
            conversation_id=test_conversation.id,
            memory_type="semantic",
            content="MacBook Pro is a high-performance laptop",
            importance_score=0.6,
            metadata={"entities": ["MacBook Pro"]}
        )
        
        # 基于实体搜索记忆
        alice_memories = memory_dao.search_memories(
            "Alice", test_conversation.id
        )
        assert len(alice_memories) >= 1
        
        macbook_memories = memory_dao.search_memories(
            "MacBook Pro", test_conversation.id
        )
        assert len(macbook_memories) >= 2
        
        # 验证记忆和知识的关联
        for memory in alice_memories:
            assert "Alice" in memory.content
            assert memory.metadata and "entities" in memory.metadata


class TestFullWorkflowIntegration:
    """完整工作流集成测试"""
    
    def test_complete_agent_workflow(self, test_db, test_conversation, test_user):
        """测试完整的智能体工作流"""
        task_dao = TaskDAO(test_db)
        memory_dao = MemoryDAO(test_db)
        knowledge_dao = KnowledgeDAO(test_db)
        
        # 1. 创建规划任务
        plan_task = task_dao.create_task(
            conversation_id=test_conversation.id,
            task_type="plan",
            description="Plan a shopping trip",
            priority=1,
            metadata={"goal": "buy groceries", "budget": 100}
        )
        
        # 2. 创建规划记忆
        planning_memory = memory_dao.create_memory(
            conversation_id=test_conversation.id,
            memory_type="episodic",
            content="User wants to plan a shopping trip with budget of $100",
            importance_score=0.8,
            metadata={"task_id": plan_task.id, "goal": "buy groceries"}
        )
        
        # 3. 执行规划任务
        task_dao.update_task_status(plan_task.id, "running")
        
        # 4. 创建执行任务
        execute_task = task_dao.create_task(
            conversation_id=test_conversation.id,
            task_type="execute",
            description="Execute shopping plan",
            parent_task_id=plan_task.id,
            dependencies=[plan_task.id],
            priority=2
        )
        
        # 5. 从记忆中提取知识实体
        store_entity = knowledge_dao.create_entity(
            user_id=test_user.id,
            entity_type="place",
            entity_name="Supermarket",
            properties={"type": "grocery_store", "budget": 100}
        )
        
        # 6. 创建执行记忆
        execution_memory = memory_dao.create_memory(
            conversation_id=test_conversation.id,
            memory_type="short_term",
            content="Executing shopping plan at Supermarket",
            importance_score=0.6,
            metadata={
                "task_id": execute_task.id,
                "location": "Supermarket",
                "budget": 100
            }
        )
        
        # 7. 完成规划任务
        task_dao.update_task_status(
            plan_task.id, 
            "completed", 
            result="Shopping plan created: buy groceries at Supermarket with $100 budget"
        )
        
        # 8. 开始执行任务
        task_dao.update_task_status(execute_task.id, "running")
        
        # 9. 创建反思任务
        reflect_task = task_dao.create_task(
            conversation_id=test_conversation.id,
            task_type="reflect",
            description="Reflect on shopping experience",
            parent_task_id=execute_task.id,
            dependencies=[execute_task.id],
            priority=3
        )
        
        # 10. 完成执行任务
        task_dao.update_task_status(
            execute_task.id,
            "completed",
            result="Shopping completed successfully, spent $85"
        )
        
        # 11. 创建长期记忆
        long_term_memory = memory_dao.create_memory(
            conversation_id=test_conversation.id,
            memory_type="long_term",
            content="User successfully completed shopping trip, spent $85 out of $100 budget",
            importance_score=0.9,
            metadata={
                "task_id": execute_task.id,
                "budget_used": 85,
                "budget_planned": 100,
                "efficiency": 0.85
            }
        )
        
        # 12. 完成反思任务
        task_dao.update_task_status(
            reflect_task.id,
            "completed",
            result="Shopping was efficient, used 85% of budget, good planning"
        )
        
        # 验证完整工作流
        tasks = task_dao.get_tasks_by_conversation(test_conversation.id)
        assert len(tasks) >= 3
        
        # 验证任务层次结构
        parent_tasks = [t for t in tasks if t.parent_task_id is None]
        child_tasks = [t for t in tasks if t.parent_task_id is not None]
        
        assert len(parent_tasks) >= 1
        assert len(child_tasks) >= 2
        
        # 验证记忆创建
        memories = memory_dao.get_memories_by_conversation(test_conversation.id)
        assert len(memories) >= 3
        
        # 验证知识实体
        entities = knowledge_dao.get_entities_by_user(test_user.id)
        assert len(entities) >= 1
        
        # 验证任务统计
        task_stats = task_dao.get_task_statistics(test_conversation.id)
        assert task_stats["completed"] >= 3
        
        # 验证记忆统计
        memory_stats = memory_dao.get_memory_statistics(test_conversation.id)
        assert memory_stats["total"] >= 3
        assert "episodic" in memory_stats["by_type"]
        assert "short_term" in memory_stats["by_type"]
        assert "long_term" in memory_stats["by_type"]
        
        # 验证知识统计
        knowledge_stats = knowledge_dao.get_knowledge_statistics(test_user.id)
        assert knowledge_stats["total_entities"] >= 1
