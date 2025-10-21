"""
角色配置类

定义角色配置的数据结构和加载逻辑
"""

import yaml
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

from app.utils.logger import get_logger

logger = get_logger(__name__)


class MemoryStrategy(BaseModel):
    """
    记忆策略配置
    
    定义角色的记忆使用策略
    """
    short_term: bool = Field(True, description="是否启用短期记忆")
    long_term: bool = Field(True, description="是否启用长期记忆")
    knowledge_graph: bool = Field(True, description="是否启用知识图谱")
    user_isolated: bool = Field(True, description="是否用户隔离")
    rag_enabled: bool = Field(False, description="是否启用RAG知识库")
    retention_days: int = Field(90, description="记忆保留天数")


class RoleConfig(BaseModel):
    """
    角色配置
    
    包含角色的所有配置信息
    """
    name: str = Field(..., description="角色名称")
    type: str = Field(..., description="角色类型标识")
    description: str = Field("", description="角色描述")
    system_prompt: str = Field("", description="系统提示词")
    allowed_tools: List[str] = Field(default_factory=lambda: ["*"], description="允许的工具列表")
    memory_strategy: MemoryStrategy = Field(default_factory=MemoryStrategy, description="记忆策略")
    
    @classmethod
    def from_yaml(cls, yaml_path: str) -> "RoleConfig":
        """
        从YAML文件加载角色配置
        
        Args:
            yaml_path: YAML文件路径
            
        Returns:
            RoleConfig: 角色配置对象
        """
        try:
            with open(yaml_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
            
            # 处理memory_strategy
            if 'memory_strategy' in data and isinstance(data['memory_strategy'], dict):
                data['memory_strategy'] = MemoryStrategy(**data['memory_strategy'])
            
            config = cls(**data)
            logger.info(f"角色配置加载成功: {config.name} ({config.type})")
            return config
            
        except FileNotFoundError:
            logger.error(f"角色配置文件不存在: {yaml_path}")
            raise
        except yaml.YAMLError as e:
            logger.error(f"YAML解析失败: {e}")
            raise
        except Exception as e:
            logger.error(f"加载角色配置失败: {e}")
            raise
    
    def is_tool_allowed(self, tool_name: str) -> bool:
        """
        检查工具是否被允许使用
        
        Args:
            tool_name: 工具名称
            
        Returns:
            bool: 是否允许
        """
        # 如果包含通配符，允许所有工具
        if "*" in self.allowed_tools:
            return True
        
        # 检查完全匹配
        if tool_name in self.allowed_tools:
            return True
        
        # 检查前缀匹配（如 mysql_* 匹配 mysql_query）
        for pattern in self.allowed_tools:
            if pattern.endswith("*"):
                prefix = pattern[:-1]
                if tool_name.startswith(prefix):
                    return True
        
        return False
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典
        
        Returns:
            Dict[str, Any]: 配置字典
        """
        return self.model_dump()
    
    class Config:
        """Pydantic配置"""
        extra = "allow"  # 允许额外字段
