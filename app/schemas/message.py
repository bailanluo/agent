"""
文件名: message.py
功能: 消息相关的 Pydantic Schema
作者: Agent Team
创建时间: 2025-10-12
"""

from typing import Optional
from datetime import datetime

from pydantic import BaseModel, Field


class MessageSend(BaseModel):
    """
    发送消息请求 Schema
    
    字段:
        conversation_id (int): 会话ID
        content (str): 消息内容
    """
    
    conversation_id: int = Field(..., description="会话ID")
    content: str = Field(..., min_length=1, description="消息内容")


class MessageResponse(BaseModel):
    """
    消息响应 Schema
    
    字段:
        id (int): 消息ID
        conversation_id (int): 会话ID
        role (str): 消息角色
        content (str): 消息内容
        content_type (str): 内容类型
        token_count (int): Token 数量
        created_at (datetime): 创建时间
    """
    
    id: int = Field(..., description="消息ID")
    conversation_id: int = Field(..., description="会话ID")
    role: str = Field(..., description="消息角色")
    content: str = Field(..., description="消息内容")
    content_type: str = Field(..., description="内容类型")
    token_count: Optional[int] = Field(default=None, description="Token 数量")
    created_at: datetime = Field(..., description="创建时间")
    
    class Config:
        """Pydantic 配置"""
        from_attributes = True


class ChatResponse(BaseModel):
    """
    对话响应 Schema
    
    字段:
        conversation_id (int): 会话ID
        user_message (MessageResponse): 用户消息
        assistant_message (MessageResponse): 助手回复
    """
    
    conversation_id: int = Field(..., description="会话ID")
    user_message: MessageResponse = Field(..., description="用户消息")
    assistant_message: MessageResponse = Field(..., description="助手回复")

