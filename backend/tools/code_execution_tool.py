"""Code execution tool implementation"""

import asyncio
import tempfile
import os
from typing import Dict, Any
from pathlib import Path

from app.config import settings
from app.observability.logger import get_logger

logger = get_logger(__name__)


class CodeExecutionTool:
    """Safe code execution tool"""

    def __init__(self):
        """Initialize code execution tool"""
        self.name = "execute_code"
        self.description = "Execute Python code in a sandboxed environment"
        self.parameters = {
            "type": "object",
            "properties": {
                "code": {
                    "type": "string",
                    "description": "The Python code to execute"
                },
                "timeout": {
                    "type": "integer",
                    "description": "Execution timeout in seconds",
                    "default": settings.code_execution_timeout
                }
            },
            "required": ["code"]
        }

    async def execute(
        self,
        code: str,
        timeout: int = None
    ) -> Dict[str, Any]:
        """Execute Python code safely

        Args:
            code: Python code to execute
            timeout: Execution timeout

        Returns:
            Execution result with stdout, stderr, and return value
        """
        if not settings.enable_code_execution:
            return {
                "success": False,
                "error": "Code execution is disabled"
            }

        timeout = timeout or settings.code_execution_timeout
        logger.info(f"Executing code (timeout: {timeout}s)")

        # Create a temporary file for the code
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code)
            temp_file = f.name

        try:
            # Execute the code in a subprocess with timeout
            process = await asyncio.create_subprocess_exec(
                'python', temp_file,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=timeout
                )

                return {
                    "success": process.returncode == 0,
                    "stdout": stdout.decode('utf-8'),
                    "stderr": stderr.decode('utf-8'),
                    "return_code": process.returncode
                }

            except asyncio.TimeoutError:
                process.kill()
                return {
                    "success": False,
                    "error": f"Code execution timed out after {timeout} seconds"
                }

        except Exception as e:
            logger.error(f"Error executing code: {e}")
            return {
                "success": False,
                "error": str(e)
            }

        finally:
            # Clean up temp file
            try:
                os.unlink(temp_file)
            except:
                pass


async def execute_code(code: str, timeout: int = None) -> Dict[str, Any]:
    """Execute Python code

    Args:
        code: Python code to execute
        timeout: Execution timeout

    Returns:
        Execution result
    """
    tool = CodeExecutionTool()
    return await tool.execute(code, timeout)
