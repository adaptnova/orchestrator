import sys, os, asyncio
sys.path.insert(0, '/aai/orchestration')
sys.path.insert(0, '/adaptive/orchestration/src')
sys.path.insert(0, '/adapt/projects/mem/src')

from temporalio.client import Client
from temporalio.worker import Worker
from temporalio.common import RetryPolicy
from datetime import timedelta

print("1. Wiring services...")
try:
    from identity_mas.config import AppConfig
    from identity_mas.factory import build_runtime_services_from_config
    from identity_mas.temporal.activities import configure_runtime_services
    config = AppConfig.from_env_file('/adapt/secrets/db.env').with_overrides(storage_mode='stack')
    services = build_runtime_services_from_config(config)
    configure_runtime_services(services)
except Exception as e:
    print(f"Services Error: {e}")

print("2. Importing Pulse Workflow...")
from autonomous_pulse import AutonomousPulseWorkflow
from sre_diagnostics import sre_check_infrastructure
from proactive_planning import sre_analyze_and_plan, sre_execute_recovery
print("3. Imports OK")

async def main():
    print("4. Connecting to Temporal...")
    client = await Client.connect('localhost:7233')
    
    print("5. Starting Worker...")
    worker = Worker(
        client, task_queue="pulse-manual-001",
        workflows=[AutonomousPulseWorkflow],
        activities=[sre_check_infrastructure, sre_analyze_and_plan, sre_execute_recovery]
    )
    
    asyncio.create_task(worker.run())
    print("6. Worker Created")
    
    print("7. Starting Workflow...")
    try:
        import uuid
        handle = await client.start_workflow(
            AutonomousPulseWorkflow.run,
            id=f"pulse-manual-{uuid.uuid4().hex[:6]}",
            task_queue="pulse-manual-001",
            run_timeout=timedelta(minutes=5)
        )
        print(f"8. Workflow {handle.id} started")
        await handle.result()
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

asyncio.run(main())