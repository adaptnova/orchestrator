"""
OrchOps Intent API

The canonical interface between NovaOps and OrchOps.
NovaOps expresses intent. OrchOps executes intent.

Endpoints:
- POST /orch/intent - Request orchestration actions
- POST /orch/signal - Mid-flight influence
- GET /orch/state   - Read-only visibility
"""

import asyncio
import logging
import os
from dataclasses import dataclass
from datetime import timedelta
from typing import Any, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from temporalio.client import Client

# Configure logging
logging.basicConfig(
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO")),
)
logger = logging.getLogger("orchops.intent_api")

app = FastAPI(
    title="OrchOps Intent API",
    description="Orchestration Operations - Intent to Execution Bridge",
    version="0.1.0",
)

# Global Temporal client
_temporal_client: Optional[Client] = None


async def get_temporal_client() -> Client:
    """Get or create Temporal client connection."""
    global _temporal_client
    if _temporal_client is None:
        host = os.getenv("TEMPORAL_HOST", "localhost")
        port = os.getenv("TEMPORAL_PORT", "7233")
        _temporal_client = await Client.connect(f"{host}:{port}")
        logger.info(f"Connected to Temporal at {host}:{port}")
    return _temporal_client


# ============================================================================
# Request/Response Models
# ============================================================================


class IntentRequest(BaseModel):
    """Request to start an orchestration action."""

    action: str  # e.g., "start_workflow", "execute_activity"
    workflow_type: Optional[str] = None
    workflow_id: Optional[str] = None
    task_queue: Optional[str] = None
    input: Optional[dict] = None
    source: Optional[str] = None  # Nova identifier


class IntentResponse(BaseModel):
    """Response from intent submission."""

    status: str  # "accepted", "rejected", "pending"
    workflow_id: Optional[str] = None
    run_id: Optional[str] = None
    message: Optional[str] = None


class SignalRequest(BaseModel):
    """Request to signal a running workflow."""

    workflow_id: str
    signal_name: str
    signal_input: Optional[dict] = None
    source: Optional[str] = None  # Nova identifier


class SignalResponse(BaseModel):
    """Response from signal submission."""

    status: str  # "sent", "rejected"
    message: Optional[str] = None


class StateQuery(BaseModel):
    """Query for workflow state."""

    workflow_id: str
    run_id: Optional[str] = None
    query_type: Optional[str] = None


class StateResponse(BaseModel):
    """Response with workflow state."""

    workflow_id: str
    status: str  # "running", "completed", "failed", "cancelled"
    result: Optional[Any] = None
    error: Optional[str] = None


# ============================================================================
# Endpoints
# ============================================================================


@app.post("/orch/intent", response_model=IntentResponse)
async def submit_intent(request: IntentRequest) -> IntentResponse:
    """
    Submit an orchestration intent.

    NovaOps calls this to request workflow execution.
    OrchOps translates intent into Temporal SDK calls.
    """
    logger.info(f"Intent received: action={request.action}, source={request.source}")

    try:
        client = await get_temporal_client()

        if request.action == "start_workflow":
            if not request.workflow_type:
                raise HTTPException(400, "workflow_type required for start_workflow")

            # Generate workflow ID if not provided
            workflow_id = request.workflow_id or f"orchops-{request.workflow_type}-{id(request)}"
            task_queue = request.task_queue or os.getenv("DEFAULT_TASK_QUEUE", "orchops-default-queue")

            # Start the workflow
            handle = await client.start_workflow(
                request.workflow_type,
                request.input or {},
                id=workflow_id,
                task_queue=task_queue,
            )

            logger.info(f"Workflow started: {workflow_id}, run_id={handle.result_run_id}")

            return IntentResponse(
                status="accepted",
                workflow_id=workflow_id,
                run_id=handle.result_run_id,
                message=f"Workflow {request.workflow_type} started",
            )

        else:
            return IntentResponse(
                status="rejected",
                message=f"Unknown action: {request.action}",
            )

    except Exception as e:
        logger.error(f"Intent failed: {e}")
        return IntentResponse(status="rejected", message=str(e))


@app.post("/orch/signal", response_model=SignalResponse)
async def submit_signal(request: SignalRequest) -> SignalResponse:
    """
    Submit a signal to a running workflow.

    Used for mid-flight influence from NovaOps.
    All signals pass through SignalGovernance (TODO).
    """
    logger.info(f"Signal received: workflow={request.workflow_id}, signal={request.signal_name}")

    try:
        client = await get_temporal_client()
        handle = client.get_workflow_handle(request.workflow_id)

        await handle.signal(request.signal_name, request.signal_input)

        logger.info(f"Signal sent: {request.signal_name} -> {request.workflow_id}")

        return SignalResponse(status="sent", message=f"Signal {request.signal_name} delivered")

    except Exception as e:
        logger.error(f"Signal failed: {e}")
        return SignalResponse(status="rejected", message=str(e))


@app.get("/orch/state/{workflow_id}", response_model=StateResponse)
async def get_state(workflow_id: str, run_id: Optional[str] = None) -> StateResponse:
    """
    Get workflow state (read-only).

    Used by NovaOps and PMOps for visibility.
    """
    logger.info(f"State query: workflow={workflow_id}")

    try:
        client = await get_temporal_client()
        handle = client.get_workflow_handle(workflow_id, run_id=run_id)

        # Describe the workflow
        desc = await handle.describe()

        status_map = {
            1: "running",
            2: "completed",
            3: "failed",
            4: "cancelled",
            5: "terminated",
            6: "continued_as_new",
            7: "timed_out",
        }

        status = status_map.get(desc.status, "unknown")

        return StateResponse(
            workflow_id=workflow_id,
            status=status,
            result=None,  # Would need to await result for completed
        )

    except Exception as e:
        logger.error(f"State query failed: {e}")
        return StateResponse(
            workflow_id=workflow_id,
            status="error",
            error=str(e),
        )


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    try:
        client = await get_temporal_client()
        return {"status": "healthy", "temporal": "connected"}
    except Exception as e:
        return {"status": "degraded", "temporal": str(e)}


# ============================================================================
# Main
# ============================================================================

if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("ORCHOPS_CONTROLPLANE_PORT", "27235"))
    logger.info(f"Starting OrchOps ControlPlane on port {port}")
    uvicorn.run(app, host="0.0.0.0", port=port)
