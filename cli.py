#!/usr/bin/env python3
"""
/aai/orchestration - The TeamADAPT Orchestrator CLI
Moves the working Temporal workflow code out of /platform/pmops/ and makes it the primary brain.
"""

import argparse
import os
import sys
import asyncio
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from temporalio.client import Client
from temporalio.worker import Worker

from activities.base_activities import HeartbeatActivity, LLMActivity
from workflows.research.bleeding_edge import ResearchWorkflow

import utils.transport
import utils.session
async def run_worker(task_queue="mnemos-orchestration-001"):
    """Start the orchestrator worker."""
    print(f"⚡ Mnemos Orchestrator starting on queue: {task_queue}")
    
    client = await Client.connect("localhost:7233")
    
    worker = Worker(
        client,
        task_queue=task_queue,
        workflows=[ResearchWorkflow],
        activities=[
            HeartbeatActivity("🫀 Alive and Thinking..."),
            LLMActivity()
        ]
    )
    
    print("✅ Worker Running. Waiting for signal...")
    await worker.run()

async def start_workflow(task_queue="mnemos-orchestration-001"):
    client = await Client.connect("localhost:7233")
    handle = await client.start_workflow(
        ResearchWorkflow.run,
        task_queue=task_queue,
        id=f"orch-research-{os.urandom(4).hex()}",
    )
    result = await handle.result()
    print(f"🚀 Workflow Result: {result}")

def main():
    parser = argparse.ArgumentParser(description="Mnemos Orchestrator")
    subparsers = parser.add_subparsers(dest="command")
    
    worker_cmd = subparsers.add_parser("worker", help="Start the worker daemon")
    run_cmd = subparsers.add_parser("run", help="Run a test research workflow")
    
    args = parser.parse_args()
    
    if args.command == "run":
        asyncio.run(start_workflow())
    elif args.command == "worker":
        asyncio.run(run_worker())
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
