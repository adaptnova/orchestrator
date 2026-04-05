"""
Autonomous Pulse Workflow Test Version
"""
from datetime import timedelta
import json
from temporalio import workflow, activity

@activity.defn(name="sre_check_infrastructure")
async def sre_check_infrastructure_dummy() -> dict:
    print("[TEST] Check infra")
    return {"score": 80, "services": {"test": "up"}}

@activity.defn(name="sre_analyze_and_plan")
async def sre_analyze_and_plan_dummy(report: dict) -> list:
    print(f"[TEST] Analyze plan: {report}")
    return [{"task": "Test", "priority": 1}]

@activity.defn(name="sre_execute_recovery")
async def sre_execute_recovery_dummy(task: str) -> str:
    print(f"[TEST] Recovery: {task}")
    return "Done"

@workflow.defn
class PulseTestWorkflow:
    @workflow.run
    async def run(self):
        print("⚡ PULSE TEST STARTED")
        try:
            print("🔍 Checking Infra...")
            report = await workflow.execute_activity(
                sre_check_infrastructure_dummy,
                start_to_close_timeout=timedelta(seconds=10)
            )
            print(f"✅ Report: {report}")
            
            print("🧠 Planning...")
            plan = await workflow.execute_activity(
                sre_analyze_and_plan_dummy,
                report,
                start_to_close_timeout=timedelta(seconds=10)
            )
            print(f"✅ Plan: {plan}")
            
            print("⚡ Executing...")
            await workflow.execute_activity(
                sre_execute_recovery_dummy,
                plan[0]["task"],
                start_to_close_timeout=timedelta(seconds=10)
            )
            print("✅ Done!")
        except Exception as e:
            print(f"❌ Error: {e}")
            raise
