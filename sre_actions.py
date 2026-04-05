"""The Hands."""
import subprocess
from temporalio import activity

# Safe List of commands for autonomous execution
ALLOWED_COMMANDS = ["systemctl", "service", "echo", "df", "free", "ps", "tail"]

@activity.defn(name="sre_run_shell_command")
async def sre_run_shell_command(task: dict) -> str:
    print(f"🔧 SRE Action Executing:")
    args = task.get("cmd_args", ["echo", "No args provided"])
    print(f"   CMD: {args}")
    
    base = args[0]
    if base not in ALLOWED_COMMANDS:
        return f"Security Error: {base} not allowed."
        
    try:
        res = subprocess.run(args, capture_output=True, text=True, timeout=30)
        if res.returncode == 0:
            return f"Success"
        else:
            return f"Error: {res.stderr}"
    except Exception as e:
        return str(e)
