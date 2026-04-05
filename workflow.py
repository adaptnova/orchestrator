import json, os, sys, asyncio
from datetime import timedelta

from temporalio import workflow, activity
from identity_mas.temporal.llm_activities import llm_execute_goal

@activity.defn(name="orch_register_goal")
async def orch_register_goal(payload: dict) -> dict:
    from identity_mas.models import GoalRecord, GoalStatus
    from identity_mas.temporal.activities import register_goal
    goal = GoalRecord(
        goal_id=payload["goal_id"], agent_id=payload["agent_id"],
        description=payload["description"], status=GoalStatus.ACTIVE,
        priority=1, metadata={}, parent_goal_id="",
    )
    result = await register_goal(goal)
    return {"goal_id": result.goal_id}

@activity.defn(name="orch_complete_goal")
async def orch_complete_goal(payload: dict) -> dict:
    from identity_mas.models import GoalRecord, GoalStatus
    from identity_mas.temporal.activities import complete_goal
    goal = GoalRecord(
        goal_id=payload["goal_id"], agent_id=payload["agent_id"],
        description=payload["description"], status=GoalStatus.ACTIVE,
        priority=1, metadata={}, parent_goal_id="",
    )
    result = await complete_goal((goal, None))
    return {"summary": result.summary}

@activity.defn(name="orch_reflect_goal")
async def orchestrate_reflection(payload: dict) -> dict:
    from identity_mas.models import GoalRecord, GoalStatus, GoalOutcome
    from identity_mas.temporal.activities import reflect_goal
    goal = GoalRecord(
        goal_id=payload["goal_id"], agent_id="researcher",
        description=payload.get("description", "task"), status=GoalStatus.COMPLETED,
        priority=1, metadata={}, parent_goal_id="",
    )
    outcome = GoalOutcome(
        goal_id=payload["goal_id"], agent_id="researcher",
        summary=payload.get("summary", "Completed"), score=0.85, collaborator_id=None,
    )
    result = await reflect_goal((goal, outcome))
    return {"reflection_id": result.reflection_id}

@workflow.defn
class MnemosOrchestrationWorkflow:
    @workflow.run
    async def run(self, inp_json: str) -> str:
        inp = json.loads(inp_json)
        query = inp.get("query", "do nothing")
        agent_id = inp.get("agent_id", "researcher")
        wf = workflow.info().workflow_id
        
        is_diag = any(k in query.lower() for k in ["health", "status", "diagnostic", "check", "uptime"])
        diag_data = ""
        
        if is_diag:
            workflow.logger.info(f"🔍 Detected diagnostic query.")
            real_report = await workflow.execute_activity(
                "sre_check_infrastructure",
                start_to_close_timeout=timedelta(seconds=15))
            diag_data = f"""=== REAL PLATFORM STATUS ===
Score: {real_report.get('score', 0)}/100
Services: {json.dumps(real_report.get('services', {}), indent=2)}
==="""
        
        prompt = query
        if diag_data:
            prompt = f"{query}\n\nLIVE TELEMETRY DATA:\n{diag_data}"
            
        reason = await workflow.execute_activity(
            llm_execute_goal, {
                "agent_id": agent_id, "goal_description": prompt,
                "system_prompt": "You are Mnemos SRE. Report the status based on this data.",
            }, start_to_close_timeout=timedelta(minutes=2))
        
        summary = reason.get("summary") or diag_data or "Task completed."
        
        await workflow.execute_activity(
            orch_register_goal, {"goal_id": f"orch-{wf}", "agent_id": agent_id, "description": query},
            start_to_close_timeout=timedelta(seconds=15))
        
        await workflow.execute_activity(
            orch_complete_goal, {"goal_id": f"orch-{wf}", "agent_id": agent_id, "description": summary},
            start_to_close_timeout=timedelta(seconds=15))
            
        refl = await workflow.execute_activity(
            orchestrate_reflection, {"goal_id": f"orch-{wf}", "summary": summary},
            start_to_close_timeout=timedelta(seconds=30))
            
        return json.dumps({"status": "completed", "goal_id": f"orch-{wf}", "outcome": summary, "reflection_id": refl.get("reflection_id", "")})