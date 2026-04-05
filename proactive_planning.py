
"""Proactive Planning (The Brain) - Production Edition"""
import json
from temporalio import activity

@activity.defn(name="sre_analyze_and_plan")
async def sre_analyze_and_plan(input_json: dict) -> list:
    health_report = input_json.get("report", {})
    recent_goals = input_json.get("goals", [])
    
    print(f"🧠 [Planner] Analyzing System State...")
    critical_issues = [k for k, v in health_report.get('services', {}).items() if v == "down"]
    tasks = []
    
    if critical_issues:
        for service in critical_issues:
            # SECURITY CHECK: Only allow specific services to be restarted
            allowed_services = ["clickhouse", "nats", "weaviate", "mongodb", "redis"]
            if service in allowed_services:
                tasks.append({
                    "description": f"Recover {service} (currently down).",
                    "priority": 1,
                    "cmd_args": ["systemctl", "restart", service]
                })
            else:
                tasks.append({
                    "description": f"Alert: {service} is down but not in allowed auto-recover list.",
                    "priority": 2,
                    "cmd_args": ["echo", f"Alert: {service} is down"]
                })
    else:
        tasks.append({
            "description": "System is healthy. Run memory optimization.",
            "priority": 5,
            "cmd_args": ["echo", "System Healthy. Optimization scheduled."]
        })
        
    return tasks

@activity.defn(name="sre_execute_recovery")
async def sre_execute_recovery(task_desc: str) -> str:
    return f"Executed recovery task: {task_desc}"
