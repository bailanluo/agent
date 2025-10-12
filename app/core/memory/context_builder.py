"""
文件名: context_builder.py
功能: 上下文构建器，将消息历史转换为 LLM 可用的格式
作者: Agent Team
创建时间: 2025-10-12
"""

from typing import List, Dict, Any

from app.models.message import Message
from app.utils.logger import get_logger
from app.utils.helpers import truncate_text

logger = get_logger(__name__)


class ContextBuilder:
    """
    上下文构建器类
    
    功能：
    - 将 Message 对象列表转换为 LLM 消息格式
    - 添加系统提示词
    - 控制上下文长度
    """
    
    def __init__(self, system_prompt: str = None):
        """
        初始化上下文构建器
        
        参数:
            system_prompt (str, optional): 系统提示词
        """
        self.system_prompt = system_prompt  # 系统提示词
        self.logger = get_logger(__name__)  # 日志记录器
    
    def build_messages(
        self,
        messages: List[Message],
        include_system: bool = True
    ) -> List[Dict[str, str]]:
        """
        构建 LLM 消息列表
        
        参数:
            messages (List[Message]): 消息对象列表
            include_system (bool): 是否包含系统提示词
        
        返回:
            List[Dict[str, str]]: LLM 消息格式列表
        
        示例:
            >>> messages = [Message(role="user", content="你好")]
            >>> builder = ContextBuilder()
            >>> llm_messages = builder.build_messages(messages)
            >>> # [{"role": "system", "content": "..."}, {"role": "user", "content": "你好"}]
        """
        llm_messages = []
        
        # 添加系统提示词
        if include_system and self.system_prompt:
            llm_messages.append({
                "role": "system",
                "content": self.system_prompt
            })
        
        # 转换消息格式
        for msg in messages:
            # 只包含 user 和 assistant 消息
            if msg.role in ["user", "assistant"]:
                llm_messages.append({
                    "role": msg.role,
                    "content": msg.content
                })
        
        self.logger.debug(
            "上下文构建完成",
            message_count=len(llm_messages),
            include_system=include_system
        )
        
        return llm_messages
    
    def get_summary(self, messages: List[Message]) -> str:
        """
        生成对话摘要（简化版，仅拼接内容）
        
        参数:
            messages (List[Message]): 消息列表
        
        返回:
            str: 对话摘要
        """
        summary_parts = []
        
        for msg in messages[:10]:  # 只取前10条
            role_name = "用户" if msg.role == "user" else "助手"
            content = truncate_text(msg.content, 50)
            summary_parts.append(f"{role_name}: {content}")
        
        return "\n".join(summary_parts)

