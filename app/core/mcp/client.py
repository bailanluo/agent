"""
文件名: client.py
功能: MCP 客户端，用于连接和调用 MCP 服务器
作者: Agent Team
创建时间: 2025-10-12

MCP (Model Context Protocol) 客户端实现
支持：
- 自动发现 MCP 服务器
- 动态加载工具
- 调用 MCP 工具
"""

import json
import subprocess
import asyncio
from typing import Dict, List, Any, Optional
from pathlib import Path
import uuid

from app.utils.logger import get_logger

logger = get_logger(__name__)


class MCPClient:
    """
    MCP 客户端
    
    功能：
    - 连接到 MCP 服务器
    - 列出可用工具
    - 调用工具
    """
    
    def __init__(self, server_name: str, command: str, args: List[str], env: Optional[Dict[str, str]] = None):
        """
        初始化 MCP 客户端
        
        参数：
            server_name (str): 服务器名称
            command (str): 启动命令
            args (List[str]): 命令参数
            env (Optional[Dict[str, str]]): 环境变量
        """
        self.server_name = server_name
        self.command = command
        self.args = args
        self.env = env or {}
        self.process: Optional[subprocess.Popen] = None
        self.tools_cache: Optional[List[Dict]] = None
        
        logger.info(f"初始化 MCP 客户端: {server_name}")
    
    def start(self):
        """启动 MCP 服务器进程"""
        try:
            import os
            env = os.environ.copy()
            env.update(self.env)
            
            self.process = subprocess.Popen(
                [self.command] + self.args,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env,
                text=True,
                bufsize=1
            )
            
            logger.info(f"MCP 服务器已启动: {self.server_name}")
            
        except Exception as e:
            logger.error(f"启动 MCP 服务器失败: {self.server_name}", error=str(e))
            raise
    
    def stop(self):
        """停止 MCP 服务器进程"""
        if self.process:
            try:
                self.process.terminate()
                self.process.wait(timeout=5)
                logger.info(f"MCP 服务器已停止: {self.server_name}")
            except Exception as e:
                logger.warning(f"停止 MCP 服务器失败: {self.server_name}", error=str(e))
                if self.process:
                    self.process.kill()
    
    def _send_request(self, method: str, params: Optional[Dict] = None) -> Dict:
        """
        发送 JSON-RPC 请求
        
        参数：
            method (str): 方法名
            params (Optional[Dict]): 参数
        
        返回：
            Dict: 响应结果
        """
        if not self.process or self.process.poll() is not None:
            self.start()
        
        request_id = str(uuid.uuid4())
        request = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": method,
            "params": params or {}
        }
        
        try:
            # 发送请求
            request_json = json.dumps(request) + "\n"
            self.process.stdin.write(request_json)
            self.process.stdin.flush()
            
            # 读取响应
            response_line = self.process.stdout.readline()
            if not response_line:
                raise Exception("未收到响应")
            
            response = json.loads(response_line)
            
            if "error" in response:
                raise Exception(f"MCP 错误: {response['error']}")
            
            return response.get("result", {})
            
        except Exception as e:
            logger.error(f"MCP 请求失败: {method}", error=str(e))
            raise
    
    def list_tools(self) -> List[Dict]:
        """
        列出所有可用工具
        
        返回：
            List[Dict]: 工具列表
        """
        if self.tools_cache is not None:
            return self.tools_cache
        
        try:
            result = self._send_request("tools/list")
            tools = result.get("tools", [])
            self.tools_cache = tools
            
            logger.info(
                f"发现 MCP 工具",
                server=self.server_name,
                count=len(tools)
            )
            
            return tools
            
        except Exception as e:
            logger.error(f"列出 MCP 工具失败: {self.server_name}", error=str(e))
            return []
    
    def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Any:
        """
        调用 MCP 工具
        
        参数：
            tool_name (str): 工具名称
            arguments (Dict[str, Any]): 工具参数
        
        返回：
            Any: 工具执行结果
        """
        try:
            result = self._send_request("tools/call", {
                "name": tool_name,
                "arguments": arguments
            })
            
            logger.info(
                "MCP 工具调用成功",
                server=self.server_name,
                tool=tool_name
            )
            
            return result
            
        except Exception as e:
            logger.error(
                f"MCP 工具调用失败: {tool_name}",
                server=self.server_name,
                error=str(e)
            )
            raise
    
    def __enter__(self):
        """上下文管理器进入"""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器退出"""
        self.stop()
    
    def __del__(self):
        """析构函数"""
        self.stop()

