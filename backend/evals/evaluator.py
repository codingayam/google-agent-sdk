"""Evaluation framework for agent responses"""

from typing import Dict, Any, List, Optional, Callable
import uuid
from datetime import datetime

from app.models import EvalResult
from app.observability.logger import get_logger

logger = get_logger(__name__)


class Evaluator:
    """Framework for evaluating agent responses"""

    def __init__(self):
        """Initialize evaluator"""
        self.test_cases: Dict[str, Dict[str, Any]] = {}
        self.results: List[EvalResult] = []
        self.metrics: Dict[str, Callable] = {}
        logger.info("Evaluator initialized")

    def register_test_case(
        self,
        name: str,
        input_data: Any,
        expected_output: Any,
        eval_fn: Optional[Callable] = None
    ) -> None:
        """Register a test case

        Args:
            name: Test case name
            input_data: Input for the test
            expected_output: Expected output
            eval_fn: Optional custom evaluation function
        """
        self.test_cases[name] = {
            "input": input_data,
            "expected": expected_output,
            "eval_fn": eval_fn
        }
        logger.info(f"Registered test case: {name}")

    def register_metric(
        self,
        name: str,
        metric_fn: Callable
    ) -> None:
        """Register a custom metric

        Args:
            name: Metric name
            metric_fn: Metric calculation function
        """
        self.metrics[name] = metric_fn
        logger.info(f"Registered metric: {name}")

    async def evaluate(
        self,
        test_name: str,
        actual_output: Any
    ) -> EvalResult:
        """Evaluate a test case

        Args:
            test_name: Test case name
            actual_output: Actual output to evaluate

        Returns:
            Evaluation result
        """
        test_case = self.test_cases.get(test_name)
        if not test_case:
            raise ValueError(f"Test case not found: {test_name}")

        logger.info(f"Evaluating test case: {test_name}")

        # Use custom eval function if provided
        if test_case["eval_fn"]:
            passed, score = test_case["eval_fn"](
                test_case["expected"],
                actual_output
            )
        else:
            # Default: exact match
            passed = test_case["expected"] == actual_output
            score = 1.0 if passed else 0.0

        result = EvalResult(
            eval_id=str(uuid.uuid4()),
            test_name=test_name,
            passed=passed,
            score=score,
            expected=test_case["expected"],
            actual=actual_output,
        )

        self.results.append(result)
        logger.info(f"Test {test_name}: {'PASSED' if passed else 'FAILED'} (score: {score})")

        return result

    async def run_eval_suite(
        self,
        agent_fn: Callable
    ) -> Dict[str, Any]:
        """Run all test cases

        Args:
            agent_fn: Function that takes input and returns output

        Returns:
            Evaluation summary
        """
        logger.info(f"Running eval suite with {len(self.test_cases)} tests")

        results = []
        for test_name, test_case in self.test_cases.items():
            try:
                # Run the agent
                actual_output = await agent_fn(test_case["input"])

                # Evaluate
                result = await self.evaluate(test_name, actual_output)
                results.append(result)

            except Exception as e:
                logger.error(f"Error running test {test_name}: {e}")
                results.append(EvalResult(
                    eval_id=str(uuid.uuid4()),
                    test_name=test_name,
                    passed=False,
                    score=0.0,
                    expected=test_case["expected"],
                    actual=f"Error: {str(e)}"
                ))

        # Calculate summary statistics
        total_tests = len(results)
        passed_tests = sum(1 for r in results if r.passed)
        avg_score = sum(r.score for r in results if r.score) / total_tests if total_tests > 0 else 0

        summary = {
            "total_tests": total_tests,
            "passed": passed_tests,
            "failed": total_tests - passed_tests,
            "pass_rate": passed_tests / total_tests if total_tests > 0 else 0,
            "average_score": avg_score,
            "results": results
        }

        logger.info(f"Eval suite complete: {passed_tests}/{total_tests} passed ({summary['pass_rate']:.1%})")

        return summary

    def get_results(
        self,
        test_name: Optional[str] = None
    ) -> List[EvalResult]:
        """Get evaluation results

        Args:
            test_name: Optional filter by test name

        Returns:
            List of results
        """
        if test_name:
            return [r for r in self.results if r.test_name == test_name]
        return self.results

    def clear_results(self) -> None:
        """Clear all results"""
        self.results = []
        logger.info("Cleared all eval results")
