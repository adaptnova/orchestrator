"""
Base Activity Classes for OrchOps ExecutionSchedulers

All activities executed by OrchOps workers inherit from these base classes.
Activities contain all side-effect code (LLM calls, I/O, network).
"""

import logging
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import timedelta
from typing import Any, Generic, TypeVar

from temporalio import activity

logger = logging.getLogger("orchops.activities")

# Type variables for activity input/output
InputT = TypeVar("InputT")
OutputT = TypeVar("OutputT")


@dataclass
class ActivityContext:
    """Context passed to all activities."""

    task_queue: str
    workflow_id: str
    workflow_run_id: str
    activity_id: str
    attempt: int


def get_activity_context() -> ActivityContext:
    """Get current activity context from Temporal."""
    info = activity.info()
    return ActivityContext(
        task_queue=info.task_queue,
        workflow_id=info.workflow_id,
        workflow_run_id=info.workflow_run_id,
        activity_id=info.activity_id,
        attempt=info.attempt,
    )


# ============================================================================
# Base Activity Decorators and Classes
# ============================================================================


class BaseActivity(ABC, Generic[InputT, OutputT]):
    """
    Abstract base class for OrchOps activities.

    Subclass this to create type-safe activities with:
    - Automatic logging
    - Error handling
    - Heartbeating for long-running operations
    """

    @abstractmethod
    async def execute(self, input: InputT) -> OutputT:
        """Execute the activity logic. Override this."""
        pass

    async def run(self, input: InputT) -> OutputT:
        """Run the activity with logging and error handling."""
        ctx = get_activity_context()
        logger.info(
            f"Activity start: {self.__class__.__name__} "
            f"(workflow={ctx.workflow_id}, attempt={ctx.attempt})"
        )

        try:
            result = await self.execute(input)
            logger.info(f"Activity complete: {self.__class__.__name__}")
            return result
        except Exception as e:
            logger.error(f"Activity failed: {self.__class__.__name__} - {e}")
            raise


# ============================================================================
# Common Activity Implementations
# ============================================================================


@activity.defn
async def heartbeat_activity(message: str) -> str:
    """Simple heartbeat activity for testing."""
    logger.info(f"Heartbeat: {message}")
    return f"heartbeat: {message}"


@activity.defn
async def llm_call_activity(prompt: str) -> str:
    """
    Activity for LLM calls.

    All LLM interactions must go through activities to maintain
    workflow determinism.
    """
    # This is a placeholder - actual implementation would use the configured LLM
    logger.info(f"LLM call activity: prompt length={len(prompt)}")

    # Import here to avoid issues if pydantic-ai not installed
    try:
        from pydantic_ai import Agent

        model = os.getenv("DEFAULT_MODEL", "openai:gpt-4o-mini")
        agent = Agent(model)
        result = await agent.run(prompt)
        return result.data
    except ImportError:
        logger.warning("pydantic-ai not available, returning mock response")
        return f"[MOCK LLM RESPONSE] Received: {prompt[:100]}..."


@activity.defn
async def http_request_activity(
    url: str, method: str = "GET", body: dict = None
) -> dict:
    """
    Activity for HTTP requests.

    External HTTP calls must be activities (side effects).
    """
    import aiohttp

    logger.info(f"HTTP {method} {url}")

    async with aiohttp.ClientSession() as session:
        async with session.request(method, url, json=body) as response:
            return {
                "status": response.status,
                "body": await response.text(),
            }


# ============================================================================
# Activity Registry
# ============================================================================

# Register all activities for worker import
ORCHOPS_ACTIVITIES = [
    heartbeat_activity,
    llm_call_activity,
    http_request_activity,
]


def get_all_activities():
    """Get all registered activities for worker setup."""
    return ORCHOPS_ACTIVITIES
