"""Autonomous planning system for complex tasks"""

from typing import Dict, Any, List, Optional
import uuid
from datetime import datetime

from app.models import Plan, PlanStep
from app.observability.logger import get_logger
import google.generativeai as genai

logger = get_logger(__name__)


class Planner:
    """Autonomous task planner"""

    def __init__(self, model_name: str = "gemini-1.5-pro"):
        """Initialize planner

        Args:
            model_name: Model to use for planning
        """
        self.model_name = model_name
        self.plans: Dict[str, Plan] = {}
        logger.info(f"Planner initialized with model: {model_name}")

    async def create_plan(
        self,
        goal: str,
        available_tools: List[str],
        context: Optional[Dict[str, Any]] = None
    ) -> Plan:
        """Create a plan for achieving a goal

        Args:
            goal: The goal to achieve
            available_tools: List of available tools
            context: Additional context

        Returns:
            Generated plan
        """
        logger.info(f"Creating plan for goal: {goal}")

        # Use LLM to generate plan
        model = genai.GenerativeModel(self.model_name)

        prompt = f"""
You are an expert task planner. Given a goal and available tools, create a detailed step-by-step plan.

Goal: {goal}

Available Tools: {', '.join(available_tools)}

Context: {context or 'None'}

Create a plan with specific steps. For each step, provide:
1. A clear description
2. The action to take (which tool to use)
3. Parameters for the action
4. Any dependencies on previous steps

Format your response as a structured list of steps.
"""

        try:
            response = await model.generate_content_async(prompt)
            plan_text = response.text

            # Parse the response into steps
            # For MVP, create a simple plan structure
            steps = self._parse_plan_steps(plan_text, available_tools)

            plan = Plan(
                plan_id=str(uuid.uuid4()),
                goal=goal,
                steps=steps,
                status="pending",
                current_step=0,
            )

            self.plans[plan.plan_id] = plan
            logger.info(f"Created plan with {len(steps)} steps")

            return plan

        except Exception as e:
            logger.error(f"Error creating plan: {e}")
            # Return a simple fallback plan
            return Plan(
                plan_id=str(uuid.uuid4()),
                goal=goal,
                steps=[
                    PlanStep(
                        step_number=1,
                        description="Analyze the goal",
                        action="analyze",
                        parameters={"goal": goal}
                    )
                ],
                status="pending",
                current_step=0,
            )

    def _parse_plan_steps(
        self,
        plan_text: str,
        available_tools: List[str]
    ) -> List[PlanStep]:
        """Parse plan text into structured steps

        Args:
            plan_text: Plan text from LLM
            available_tools: Available tools

        Returns:
            List of plan steps
        """
        steps = []
        lines = plan_text.strip().split('\n')

        step_number = 1
        for line in lines:
            line = line.strip()
            if line and (line[0].isdigit() or line.startswith('-') or line.startswith('*')):
                # Simple parsing - in production, use more sophisticated parsing
                description = line.lstrip('0123456789.-* ')

                # Try to match with available tools
                action = "execute"
                for tool in available_tools:
                    if tool.lower() in description.lower():
                        action = tool
                        break

                steps.append(PlanStep(
                    step_number=step_number,
                    description=description,
                    action=action,
                    parameters={}
                ))
                step_number += 1

        if not steps:
            # Fallback: create a single step
            steps.append(PlanStep(
                step_number=1,
                description="Execute the goal",
                action="execute",
                parameters={}
            ))

        return steps

    async def execute_plan(
        self,
        plan_id: str,
        tool_registry
    ) -> Dict[str, Any]:
        """Execute a plan

        Args:
            plan_id: Plan ID
            tool_registry: Tool registry for executing actions

        Returns:
            Execution results
        """
        plan = self.plans.get(plan_id)
        if not plan:
            raise ValueError(f"Plan not found: {plan_id}")

        logger.info(f"Executing plan: {plan_id}")

        plan.status = "in_progress"
        results = []

        for step in plan.steps:
            logger.info(f"Executing step {step.step_number}: {step.description}")
            plan.current_step = step.step_number

            try:
                # Execute the step action
                if step.action in tool_registry.list_tools():
                    result = await tool_registry.execute_tool(
                        step.action,
                        step.parameters
                    )
                else:
                    # Skip unknown actions
                    result = {"status": "skipped", "reason": "Tool not available"}

                results.append({
                    "step": step.step_number,
                    "description": step.description,
                    "result": result
                })

            except Exception as e:
                logger.error(f"Error in step {step.step_number}: {e}")
                plan.status = "failed"
                return {
                    "plan_id": plan_id,
                    "status": "failed",
                    "error": str(e),
                    "completed_steps": results
                }

        plan.status = "completed"
        logger.info(f"Plan {plan_id} completed successfully")

        return {
            "plan_id": plan_id,
            "status": "completed",
            "results": results
        }

    def get_plan(self, plan_id: str) -> Optional[Plan]:
        """Get a plan by ID

        Args:
            plan_id: Plan ID

        Returns:
            Plan or None
        """
        return self.plans.get(plan_id)
