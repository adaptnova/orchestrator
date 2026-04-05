#!/usr/bin/env python3
"""Kill stuck workflows and start fresh Pulse"""
import asyncio, sys, os
sys.path.insert(0, '/aai/orchestration')
sys.path.insert(0, '/aai/orchestration/src')
sys.path.insert(0, '/adapt/projects/mem/src')

from temporalio.client import Client
from temporalio.common import RetryPolicy
from datetime import datetime, timedelta

async def main():
    print("🔌 Connecting to Temporal (Dev Server)...")
    client = await Client.connect("localhost:7233")
    
    # 1. Identify Stale Workflows
    print("\n🔍 Scanning for Workflows...")
    wf_iter = client.list_workflows("WorkflowType='AutonomousPulseWorkflow'")
    async for wf in wf_iter:
        status = wf.status if hasattr(wf, 'status') else 'UNKNOWN'
        print(f"Found: {wf.id} | Status: {str(status)}")
        
        # Try to kill it if it's old or running the wrong code
        if "2026040508" in wf.id or wf.id == "pulse-autonomous-001":
            try:
                await client.terminate_workflow(wf.id, reason="Obsolete")
                print(f"💀 Killed {wf.id}")
            except AttributeError:
                # Old versions of temporalio don't have terminate_workflow on client
                # We can try to signal it to shut down? Or just ignore it.
                # If we can't kill it, we MUST use a NEW ID for the new pulse.
                print(f"⚠️ Cannot kill {wf.id}. Will use new ID.")

    # 2. Start a FRESH Pulse with a unique ID
    print("\n🚀 Starting Fresh Autonomous Pulse...")
    # Use current time to guarantee unique ID and bypass the old code cache
    unique_id = f"mnemos-pulse-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    handle = await client.start_workflow(
        "AutonomousPulseWorkflow",
        args=[],  # No input
        id=unique_id,           # Unique ID to avoid Temporal cache collisions
        task_queue="mnemos-unified-001",       # Must match the worker's queue
        retry_policy=RetryPolicy(maximum_attempts=50),
        run_timeout=timedelta(hours=24),
    )
    print(f"✅ Pulse Started: {handle.id}")

asyncio.run(main())