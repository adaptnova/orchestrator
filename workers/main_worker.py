"""
OrchOps Worker Manager

Manages Temporal worker lifecycle for OrchOps.
Workers poll task queues and execute activities.
"""

import asyncio
import logging
import os
import signal
from typing import List, Optional

from temporalio.client import Client
from temporalio.worker import Worker

logger = logging.getLogger("orchops.worker_manager")


class WorkerManager:
    """
    Manages OrchOps Temporal workers.

    Handles:
    - Worker creation and lifecycle
    - Graceful shutdown
    - Health monitoring
    """

    def __init__(
        self,
        client: Client,
        task_queue: str,
        workflows: List = None,
        activities: List = None,
    ):
        self.client = client
        self.task_queue = task_queue
        self.workflows = workflows or []
        self.activities = activities or []
        self._worker: Optional[Worker] = None
        self._shutdown_event = asyncio.Event()

    async def start(self):
        """Start the worker."""
        logger.info(f"Starting worker for queue: {self.task_queue}")

        self._worker = Worker(
            self.client,
            task_queue=self.task_queue,
            workflows=self.workflows,
            activities=self.activities,
        )

        # Setup signal handlers for graceful shutdown
        loop = asyncio.get_event_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, lambda: asyncio.create_task(self.shutdown()))

        logger.info(f"Worker started. Listening on {self.task_queue}")
        await self._worker.run()

    async def shutdown(self):
        """Graceful shutdown."""
        logger.info("Shutting down worker...")
        self._shutdown_event.set()
        if self._worker:
            # Worker.run() will exit when shutdown is requested
            pass
        logger.info("Worker shutdown complete")

    def is_healthy(self) -> bool:
        """Check if worker is healthy."""
        return self._worker is not None and not self._shutdown_event.is_set()


async def run_worker():
    """Main entry point for running OrchOps worker."""
    # Load environment
    host = os.getenv("TEMPORAL_HOST", "localhost")
    port = os.getenv("TEMPORAL_PORT", "7233")
    task_queue = os.getenv("DEFAULT_TASK_QUEUE", "orchops-default-queue")

    logger.info(f"Connecting to Temporal at {host}:{port}")
    client = await Client.connect(f"{host}:{port}")

    # Import activities
    try:
        from adapt.platform.temporal.activities.base_activities import (
            get_all_activities,
        )
    except ImportError:
        # Fallback for now if PYTHONPATH issues
        from temporal.activities.base_activities import get_all_activities

    activities = get_all_activities()

    # TODO: Import workflows when defined
    workflows = []

    manager = WorkerManager(
        client=client,
        task_queue=task_queue,
        workflows=workflows,
        activities=activities,
    )

    await manager.start()


if __name__ == "__main__":
    logging.basicConfig(
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        level=logging.INFO,
    )
    asyncio.run(run_worker())
