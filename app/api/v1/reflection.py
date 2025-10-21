"""
反思API端点 - 提供反思与自我纠错功能

功能：
- 执行任务并启用反思机制
- 流式执行任务并启用反思机制
- 获取反思历史
- 分析改进效果
"""

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from datetime import datetime

from app.api.deps import get_database, get_llm_instance
from app.schemas.base import SuccessResponse
from app.schemas.message import ExecuteRequest, ExecuteResponse, StreamResponse
from app.services.reflection_service import ReflectionService
from app.tools.manager import tool_manager
from app.core.llm.base import BaseLLM
from app.utils.logger import get_logger

logger = get_logger(__name__)

# 创建路由
router = APIRouter(prefix="/reflection", tags=["反思与自我纠错"])


@router.post("/execute", response_model=SuccessResponse[ExecuteResponse], summary="执行任务（带反思）")
async def execute_with_reflection(
    request: ExecuteRequest,
    db: Session = Depends(get_database),
    llm: BaseLLM = Depends(get_llm_instance)
):
    """
    执行任务并启用反思机制
    
    参数:
        request (ExecuteRequest): 执行请求
        db: 数据库会话
        llm: LLM实例
        
    返回:
        SuccessResponse[ExecuteResponse]: 执行结果
    """
    try:
        logger.info(f"开始执行反思任务: {request.task[:50]}...")
        
        # 创建反思服务
        reflection_service = ReflectionService(db, llm, tool_manager)
        
        # 执行任务
        result = await reflection_service.execute_with_reflection(
            task=request.task,
            conversation_id=request.conversation_id,
            user_id=1,  # 默认用户ID，实际应该从认证中获取
            max_retries=request.max_retries,
            context_info=request.context_info
        )
        
        # 构建响应
        response = ExecuteResponse(
            output=result.get("output", ""),
            success=result.get("success", False),
            retry_count=result.get("retry_count", 0),
            execution_time=result.get("execution_time", 0.0),
            reflection_enabled=result.get("reflection_enabled", True),
            final_feedback=result.get("final_feedback"),
            error=result.get("error")
        )
        
        logger.info(f"反思任务执行完成，成功: {response.success}, 重试次数: {response.retry_count}")
        
        return SuccessResponse(
            data=response,
            message="任务执行完成"
        )
        
    except Exception as e:
        logger.error(f"反思任务执行失败: {e}")
        return SuccessResponse(
            data=ExecuteResponse(
                output=f"执行失败: {str(e)}",
                success=False,
                retry_count=0,
                execution_time=0.0,
                reflection_enabled=True,
                error=str(e)
            ),
            message="任务执行失败",
            success=False
        )


@router.post("/execute/stream", summary="执行任务（流式，带反思）")
async def execute_with_reflection_stream(
    request: ExecuteRequest,
    db: Session = Depends(get_database),
    llm: BaseLLM = Depends(get_llm_instance)
):
    """
    流式执行任务并启用反思机制
    
    参数:
        request (ExecuteRequest): 执行请求
        db: 数据库会话
        llm: LLM实例
        
    返回:
        StreamingResponse: 流式响应
    """
    try:
        logger.info(f"开始流式执行反思任务: {request.task[:50]}...")
        
        # 创建反思服务
        reflection_service = ReflectionService(db, llm, tool_manager)
        
        async def generate():
            try:
                async for chunk in reflection_service.execute_with_reflection_stream(
                    task=request.task,
                    conversation_id=request.conversation_id,
                    user_id=1,  # 默认用户ID
                    max_retries=request.max_retries,
                    context_info=request.context_info
                ):
                    # 构建流式响应
                    stream_response = StreamResponse(
                        type=chunk.get("type", "unknown"),
                        message=chunk.get("message", ""),
                        data=chunk.get("data"),
                        timestamp=chunk.get("timestamp", datetime.utcnow().isoformat())
                    )
                    
                    yield f"data: {stream_response.json()}\n\n"
                
                # 发送结束信号
                yield f"data: {StreamResponse(type='end', message='执行完成', timestamp=datetime.utcnow().isoformat()).json()}\n\n"
                
            except Exception as e:
                logger.error(f"流式执行失败: {e}")
                error_response = StreamResponse(
                    type="error",
                    message=f"执行失败: {str(e)}",
                    timestamp=datetime.utcnow().isoformat()
                )
                yield f"data: {error_response.json()}\n\n"
        
        return StreamingResponse(
            generate(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            }
        )
        
    except Exception as e:
        logger.error(f"流式反思任务执行失败: {e}")
        
        async def error_generate():
            error_response = StreamResponse(
                type="error",
                message=f"执行失败: {str(e)}",
                timestamp=datetime.utcnow().isoformat()
            )
            yield f"data: {error_response.json()}\n\n"
        
        return StreamingResponse(
            error_generate(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            }
        )


