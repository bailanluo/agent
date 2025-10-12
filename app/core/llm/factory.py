"""
文件名: factory.py
功能: LLM 工厂类，根据配置创建对应的 LLM 实例
作者: Agent Team
创建时间: 2025-10-12
"""

from typing import Optional

from app.core.llm.base import BaseLLM
from app.core.llm.deepseek import DeepSeekLLM
from app.utils.config import config
from app.utils.logger import get_logger
from app.utils.exceptions import ConfigError

logger = get_logger(__name__)


def create_llm(provider: Optional[str] = None) -> BaseLLM:
    """
    创建 LLM 实例（工厂函数）
    
    根据配置文件中的设置，创建对应的 LLM 实例。
    支持多种 LLM 提供商：DeepSeek、Ollama、千帆、通义等。
    
    参数:
        provider (str, optional): LLM 提供商名称，默认使用配置中的默认提供商
    
    返回:
        BaseLLM: LLM 实例
    
    异常:
        ConfigError: 配置缺失或提供商不支持时抛出
    
    示例:
        >>> llm = create_llm()  # 使用默认提供商
        >>> llm = create_llm("deepseek")  # 指定使用 DeepSeek
    """
    # 获取提供商名称
    if provider is None:
        provider = config.get("llm.default_provider")
    
    if not provider:
        raise ConfigError(
            "未配置 LLM 提供商",
            details={"config_key": "llm.default_provider"}
        )
    
    logger.info("正在创建 LLM 实例", provider=provider)
    
    # 根据提供商创建对应的 LLM
    if provider == "deepseek":
        return _create_deepseek_llm()
    elif provider == "ollama":
        raise ConfigError(
            "Ollama 支持暂未实现",
            details={"provider": provider}
        )
    elif provider == "qianfan":
        raise ConfigError(
            "百度千帆支持暂未实现",
            details={"provider": provider}
        )
    elif provider == "tongyi":
        raise ConfigError(
            "阿里通义支持暂未实现",
            details={"provider": provider}
        )
    else:
        raise ConfigError(
            f"不支持的 LLM 提供商: {provider}",
            details={
                "provider": provider,
                "supported": ["deepseek", "ollama", "qianfan", "tongyi"]
            }
        )


def _create_deepseek_llm() -> DeepSeekLLM:
    """
    创建 DeepSeek LLM 实例（内部函数）
    
    返回:
        DeepSeekLLM: DeepSeek LLM 实例
    
    异常:
        ConfigError: DeepSeek 配置缺失时抛出
    """
    # 获取 DeepSeek 配置
    api_key = config.get("llm.providers.deepseek.api_key")
    base_url = config.get("llm.providers.deepseek.base_url", "https://api.deepseek.com")
    model = config.get("llm.providers.deepseek.model", "deepseek-chat")
    temperature = config.get("llm.providers.deepseek.temperature", 0.7)
    max_tokens = config.get("llm.providers.deepseek.max_tokens", 4096)
    timeout = config.get("llm.providers.deepseek.timeout", 60)
    
    # 验证必需配置
    if not api_key:
        raise ConfigError(
            "DeepSeek API Key 未配置",
            details={"config_key": "llm.providers.deepseek.api_key"}
        )
    
    # 创建 DeepSeek LLM
    llm = DeepSeekLLM(
        api_key=api_key,
        base_url=base_url,
        model_name=model,
        temperature=temperature,
        max_tokens=max_tokens,
        timeout=timeout
    )
    
    logger.info(
        "DeepSeek LLM 创建成功",
        model=model,
        temperature=temperature
    )
    
    return llm

