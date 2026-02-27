"""
FastAPI server for Azure DevOps webhook integration.
Receives work item updates and triggers autonomous agent.
"""
from fastapi import FastAPI, Request, HTTPException, status
from fastapi.responses import JSONResponse
from typing import Any, Dict
from contextlib import asynccontextmanager
from config import Config
from queue_manager import queue_manager
from feature_flags import is_enabled, log, feature_flags


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    # Startup
    print("\n" + "="*60)
    print("🚀 DevOps Agent Server Starting...")
    print("="*60)
    print(f"Organization: {Config.DEVOPS_ORG}")
    print(f"Project: {Config.DEVOPS_PROJECT}")
    print(f"Repository: {Config.DEVOPS_REPO_NAME}")
    print(f"Target Branch: {Config.TARGET_BRANCH}")
    print(f"Assigned To: {Config.MY_NAME}")
    print("="*60 + "\n")
    
    # Start queue worker
    await queue_manager.start()
    
    yield
    
    # Shutdown
    print("\n🛑 Shutting down...")
    await queue_manager.stop()


app = FastAPI(
    title="DevOps Autonomous Agent",
    description="Automated development workflow triggered by Azure DevOps webhooks",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    queue_status = queue_manager.get_status()
    
    return {
        "status": "healthy",
        "service": "devops-agent",
        "queue": queue_status,
        "config": {
            "organization": Config.DEVOPS_ORG,
            "project": Config.DEVOPS_PROJECT,
            "assigned_to": Config.MY_NAME
        }
    }


@app.get("/queue")
async def get_queue_status():
    """Get current queue status"""
    return queue_manager.get_status()


@app.post("/webhook/devops")
async def devops_webhook(request: Request):
    """
    Azure DevOps Service Hook endpoint
    
    Filters for:
    - workitem.updated events
    - Work items assigned to MY_NAME
    """
    # Check if workflow is enabled
    if not is_enabled("workflow"):
        log("⏸️  Workflow is disabled via feature flags")
        return {"status": "disabled", "reason": "workflow feature flag is off"}
    
    try:
        # Verify webhook secret if configured
        if Config.WEBHOOK_SECRET:
            provided_secret = request.headers.get("X-Webhook-Secret", "")
            if provided_secret != Config.WEBHOOK_SECRET:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid webhook secret"
                )
        
        # Parse webhook payload
        payload = await request.json()
        
        # Log webhook received
        event_type = payload.get("eventType", "unknown")
        if is_enabled("notifications", "log_webhook_events"):
            print(f"\n📨 Webhook received: {event_type}")
        
        # Filter: only process work item updates
        if event_type != "workitem.updated":
            if is_enabled("notifications", "log_webhook_events"):
                print(f"⏭️  Skipping event type: {event_type}")
            return {"status": "ignored", "reason": "not a work item update"}
        
        # Extract work item details
        resource = payload.get("resource", {})
        work_item_id = resource.get("id")
        
        if not work_item_id:
            if is_enabled("notifications", "log_webhook_events"):
                print("⚠️  No work item ID in payload")
            return {"status": "ignored", "reason": "no work item ID"}
        
        # Check if assigned to me
        fields = resource.get("fields", {})
        assigned_to = fields.get("System.AssignedTo", {})
        
        # Handle both new and old value formats
        if isinstance(assigned_to, dict):
            assignee_name = assigned_to.get("newValue", {}).get("displayName", "")
            if not assignee_name:
                assignee_name = assigned_to.get("displayName", "")
        else:
            assignee_name = str(assigned_to)
        
        if is_enabled("notifications", "log_webhook_events"):
            print(f"👤 Work Item #{work_item_id} assigned to: {assignee_name}")
        
        if Config.MY_NAME.lower() not in assignee_name.lower():
            if is_enabled("notifications", "log_webhook_events"):
                print(f"⏭️  Not assigned to me ({Config.MY_NAME})")
            return {
                "status": "ignored",
                "reason": f"not assigned to {Config.MY_NAME}",
                "assigned_to": assignee_name
            }
        
        # Enqueue work item for processing
        queue_info = await queue_manager.enqueue(work_item_id)
        
        print(f"✅ Work item #{work_item_id} queued for processing")
        
        return {
            "status": "queued",
            "work_item_id": work_item_id,
            "queue_position": queue_info["position"]
        }
        
    except Exception as e:
        print(f"❌ Error processing webhook: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@app.post("/trigger/{work_item_id}")
async def manual_trigger(work_item_id: int, force: bool = False):
    """
    Manual trigger endpoint for testing

    Usage:
      POST http://localhost:8001/trigger/12345          # normal (skips if duplicate)
      POST http://localhost:8001/trigger/12345?force=1  # force-reset then re-queue
    """
    print(f"\n🔧 Manual trigger for work item #{work_item_id}{'  [FORCE]' if force else ''}")

    if force:
        reset_info = queue_manager.reset()
        print(f"🔄 Force reset: cleared #{reset_info['cleared_work_item']}")

    queue_info = await queue_manager.enqueue(work_item_id)

    return {
        "status": queue_info.get("status", "queued"),
        "work_item_id": work_item_id,
        "queue_position": queue_info.get("position"),
        "message": queue_info.get("message", "Work item queued for processing"),
        "forced": force,
    }


@app.post("/admin/reset")
async def admin_reset():
    """
    Force-reset the queue manager — clears stuck current_work_item.
    Use this when a pipeline hangs and you need to re-trigger.

    Usage: POST http://localhost:8001/admin/reset
    """
    result = queue_manager.reset()
    return result


@app.get("/")
async def root():
    """Root endpoint with API documentation"""
    return {
        "service": "DevOps Autonomous Agent",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "queue_status": "/queue",
            "webhook": "/webhook/devops",
            "manual_trigger": "/trigger/{work_item_id}",
            "force_trigger": "/trigger/{work_item_id}?force=1",
            "admin_reset": "/admin/reset",
            "docs": "/docs"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
