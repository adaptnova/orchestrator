#!/usr/bin/env python3
"""Mnemos Autonomous SRE Orchestrator Daemon (Fixed Multi-Worker)"""
import sys, os, asyncio, argparse, json, datetime
from datetime import timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))
sys.path.insert(0, '/adapt/projects/mem/src')
sys.path.insert(0, os.path.dirname(__file__))

# Wire services BEFORE importing workflows
from identity_mas.config import AppConfig
from identity_mas.factory import build_runtime_services_from_config
from identity_mas.temporal.activities import configure_runtime_services
config = AppConfig.from_env_file('/adapt/secrets/db.env').with_overrides(storage_mode='stack')
services = build_runtime_services_from_config(config)
configure_runtime_services(services)

# Imports
from identity_mas.temporal.activities import ALL_ACTIVITIES
from identity_mas.temporal.llm_activities import llm_execute_goal
from workflow import MnemosOrchestrationWorkflow, orch_register_goal, orch_complete_goal, orchestrate_reflection
from sre_diagnostics import sre_check_infrastructure
from proactive_planning import sre_analyze_and_plan
from sre_actions import sre_run_shell_command
from autonomous_pulse import AutonomousPulseWorkflow

# Activity List
try:
    from activities.base_activities import heartbeat_activity, llm_call_activity, http_request_activity
    ORCH = [heartbeat_activity, llm_call_activity, http_request_activity]
except: ORCH = []

ALL_ACTIVITIES_LIST = [
    *ORCH, *ALL_ACTIVITIES, llm_execute_goal, 
    orchestrate_reflection, orch_register_goal, orch_complete_goal, 
    sre_check_infrastructure, sre_analyze_and_plan, sre_run_shell_command
]

WORKFLOWS = [MnemosOrchestrationWorkflow, AutonomousPulseWorkflow]

async def _daemon():
    from temporalio.client import Client
    from temporalio.worker import Worker
    from temporalio.common import RetryPolicy
    
    client = await Client.connect("localhost:7233")
    
    main_queue = "mnemos-main-001"
    pulse_queue = "mnemos-pulse-001"

    # 1. Start the Pulse Workflow
    pulse_id = f"mnemos-pulse-v3-{datetime.datetime.now().strftime('%H%M%S')}"
    print(f"💓 Starting Autonomous Pulse on queue: {pulse_queue} (ID: {pulse_id})")
    try:
        handle = await client.start_workflow(
            AutonomousPulseWorkflow.run,
            id=pulse_id,
            task_queue=pulse_queue,
            run_timeout=timedelta(days=1),
            retry_policy=RetryPolicy(maximum_attempts=50),
        )
        print(f"✅ Pulse Started: {handle.id}")
    except Exception as e:
        print(f"⚠️ Pulse skipped: {e}")

    # 2. Start Worker 1: Main Queue (for Queries/Manual Tasks)
    w1 = Worker(
        client, 
        task_queue=main_queue, 
        workflows=WORKFLOWS, 
        activities=ALL_ACTIVITIES_LIST
    )
    
    # 3. Start Worker 2: Pulse Queue (for Autonomous Loop)
    w2 = Worker(
        client, 
        task_queue=pulse_queue, 
        workflows=WORKFLOWS, 
        activities=ALL_ACTIVITIES_LIST
    )
    
    print(f"⚡ Mnemos SRE Orchestrator Running. Workers: [{main_queue}, {pulse_queue}]")
    
    # Run both workers concurrently
    await asyncio.gather(w1.run(), w2.run())

def main():
    p = argparse.ArgumentParser(description="Mnemos SRE Orchestrator")
    sub = p.add_subparsers(dest="command")
    sub.add_parser("daemon")
    q = sub.add_parser("query")
    q.add_argument("text"); q.add_argument("--queue", default="mnemos-main-001")
    a = p.parse_args()
    if a.command == "daemon":
        asyncio.run(_daemon())
    elif a.command == "query":
        async def run_query():
            from temporalio.client import Client
            c = await Client.connect("localhost:7233")
            h = await c.start_workflow(
                MnemosOrchestrationWorkflow.run,
                json.dumps({"query": a.text, "agent_id": "researcher"}),
                id=f"unified-{hash(a.text) % 10000:04d}",
                task_queue=a.queue,
                run_timeout=timedelta(minutes=5)
            )
            res = json.loads(await h.result())
            print(f"🚀 STATUS: {res['status']}")
            print(f"📝 OUTCOME: {res['outcome']}")
        asyncio.run(run_query())
    else:
        p.print_help()

if __name__ == "__main__": main()