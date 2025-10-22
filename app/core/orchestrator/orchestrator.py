"""
Agent编排器

统一协调各个Agent和服务，提供智能路由和状态管理
"""

import logging
import time
from typing import Dict, Any, Optional, List

from sqlalchemy.orm import Session

from app.core.llm.base import BaseLLM
from app.core.agent.tool_agent import ToolAgent
from app.core.agent.planner_agent import PlannerAgent
from app.core.agent.executor_agent import ExecutorAgent
from app.core.roles.role_config import RoleConfig
from app.tools.manager import ToolManager
from app.dao.task_dao import TaskDAO
from app.services.memory_service import MemoryService
from app.services.knowledge_service import KnowledgeService
from .router import TaskRouter
from .state_machine import StateMachine
from .error_handler import ErrorHandler
from .schemas import (
    ExecutionMode,
    ExecutionState,
    OrchestratorRequest,
    OrchestratorResponse
)
from app.utils.logger import get_logger

logger = get_logger(__name__)


class Orchestrator:
    """
    Agent编排器
    
    功能：
    - 统一协调各个Agent
    - 智能任务路由
    - 状态管理
    - 异常处理与恢复
    """
    
    def __init__(
        self,
        db: Session,
        llm: BaseLLM,
        role_config: RoleConfig,
        tool_manager: ToolManager,
        memory_service: Optional[MemoryService] = None,
        knowledge_service: Optional[KnowledgeService] = None
    ):
        """
        初始化编排器
        
        Args:
            db: 数据库会话
            llm: LLM实例
            role_config: 角色配置
            tool_manager: 工具管理器
            memory_service: 记忆服务（可选）
            knowledge_service: 知识服务（可选）
        """
        self.db = db
        self.llm = llm
        self.role_config = role_config
        self.tool_manager = tool_manager
        self.memory_service = memory_service
        self.knowledge_service = knowledge_service
        
        # 初始化各个Agent
        self.tool_agent = ToolAgent(llm, tool_manager)
        
        task_dao = TaskDAO(db)
        self.planner_agent = PlannerAgent(task_dao, tool_manager)
        self.executor_agent = ExecutorAgent(llm, tool_manager)
        
        # 初始化路由器、状态机和错误处理器
        self.router = TaskRouter(llm)
        self.state_machine = StateMachine()
        self.error_handler = ErrorHandler()
        
        logger.info(
            f"编排器初始化完成: 角色={role_config.name}",
            memory_enabled=memory_service is not None,
            knowledge_enabled=knowledge_service is not None
        )
    
    async def execute(
        self,
        request: OrchestratorRequest
    ) -> OrchestratorResponse:
        """
        执行用户请求
        
        Args:
            request: 编排器请求
            
        Returns:
            OrchestratorResponse: 执行响应
        """
        start_time = time.time()
        
        try:
            # 重置状态机
            self.state_machine.reset()
            
            # 1. 路由阶段
            self.state_machine.transition(
                ExecutionState.ROUTING,
                {"request": request.content[:100]}
            )
            
            # 决定执行模式
            if request.mode:
                # 使用指定模式
                mode = request.mode
                logger.info(f"使用指定执行模式: {mode}")
            else:
                # 智能路由
                route_decision = await self.router.route(
                    request=request.content,
                    context=request.context
                )
                mode = route_decision.mode
                logger.info(
                    f"路由决策完成: {mode}",
                    confidence=route_decision.confidence,
                    reason=route_decision.reason
                )
            
            # 2. 执行阶段
            self.state_machine.transition(
                ExecutionState.EXECUTING,
                {"mode": mode}
            )
            
            result = await self._execute_with_mode(
                mode=mode,
                request=request
            )
            
            # 3. 完成阶段
            self.state_machine.transition(
                ExecutionState.COMPLETED,
                {"success": True}
            )
            
            execution_time = time.time() - start_time
            
            return OrchestratorResponse(
                success=True,
                content=result,
                mode=mode,
                execution_time=execution_time,
                state_history=self.state_machine.get_history(),
                metadata={
                    "conversation_id": request.conversation_id,
                    "user_id": request.user_id
                }
            )
            
        except Exception as e:
            # 错误处理
            self.state_machine.transition(
                ExecutionState.ERROR,
                {"error": str(e)}
            )
            
            # 尝试恢复
            recovery = await self.error_handler.handle_error(e, request.context)
            
            if recovery.get("can_recover"):
                # 可以恢复，尝试降级执行
                logger.info(f"尝试恢复: {recovery.get('strategy')}")
                
                self.state_machine.transition(
                    ExecutionState.RECOVERING,
                    {"recovery_strategy": recovery.get("strategy")}
                )
                
                try:
                    # 使用降级模式重试
                    downgrade_mode = recovery.get("downgrade_to", ExecutionMode.SIMPLE)
                    result = await self._execute_with_mode(
                        mode=downgrade_mode,
                        request=request
                    )
                    
                    self.state_machine.transition(
                        ExecutionState.COMPLETED,
                        {"success": True, "recovered": True}
                    )
                    
                    execution_time = time.time() - start_time
                    
                    return OrchestratorResponse(
                        success=True,
                        content=result,
                        mode=downgrade_mode,
                        execution_time=execution_time,
                        state_history=self.state_machine.get_history(),
                        metadata={
                            "recovered": True,
                            "original_error": str(e),
                            "recovery_strategy": recovery.get("strategy")
                        }
                    )
                    
                except Exception as retry_error:
                    logger.error(f"恢复失败: {retry_error}")
                    # 恢复失败，返回错误
                    pass
            
            # 无法恢复或恢复失败
            execution_time = time.time() - start_time
            
            return OrchestratorResponse(
                success=False,
                content="",
                mode=request.mode or ExecutionMode.SIMPLE,
                execution_time=execution_time,
                state_history=self.state_machine.get_history(),
                metadata={},
                error=str(e)
            )
    
    async def _execute_with_mode(
        self,
        mode: ExecutionMode,
        request: OrchestratorRequest
    ) -> str:
        """
        使用指定模式执行任务
        
        Args:
            mode: 执行模式
            request: 请求对象
            
        Returns:
            str: 执行结果
        """
        if mode == ExecutionMode.SIMPLE:
            return await self._execute_simple(request)
        elif mode == ExecutionMode.PLANNING:
            return await self._execute_planning(request)
        elif mode == ExecutionMode.REFLECTION:
            return await self._execute_reflection(request)
        else:
            raise ValueError(f"未知的执行模式: {mode}")
    
    async def _execute_simple(
        self,
        request: OrchestratorRequest
    ) -> str:
        """
        简单对话模式执行
        
        Args:
            request: 请求对象
            
        Returns:
            str: 执行结果
        """
        logger.debug("使用简单对话模式执行")
        
        # 构建消息
        messages = [
            {"role": "system", "content": self.role_config.system_prompt},
            {"role": "user", "content": request.content}
        ]
        
        # 调用ToolAgent
        result = self.tool_agent.run(messages=messages, stream=False)
        
        return result
    
    async def _execute_planning(
        self,
        request: OrchestratorRequest
    ) -> str:
        """
        规划模式执行
        
        Args:
            request: 请求对象
            
        Returns:
            str: 执行结果
        """
        logger.debug("使用规划模式执行")
        
        # 调用PlannerAgent
        execution_result = await self.planner_agent.plan_and_execute(
            request=request.content,
            conversation_id=request.conversation_id,
            user_id=request.user_id,
            context=request.context
        )
        
        if execution_result.success:
            return execution_result.message
        else:
            raise Exception(f"规划执行失败: {execution_result.message}")
    
    async def _execute_reflection(
        self,
        request: OrchestratorRequest
    ) -> str:
        """
        反思模式执行 - 使用ExecutorAgent的反思能力
        
        Args:
            request: 请求对象
            
        Returns:
            str: 执行结果
        """
        logger.debug("使用反思模式执行")
        
        # 构建执行上下文
        from app.core.reflection.schemas import ExecutionContext
        
        execution_context = ExecutionContext(
            task_description=request.content,
            expected_goal="完成用户请求",
            constraints=[],
            context_info=request.context
        )
        
        # 调用ExecutorAgent的反思执行方法
        reflection_result = await self.executor_agent.execute_with_reflection(
            context=execution_context,
            enable_reflection=True,
            max_retries=3  # 默认最大重试3次
        )
        
        if reflection_result.get("success", False):
            return reflection_result.get("output", "")
        else:
            error_msg = reflection_result.get("error", "未知错误")
            raise Exception(f"反思执行失败: {error_msg}")
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取编排器统计信息
        
        Returns:
            Dict[str, Any]: 统计信息
        """
        return {
            "state_machine": {
                "current_state": self.state_machine.get_current_state().value,
                "transition_count": len(self.state_machine.history)
            },
            "router": self.router.get_cache_stats(),
            "error_handler": self.error_handler.get_error_statistics()
        }
