"""
角色服务层

提供角色专属的业务逻辑，包括Agent初始化、记忆策略应用等
"""

import logging
from typing import List, Dict, Any, Optional, AsyncIterator

from sqlalchemy.orm import Session

from app.core.llm.base import BaseLLM
from app.core.roles.role_manager import role_manager
from app.core.roles.role_config import RoleConfig
from app.core.agent.tool_agent import ToolAgent
from app.core.memory.context_builder import ContextBuilder
from app.core.orchestrator.orchestrator import Orchestrator
from app.core.orchestrator.schemas import OrchestratorRequest
from app.services.conversation_service import ConversationService
from app.services.message_service import MessageService
from app.services.memory_service import MemoryService
from app.services.knowledge_service import KnowledgeService
from app.tools.manager import tool_manager
from app.dao.memory_dao import MemoryDAO
from app.dao.knowledge_dao import KnowledgeDAO
from app.schemas.message import MessageSend, ChatResponse
from app.utils.logger import get_logger

logger = get_logger(__name__)


class RoleService:
    """
    角色服务
    
    根据角色类型提供专属的Agent服务
    """
    
    def __init__(
        self,
        db: Session,
        llm: BaseLLM,
        role_type: str
    ):
        """
        初始化角色服务
        
        Args:
            db: 数据库会话
            llm: 大语言模型实例
            role_type: 角色类型
        """
        self.db = db
        self.llm = llm
        self.role_type = role_type
        
        # 获取角色配置
        self.role_config = role_manager.get_role(role_type)
        
        # 初始化基础服务
        self.conversation_service = ConversationService(db)
        self.message_service = MessageService(db)
        
        # 根据角色配置初始化服务
        self._initialize_services()
        
        # 初始化Agent
        self._initialize_agent()
        
        # 初始化编排器
        self._initialize_orchestrator()
        
        logger.info(f"角色服务初始化完成: {self.role_config.name} ({role_type})")
    
    def _initialize_services(self):
        """
        根据角色配置初始化服务
        """
        strategy = self.role_config.memory_strategy
        
        # 记忆服务（根据策略决定是否启用）
        if strategy.short_term or strategy.long_term:
            self.memory_service = MemoryService(
                db=self.db,
                llm=self.llm
            )
        else:
            self.memory_service = None
        
        # 知识服务（仅在策略允许时启用）
        if strategy.knowledge_graph:
            knowledge_dao = KnowledgeDAO(self.db)
            memory_dao = MemoryDAO(self.db)
            self.knowledge_service = KnowledgeService(
                db=self.db,
                llm=self.llm,
                knowledge_dao=knowledge_dao,
                memory_dao=memory_dao
            )
        else:
            self.knowledge_service = None
        
        # RAG服务（预留接口）
        if strategy.rag_enabled:
            self.rag_service = None  # 待实现
            logger.info(f"角色 {self.role_type} 启用了RAG，但尚未实现")
        else:
            self.rag_service = None
        
        logger.debug(f"角色服务初始化: 记忆={self.memory_service is not None}, 知识={self.knowledge_service is not None}, RAG={self.rag_service is not None}")
    
    def _initialize_agent(self):
        """
        初始化Agent（应用工具权限过滤）
        """
        # 获取所有工具
        all_tools = tool_manager.get_all_tools()
        
        # 根据角色权限过滤工具
        filtered_tools = []
        for tool in all_tools:
            tool_name = getattr(tool, 'name', str(tool))
            if self.role_config.is_tool_allowed(tool_name):
                filtered_tools.append(tool)
        
        logger.info(f"角色 {self.role_type} 工具过滤: {len(all_tools)} -> {len(filtered_tools)}")
        
        # 创建工具管理器副本（仅包含允许的工具）
        from app.tools.manager import ToolManager
        role_tool_manager = ToolManager()
        role_tool_manager.tools = {tool.name: tool for tool in filtered_tools}
        
        # 创建ToolAgent
        self.agent = ToolAgent(
            llm=self.llm,
            tool_manager=role_tool_manager
        )
        
        # 创建上下文构建器
        self.context_builder = ContextBuilder(
            db=self.db,
            memory_service=self.memory_service if self.memory_service else None,
            system_prompt=self.role_config.system_prompt
        )
    
    def _initialize_orchestrator(self):
        """
        初始化编排器
        """
        # 获取角色专属的工具管理器
        all_tools = tool_manager.get_all_tools()
        filtered_tools = []
        for tool in all_tools:
            tool_name = getattr(tool, 'name', str(tool))
            if self.role_config.is_tool_allowed(tool_name):
                filtered_tools.append(tool)
        
        # 创建角色专属工具管理器
        from app.tools.manager import ToolManager
        role_tool_manager = ToolManager()
        role_tool_manager.tools = {tool.name: tool for tool in filtered_tools}
        
        # 创建编排器
        self.orchestrator = Orchestrator(
            db=self.db,
            llm=self.llm,
            role_config=self.role_config,
            tool_manager=role_tool_manager,
            memory_service=self.memory_service,
            knowledge_service=self.knowledge_service
        )
        
        logger.debug(f"编排器初始化完成: 工具数={len(filtered_tools)}")
    
    async def chat(
        self,
        request: MessageSend,
        stream: bool = False
    ) -> ChatResponse:
        """
        处理对话请求（使用编排器）
        
        Args:
            request: 消息请求
            stream: 是否流式输出
            
        Returns:
            ChatResponse: 对话响应
        """
        try:
            # 获取或创建会话
            conversation = await self.conversation_service.get_or_create_conversation(
                user_id=request.user_id,
                title=request.content[:50]
            )
            
            # 保存用户消息
            user_message = await self.message_service.create_message(
                conversation_id=conversation.id,
                role="user",
                content=request.content
            )
            
            # 使用编排器执行请求
            orchestrator_request = OrchestratorRequest(
                content=request.content,
                conversation_id=conversation.id,
                user_id=request.user_id,
                mode=None,  # 自动路由
                context={}
            )
            
            orchestrator_response = await self.orchestrator.execute(orchestrator_request)
            
            if not orchestrator_response.success:
                raise Exception(f"编排器执行失败: {orchestrator_response.error}")
            
            agent_response = orchestrator_response.content
            
            # 保存助手消息
            assistant_message = await self.message_service.create_message(
                conversation_id=conversation.id,
                role="assistant",
                content=agent_response,
                metadata={
                    "execution_mode": orchestrator_response.mode,
                    "execution_time": orchestrator_response.execution_time,
                    "state_history": orchestrator_response.state_history
                }
            )
            
            # 更新记忆（根据策略）
            await self._update_memory(
                conversation_id=conversation.id,
                user_id=request.user_id,
                user_message=request.content,
                assistant_message=agent_response
            )
            
            return ChatResponse(
                conversation_id=conversation.id,
                message_id=assistant_message.id,
                content=agent_response,
                role="assistant"
            )
            
        except Exception as e:
            logger.error(f"角色 {self.role_type} 对话失败: {e}")
            raise
    
    async def _build_context(
        self,
        conversation_id: int,
        user_id: int,
        user_message: str
    ) -> List[Any]:
        """
        构建对话上下文
        
        Args:
            conversation_id: 会话ID
            user_id: 用户ID
            user_message: 用户消息
            
        Returns:
            List[Any]: 上下文消息列表
        """
        strategy = self.role_config.memory_strategy
        
        # 如果禁用了所有记忆，只返回当前消息
        if not strategy.short_term and not strategy.long_term:
            from app.schemas.message import MessageResponse
            return [
                MessageResponse(
                    id=0,
                    conversation_id=conversation_id,
                    role="user",
                    content=user_message,
                    created_at=None
                )
            ]
        
        # 使用上下文构建器
        if self.context_builder:
            context = await self.context_builder.build_context(
                conversation_id=conversation_id,
                user_id=user_id,
                include_memories=strategy.long_term or strategy.knowledge_graph,
                max_history=10 if strategy.short_term else 1
            )
            return context
        
        # 降级：返回空上下文
        return []
    
    async def _update_memory(
        self,
        conversation_id: int,
        user_id: int,
        user_message: str,
        assistant_message: str
    ):
        """
        更新记忆
        
        Args:
            conversation_id: 会话ID
            user_id: 用户ID
            user_message: 用户消息
            assistant_message: 助手消息
        """
        strategy = self.role_config.memory_strategy
        
        # 如果禁用了所有记忆，直接返回
        if not strategy.short_term and not strategy.long_term:
            return
        
        # 如果启用了长期记忆
        if strategy.long_term and self.memory_service:
            try:
                # 添加用户消息到记忆
                await self.memory_service.add_memory_from_message(
                    conversation_id=conversation_id,
                    content=user_message,
                    memory_type="user_input"
                )
                
                # 添加助手消息到记忆
                await self.memory_service.add_memory_from_message(
                    conversation_id=conversation_id,
                    content=assistant_message,
                    memory_type="assistant_response"
                )
            except Exception as e:
                logger.error(f"更新记忆失败: {e}")
        
        # 如果启用了知识图谱
        if strategy.knowledge_graph and self.knowledge_service:
            try:
                # 从对话中提取知识（异步，不阻塞响应）
                # 实际生产中可以放到后台任务队列
                pass
            except Exception as e:
                logger.error(f"更新知识图谱失败: {e}")
    
    def get_role_info(self) -> Dict[str, Any]:
        """
        获取角色信息
        
        Returns:
            Dict[str, Any]: 角色信息
        """
        return {
            "name": self.role_config.name,
            "type": self.role_config.type,
            "description": self.role_config.description,
            "memory_strategy": self.role_config.memory_strategy.model_dump(),
            "tools_count": len(self.agent.tools) if hasattr(self.agent, 'tools') else 0
        }
