"""
任务路由器

智能分析用户请求，决定使用哪种执行模式
"""

import logging
import re
from typing import Dict, Any, Optional

from app.core.llm.base import BaseLLM
from .schemas import ExecutionMode, RouteDecision
from app.utils.logger import get_logger

logger = get_logger(__name__)


class TaskRouter:
    """
    任务路由器
    
    功能：
    - 分析请求特征
    - 智能路由决策
    - 缓存路由结果
    """
    
    # 简单查询关键词
    SIMPLE_KEYWORDS = [
        "什么", "怎么", "如何", "查询", "查看", "获取", "显示",
        "hello", "hi", "你好", "谢谢", "再见"
    ]
    
    # 规划任务关键词
    PLANNING_KEYWORDS = [
        "规划", "计划", "分析", "设计", "重构", "优化",
        "帮我", "步骤", "流程", "方案", "策略"
    ]
    
    # 反思任务关键词
    REFLECTION_KEYWORDS = [
        "生成", "创建", "编写", "实现", "开发",
        "代码", "SQL", "测试", "文档"
    ]
    
    def __init__(self, llm: Optional[BaseLLM] = None):
        """
        初始化任务路由器
        
        Args:
            llm: LLM实例（用于复杂度判断）
        """
        self.llm = llm
        self.route_cache: Dict[str, RouteDecision] = {}
        self.cache_size = 100
        
        logger.info("任务路由器初始化完成")
    
    async def route(
        self,
        request: str,
        context: Optional[Dict[str, Any]] = None
    ) -> RouteDecision:
        """
        智能路由决策
        
        Args:
            request: 用户请求
            context: 上下文信息
            
        Returns:
            RouteDecision: 路由决策结果
        """
        try:
            # 1. 检查缓存
            cache_key = self._get_cache_key(request)
            if cache_key in self.route_cache:
                logger.debug(f"使用缓存的路由决策: {cache_key}")
                return self.route_cache[cache_key]
            
            # 2. 基于规则的快速判断
            rule_based_mode = self._rule_based_route(request)
            if rule_based_mode:
                decision = RouteDecision(
                    mode=rule_based_mode,
                    confidence=0.8,
                    reason="基于规则匹配",
                    analysis={"method": "rule_based"}
                )
                self._cache_decision(cache_key, decision)
                return decision
            
            # 3. 基于LLM的复杂度分析
            if self.llm:
                llm_mode = await self._llm_based_route(request, context)
                if llm_mode:
                    decision = RouteDecision(
                        mode=llm_mode,
                        confidence=0.9,
                        reason="基于LLM分析",
                        analysis={"method": "llm_based"}
                    )
                    self._cache_decision(cache_key, decision)
                    return decision
            
            # 4. 默认使用简单模式
            decision = RouteDecision(
                mode=ExecutionMode.SIMPLE,
                confidence=0.6,
                reason="默认简单模式",
                analysis={"method": "default"}
            )
            self._cache_decision(cache_key, decision)
            return decision
            
        except Exception as e:
            logger.error(f"路由决策失败: {e}")
            # 降级到简单模式
            return RouteDecision(
                mode=ExecutionMode.SIMPLE,
                confidence=0.5,
                reason=f"路由失败，降级到简单模式: {str(e)}",
                analysis={"method": "fallback", "error": str(e)}
            )
    
    def _rule_based_route(self, request: str) -> Optional[ExecutionMode]:
        """
        基于规则的路由判断
        
        Args:
            request: 用户请求
            
        Returns:
            Optional[ExecutionMode]: 执行模式，如果无法判断则返回None
        """
        request_lower = request.lower()
        
        # 检查简单查询关键词
        simple_count = sum(1 for kw in self.SIMPLE_KEYWORDS if kw in request_lower)
        planning_count = sum(1 for kw in self.PLANNING_KEYWORDS if kw in request_lower)
        reflection_count = sum(1 for kw in self.REFLECTION_KEYWORDS if kw in request_lower)
        
        # 如果请求很短，通常是简单查询
        if len(request.strip()) < 20:
            return ExecutionMode.SIMPLE
        
        # 根据关键词计数判断
        if reflection_count >= 2:
            return ExecutionMode.REFLECTION
        elif planning_count >= 2:
            return ExecutionMode.PLANNING
        elif simple_count >= 1 and planning_count == 0 and reflection_count == 0:
            return ExecutionMode.SIMPLE
        
        # 无法通过规则判断
        return None
    
    async def _llm_based_route(
        self,
        request: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Optional[ExecutionMode]:
        """
        基于LLM的路由判断
        
        Args:
            request: 用户请求
            context: 上下文信息
            
        Returns:
            Optional[ExecutionMode]: 执行模式
        """
        try:
            prompt = f"""
请分析以下用户请求的复杂度，并选择最合适的执行模式：

用户请求: {request}

执行模式选项:
1. simple - 简单对话模式：适用于简单问答、信息查询、单步骤任务
2. planning - 规划模式：适用于多步骤任务、需要分解的复杂任务
3. reflection - 反思模式：适用于需要高质量输出、代码生成、复杂分析

请只返回模式名称（simple、planning 或 reflection），不要包含其他内容。
"""
            
            response = await self.llm.generate([{"role": "user", "content": prompt}])
            response = response.strip().lower()
            
            # 解析响应
            if "simple" in response:
                return ExecutionMode.SIMPLE
            elif "planning" in response:
                return ExecutionMode.PLANNING
            elif "reflection" in response:
                return ExecutionMode.REFLECTION
            else:
                return None
                
        except Exception as e:
            logger.error(f"LLM路由判断失败: {e}")
            return None
    
    def _get_cache_key(self, request: str) -> str:
        """
        生成缓存键
        
        Args:
            request: 用户请求
            
        Returns:
            str: 缓存键
        """
        # 简化请求作为缓存键（去除空格、标点，转小写）
        cleaned = re.sub(r'[^\w\s]', '', request.lower())
        cleaned = re.sub(r'\s+', '_', cleaned)
        return cleaned[:100]  # 限制长度
    
    def _cache_decision(self, cache_key: str, decision: RouteDecision):
        """
        缓存路由决策
        
        Args:
            cache_key: 缓存键
            decision: 路由决策
        """
        # 限制缓存大小
        if len(self.route_cache) >= self.cache_size:
            # 移除最早的缓存项
            first_key = next(iter(self.route_cache))
            del self.route_cache[first_key]
        
        self.route_cache[cache_key] = decision
    
    def clear_cache(self):
        """
        清空路由缓存
        """
        self.route_cache.clear()
        logger.debug("路由缓存已清空")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """
        获取缓存统计
        
        Returns:
            Dict[str, Any]: 缓存统计信息
        """
        mode_distribution = {}
        for decision in self.route_cache.values():
            mode = decision.mode
            mode_distribution[mode] = mode_distribution.get(mode, 0) + 1
        
        return {
            "cache_size": len(self.route_cache),
            "max_size": self.cache_size,
            "mode_distribution": mode_distribution
        }
