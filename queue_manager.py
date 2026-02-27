"""
Queue manager for serializing agent execution.
Prevents git conflicts by running one agent at a time.
"""
import asyncio
from typing import Optional, Set
from datetime import datetime
from agent import run_agent_pipeline
from feature_flags import is_enabled


class QueueManager:
    """Manages a queue of work items to process sequentially"""
    
    def __init__(self):
        self.queue: asyncio.Queue = asyncio.Queue()
        self.current_work_item: Optional[int] = None
        self.worker_task: Optional[asyncio.Task] = None
        self.is_running = False
        self.queued_items: Set[int] = set()  # Track queued items for duplicate prevention
        self.current_started_at: Optional[datetime] = None
        self.pipeline_step: Optional[str] = None
    
    async def start(self):
        """Start the queue worker"""
        if self.is_running:
            print("⚠️  Queue worker already running")
            return
        
        self.is_running = True
        self.worker_task = asyncio.create_task(self._worker())
        print("✅ Queue worker started")
    
    async def stop(self):
        """Stop the queue worker"""
        self.is_running = False
        if self.worker_task:
            self.worker_task.cancel()
            try:
                await self.worker_task
            except asyncio.CancelledError:
                pass
        print("🛑 Queue worker stopped")
    
    async def enqueue(self, work_item_id: int) -> dict:
        """
        Add a work item to the processing queue
        
        Returns:
            Dict with status and queue position
        """
        # Check for duplicates if not allowed
        if not is_enabled("queue_behavior", "allow_duplicate_enqueue"):
            if work_item_id in self.queued_items or work_item_id == self.current_work_item:
                print(f"⚠️  Work item #{work_item_id} already in queue or processing, skipping")
                return {
                    "work_item_id": work_item_id,
                    "status": "duplicate",
                    "message": "Already queued or in progress",
                    "timestamp": datetime.now().isoformat()
                }
        
        await self.queue.put(work_item_id)
        self.queued_items.add(work_item_id)
        queue_size = self.queue.qsize()
        
        print(f"📥 Enqueued work item #{work_item_id} (queue size: {queue_size})")
        
        return {
            "work_item_id": work_item_id,
            "status": "queued",
            "position": queue_size,
            "timestamp": datetime.now().isoformat()
        }
    
    def get_status(self) -> dict:
        """Get current queue status"""
        elapsed = None
        if self.current_started_at:
            elapsed = int((datetime.now() - self.current_started_at).total_seconds())
        return {
            "is_running": self.is_running,
            "queue_size": self.queue.qsize(),
            "current_work_item": self.current_work_item,
            "current_started_at": self.current_started_at.isoformat() if self.current_started_at else None,
            "elapsed_seconds": elapsed,
            "pipeline_step": self.pipeline_step,
        }

    def reset(self) -> dict:
        """Force-reset a stuck work item from current processing slot"""
        prev = self.current_work_item
        self.current_work_item = None
        self.current_started_at = None
        self.pipeline_step = None
        # Clear the queued_items set so re-trigger works immediately
        self.queued_items.clear()
        print(f"🔄 Queue reset — cleared stuck work item #{prev}")
        return {
            "reset": True,
            "cleared_work_item": prev,
            "timestamp": datetime.now().isoformat()
        }
    
    async def _worker(self):
        """Worker loop that processes work items sequentially"""
        print("🔄 Queue worker loop started")
        
        while self.is_running:
            try:
                # Wait for next work item (with timeout to check is_running periodically)
                try:
                    work_item_id = await asyncio.wait_for(
                        self.queue.get(),
                        timeout=1.0
                    )
                except asyncio.TimeoutError:
                    # No item in queue, continue loop
                    continue
                
                # Process work item
                self.current_work_item = work_item_id
                self.current_started_at = datetime.now()
                self.pipeline_step = "starting"
                self.queued_items.discard(work_item_id)  # Remove from queued set
                print(f"\n{'#'*60}")
                print(f"🎯 Processing work item #{work_item_id}")
                print(f"   Queue remaining: {self.queue.qsize()}")
                print(f"{'#'*60}\n")
                
                try:
                    await run_agent_pipeline(work_item_id)
                    print(f"\n✅ Completed work item #{work_item_id}\n")
                except Exception as e:
                    print(f"\n❌ Failed work item #{work_item_id}: {e}\n")
                finally:
                    self.current_work_item = None
                    self.current_started_at = None
                    self.pipeline_step = None
                    self.queue.task_done()
                
            except asyncio.CancelledError:
                print("🛑 Worker cancelled")
                break
            except Exception as e:
                print(f"❌ Unexpected error in worker loop: {e}")
                await asyncio.sleep(1)  # Prevent tight loop on persistent errors


# Global queue manager instance
queue_manager = QueueManager()