@router.get("/history/{task_id}", summary="获取反思历史")
async def get_reflection_history(
    task_id: int,
    limit: int = 100,
    db: Session = Depends(get_database),
    llm: BaseLLM = Depends(get_llm_instance)
):
    """
    获取反思历史
    
    参数:
        task_id: 任务ID
        limit: 限制数量
        db: 数据库会话
        llm: LLM实例
        
    返回:
        SuccessResponse: 反思历史
    """
    try:
        logger.info(f"获取反思历史，任务ID: {task_id}")
        
        # 创建反思服务
        reflection_service = ReflectionService(db, llm, tool_manager)
        
        # 获取历史记录
        history = reflection_service.get_reflection_history(task_id=task_id, limit=limit)
        
        return SuccessResponse(
            data=[h.dict() for h in history],
            message=f"获取反思历史成功，共{len(history)}条记录"
        )
        
    except Exception as e:
        logger.error(f"获取反思历史失败: {e}")
        return SuccessResponse(
            data=[],
            message=f"获取反思历史失败: {str(e)}",
            success=False
        )


@router.get("/analyze/{task_id}", summary="分析改进效果")
async def analyze_improvement(
    task_id: int,
    db: Session = Depends(get_database),
    llm: BaseLLM = Depends(get_llm_instance)
):
    """
    分析改进效果
    
    参数:
        task_id: 任务ID
        db: 数据库会话
        llm: LLM实例
        
    返回:
        SuccessResponse: 改进分析结果
    """
    try:
        logger.info(f"分析改进效果，任务ID: {task_id}")
        
        # 创建反思服务
        reflection_service = ReflectionService(db, llm, tool_manager)
        
        # 分析改进效果
        analysis = reflection_service.analyze_improvement(task_id)
        
        return SuccessResponse(
            data=analysis,
            message="改进效果分析完成"
        )
        
    except Exception as e:
        logger.error(f"分析改进效果失败: {e}")
        return SuccessResponse(
            data={},
            message=f"分析改进效果失败: {str(e)}",
            success=False
        )


@router.get("/stats", summary="获取性能统计")
async def get_performance_stats(
    db: Session = Depends(get_database),
    llm: BaseLLM = Depends(get_llm_instance)
):
    """
    获取性能统计
    
    参数:
        db: 数据库会话
        llm: LLM实例
        
    返回:
        SuccessResponse: 性能统计
    """
    try:
        logger.info("获取性能统计")
        
        # 创建反思服务
        reflection_service = ReflectionService(db, llm, tool_manager)
        
        # 获取性能统计
        stats = reflection_service.get_performance_stats()
        
        return SuccessResponse(
            data=stats,
            message="获取性能统计成功"
        )
        
    except Exception as e:
        logger.error(f"获取性能统计失败: {e}")
        return SuccessResponse(
            data={},
            message=f"获取性能统计失败: {str(e)}",
            success=False
        )


@router.post("/clear", summary="清空反思历史")
async def clear_reflection_history(
    db: Session = Depends(get_database),
    llm: BaseLLM = Depends(get_llm_instance)
):
    """
    清空反思历史
    
    参数:
        db: 数据库会话
        llm: LLM实例
        
    返回:
        SuccessResponse: 清空结果
    """
    try:
        logger.info("清空反思历史")
        
        # 创建反思服务
        reflection_service = ReflectionService(db, llm, tool_manager)
        
        # 清空历史
        reflection_service.clear_history()
        
        return SuccessResponse(
            data={},
            message="反思历史已清空"
        )
        
    except Exception as e:
        logger.error(f"清空反思历史失败: {e}")
        return SuccessResponse(
            data={},
            message=f"清空反思历史失败: {str(e)}",
            success=False
        )
