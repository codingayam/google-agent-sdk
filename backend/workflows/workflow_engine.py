"""Workflow execution engine"""

from typing import Dict, Any, List, Callable, Optional
from dataclasses import dataclass
import asyncio
import logging

from app.models import WorkflowDefinition, WorkflowStep
from app.observability.logger import get_logger

logger = get_logger(__name__)


@dataclass
class WorkflowExecutionContext:
    """Workflow execution context"""
    workflow_id: str
    current_step: int
    results: Dict[str, Any]
    errors: List[str]


class WorkflowEngine:
    """Engine for executing multi-step workflows"""

    def __init__(self, tool_registry):
        """Initialize workflow engine

        Args:
            tool_registry: Tool registry for executing workflow steps
        """
        self.tool_registry = tool_registry
        self.workflows: Dict[str, WorkflowDefinition] = {}
        self.callbacks: Dict[str, List[Callable]] = {}
        logger.info("Workflow engine initialized")

    def register_workflow(self, workflow: WorkflowDefinition) -> None:
        """Register a workflow

        Args:
            workflow: Workflow definition
        """
        self.workflows[workflow.workflow_id] = workflow
        logger.info(f"Registered workflow: {workflow.workflow_id}")

    def register_callback(
        self,
        event: str,
        callback: Callable
    ) -> None:
        """Register a callback for workflow events

        Args:
            event: Event name (step_start, step_complete, step_error, workflow_complete)
            callback: Callback function
        """
        if event not in self.callbacks:
            self.callbacks[event] = []
        self.callbacks[event].append(callback)
        logger.info(f"Registered callback for event: {event}")

    async def _trigger_callbacks(
        self,
        event: str,
        context: WorkflowExecutionContext,
        data: Optional[Dict[str, Any]] = None
    ) -> None:
        """Trigger callbacks for an event

        Args:
            event: Event name
            context: Execution context
            data: Event data
        """
        if event in self.callbacks:
            for callback in self.callbacks[event]:
                try:
                    await callback(context, data or {})
                except Exception as e:
                    logger.error(f"Error in callback for {event}: {e}")

    async def execute_workflow(
        self,
        workflow_id: str,
        initial_inputs: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Execute a workflow

        Args:
            workflow_id: Workflow ID
            initial_inputs: Initial inputs for the workflow

        Returns:
            Workflow execution results
        """
        workflow = self.workflows.get(workflow_id)
        if not workflow:
            raise ValueError(f"Workflow not found: {workflow_id}")

        if not workflow.enabled:
            raise ValueError(f"Workflow disabled: {workflow_id}")

        logger.info(f"Executing workflow: {workflow_id}")

        # Create execution context
        context = WorkflowExecutionContext(
            workflow_id=workflow_id,
            current_step=0,
            results=initial_inputs or {},
            errors=[]
        )

        # Execute steps in order
        for i, step in enumerate(workflow.steps):
            context.current_step = i
            logger.info(f"Executing step {i+1}/{len(workflow.steps)}: {step.name}")

            # Check dependencies
            if step.dependencies:
                for dep in step.dependencies:
                    if dep not in context.results:
                        error_msg = f"Missing dependency: {dep}"
                        context.errors.append(error_msg)
                        logger.error(error_msg)
                        raise ValueError(error_msg)

            # Trigger step_start callbacks
            await self._trigger_callbacks("step_start", context, {
                "step": step.name,
                "step_number": i + 1
            })

            try:
                # Execute the step using the tool
                result = await self.tool_registry.execute_tool(
                    step.tool,
                    step.parameters
                )

                # Store result
                context.results[step.step_id] = result

                # Trigger step_complete callbacks
                await self._trigger_callbacks("step_complete", context, {
                    "step": step.name,
                    "result": result
                })

            except Exception as e:
                error_msg = f"Error in step {step.name}: {str(e)}"
                context.errors.append(error_msg)
                logger.error(error_msg)

                # Trigger step_error callbacks
                await self._trigger_callbacks("step_error", context, {
                    "step": step.name,
                    "error": error_msg
                })

                raise

        # Trigger workflow_complete callbacks
        await self._trigger_callbacks("workflow_complete", context, {
            "total_steps": len(workflow.steps)
        })

        logger.info(f"Workflow {workflow_id} completed successfully")

        return {
            "workflow_id": workflow_id,
            "status": "completed",
            "results": context.results,
            "errors": context.errors
        }

    def get_workflow(self, workflow_id: str) -> Optional[WorkflowDefinition]:
        """Get a workflow definition

        Args:
            workflow_id: Workflow ID

        Returns:
            Workflow definition or None
        """
        return self.workflows.get(workflow_id)

    def list_workflows(self) -> List[str]:
        """List all registered workflows

        Returns:
            List of workflow IDs
        """
        return list(self.workflows.keys())
