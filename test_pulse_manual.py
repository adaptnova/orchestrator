import sys, os, asyncio
sys.path.insert(0, '/aai/orchestration')
sys.path.insert(0, '/adapt/projects/mem/src')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))

from temporalio.client import Client
from temporalio.worker import Worker
from datetime import timedelta

# Wire services
from identity_mas.config import AppConfig
from identity_mas.factory import build_runtime_services_from_config
from identity_mas.temporal.activities import configure_runtime_services

config = AppConfig.from_env_file('/adapt/secrets/db.env').with_overrides(storage_mode='stack')
services = build_runtime_services_from_config(config)
configure_runtime_services(services)

# Import workflow + activities
from autonomous_pulse import AutonomousPulseWorkflow
from sre_diagnostics import sre_check_infrastructure
from sre_actions import sre_run_shell_command
from proactive_planning import sre_analyze_and_plan

async def main():
    print("🔌 Connecting to Temporal...")
    client = await Client.connect('localhost:7233')
    
    print("⚙️ Starting Test Worker...")
    worker = Worker(
        client, task_queue="pulse-manual",
        workflows=[AutonomousPulseWorkflow],
        activities=[sre_check_infrastructure, sre_analyze_and_plan, sre_run_shell_command]
    )
    
    asyncio.create_task(worker.run())
    print("✅ Worker Running.")
    
    print("🚀 Starting Manual Pulse Workflow (60s cycle)...")
    handle = await client.start_workflow(
        AutonomousPulseWorkflow.run,
        id="pulse-manual-integration",
        task_queue="pulse-manual",
        run_timeout=timedelta(minutes=5)
    )
    
    # We know the workflow sleeps for 60s. Let's wait 70s to see the action.
    print("⏳ Waiting 70 seconds for the cycle to run...")
    await asyncio.sleep(70)
    
    print("🔍 Checking status:")
    try:
        status = await handle.describe()
        print(f"Workflow Status: {status.status}")
    except Exception as e:
        print(f"Status error: {e}")

asyncio.run(main())