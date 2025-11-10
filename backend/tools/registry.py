"""Tool registry for managing agent tools"""

from typing import Dict, Any, List, Callable, Optional
import logging
from dataclasses import dataclass

from app.observability.logger import get_logger

logger = get_logger(__name__)


@dataclass
class Tool:
    """Tool definition"""
    name: str
    description: str
    parameters: Dict[str, Any]
    function: Callable
    enabled: bool = True


class ToolRegistry:
    """Registry for managing agent tools"""

    def __init__(self):
        """Initialize the tool registry"""
        self.tools: Dict[str, Tool] = {}
        logger.info("Tool registry initialized")

    def register_tool(
        self,
        name: str,
        description: str,
        parameters: Dict[str, Any],
        function: Callable,
        enabled: bool = True,
    ) -> None:
        """Register a new tool

        Args:
            name: Tool name
            description: Tool description
            parameters: Tool parameters schema
            function: Tool implementation function
            enabled: Whether the tool is enabled
        """
        tool = Tool(
            name=name,
            description=description,
            parameters=parameters,
            function=function,
            enabled=enabled,
        )
        self.tools[name] = tool
        logger.info(f"Registered tool: {name}")

    def get_tool(self, name: str) -> Optional[Tool]:
        """Get a tool by name

        Args:
            name: Tool name

        Returns:
            Tool instance or None
        """
        return self.tools.get(name)

    def get_tool_declarations(self) -> List[Dict[str, Any]]:
        """Get tool declarations for the model

        Returns:
            List of tool declarations in Google AI format
        """
        declarations = []
        for tool in self.tools.values():
            if tool.enabled:
                declarations.append({
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.parameters,
                })
        return declarations

    async def execute_tool(
        self,
        name: str,
        arguments: Dict[str, Any],
    ) -> Any:
        """Execute a tool

        Args:
            name: Tool name
            arguments: Tool arguments

        Returns:
            Tool execution result

        Raises:
            ValueError: If tool not found or disabled
        """
        tool = self.get_tool(name)
        if not tool:
            raise ValueError(f"Tool not found: {name}")
        if not tool.enabled:
            raise ValueError(f"Tool disabled: {name}")

        logger.info(f"Executing tool: {name} with args: {arguments}")

        try:
            # Execute the tool function
            result = await tool.function(**arguments)
            logger.info(f"Tool {name} executed successfully")
            return result
        except Exception as e:
            logger.error(f"Error executing tool {name}: {e}")
            raise

    def list_tools(self) -> List[str]:
        """List all registered tools

        Returns:
            List of tool names
        """
        return list(self.tools.keys())

    def enable_tool(self, name: str) -> None:
        """Enable a tool

        Args:
            name: Tool name
        """
        if name in self.tools:
            self.tools[name].enabled = True
            logger.info(f"Enabled tool: {name}")

    def disable_tool(self, name: str) -> None:
        """Disable a tool

        Args:
            name: Tool name
        """
        if name in self.tools:
            self.tools[name].enabled = False
            logger.info(f"Disabled tool: {name}")
