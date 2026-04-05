
#!/usr/bin/env python3
"""Test Pulse Workflow Execution"""
import sys, os, asyncio
sys.path.insert(0, '/aai/orchestration/src')
sys.path.insert(0, '/aai/orchestration')
sys.path.insert(0, '/adapt/projects/mem/src')

from temporalio.client import Client
from temporalio.worker import Worker
from temporalio.common import RetryPolicy
from datetime import timedelta

# Wire services
try:
    from identity_mas.config import AppConfig
    from identity_mas.factory import build_runtime_services_from_config
    from identity_mas.temporal.activities import configure_runtime_services
    config = AppConfig.from_env_file('/adapt/secrets/db.env').with_overrides(storage_mode='stack')
    services = build_runtime_services_from_config(config)
    configure_runtime_services(services)
except Exception as e:
    print(f"Services setup error: {e}")

from autonomous_pulse import AutonomousPulseWorkflow
from sre_diagnostics import sre_check_infrastructure
from proactive_planning import sre_analyze_and_plan, sre_execute_recovery

async def main():
    print("=== Starting Pulse Test ===")
    client = await Client.connect("localhost:7233")
    
    worker = Worker(
        client, 
        task_queue="pulse-test-001",
        workflows=[AutonomousPulseWorkflow],
        activities=[sre_check_infrastructure, sre_analyze_and_plan, sre_execute_recovery]
    )
    
    print(f"🔹 Starting Worker...")
    asyncio.create_task(worker.run())
    
    print(f"🔹 Starting Pulse Workflow...")
    try:
        # Use a unique ID to avoid conflicts
        import uuid
        handle = await client.start_workflow(
            AutonomousPulseWorkflow.run,
            id=f"pulse-test-{uuid.uuid4().hex[:6]}",
            task_queue="pulse-test-001",
            run_timeout=timedelta(minutes=3),
        )
        print(f"🔹 Workflow Handle: {handle.id}")
        
        # Wait for completion (should take ~130 seconds due to 120s sleep)
        # We'll wait 10 seconds to see if it starts, then kill
        import time
        await asyncio.sleep(10)
        status = await handle.describe()
        print(f"🔹 Status: {status.status}")
        
    except Exception as e:
        print(f"❌ Error: {e}")

asyncio.run(main())
