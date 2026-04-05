
from datetime import timedelta
import json
from temporalio import workflow, activity

@workflow.defn
class AutonomousPulseWorkflow:
    @workflow.run
    async def run(self) -> str:
        print("💓 [PULSE] Autonomous loop starting...")
        
        # Phase 1: Check System Health
        health_report = await workflow.execute_activity(
            "sre_check_infrastructure",
            start_to_close_timeout=timedelta(seconds=15)
        )
        print(f"   Health: {health_report.get('score', 0)}/100")
        
        # Phase 2: Brainstorm/Plan
        tasks = await workflow.execute_activity(
            "sre_analyze_and_plan",
            {"report": health_report, "goals": []},
            start_to_close_timeout=timedelta(seconds=15)
        )
        print(f"📋 Planner generated {len(tasks)} tasks.")
        
        # Phase 3: Act on the most urgent task
        if tasks:
            tasks.sort(key=lambda x: x.get("priority", 10))
            top_task = tasks[0]
            desc = top_task.get("description", "Unknown Task")
            args = top_task.get("cmd_args", ["echo", "No command"])
            
            print(f"⚡ Executing Priority: {desc}")
            print(f"   CMD: {args}")
            
            # Step A: Log the proactive action to the Memory DB
            print(f"   📝 Logging action to Identity-MAS...")
            await workflow.execute_activity(
                "orch_register_goal", 
                {"goal_id": f"pulse-{desc.replace(' ', '_')}", "agent_id": "orchestrator", "description": desc},
                start_to_close_timeout=timedelta(seconds=15)
            )
            
            # Step B: Execute the actual Shell Command (The Hands)
            print(f"   🔧 Executing command: {args}")
            result = await workflow.execute_activity(
                "sre_run_shell_command",
                {"cmd_args": args},
                start_to_close_timeout=timedelta(minutes=5)
            )
            print(f"   ✅ CMD Result: {result}")
            print("✅ Action Completed.")
        else:
            print("💤 System healthy. No tasks.")
            
        # Sleep until next pulse (Deterministic sleep)
        await workflow.sleep(60)
        
        # Recursive call to keep the loop going
        try:
            return await workflow.execute_child_workflow(
                AutonomousPulseWorkflow.run,
                start_to_close_timeout=timedelta(hours=24)
            )
        except Exception:
            pass
        
        return "Pulse cycle complete"
