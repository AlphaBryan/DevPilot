"""
Azure DevOps API client with async HTTP operations.
Handles work items, pull requests, and comments.
"""
import asyncio
import base64
from typing import Optional, Dict, Any
import httpx
from config import Config


class DevOpsClient:
    """Async client for Azure DevOps REST API"""
    
    def __init__(self):
        self.org = Config.DEVOPS_ORG
        self.project = Config.DEVOPS_PROJECT
        self.repo_name = Config.DEVOPS_REPO_NAME
        
        # Encode PAT for Basic auth
        pat_bytes = f":{Config.DEVOPS_PAT}".encode('ascii')
        self.auth_header = f"Basic {base64.b64encode(pat_bytes).decode('ascii')}"
        
        self.base_url = f"https://dev.azure.com/{self.org}/{self.project}"
        self.api_version = "7.1"
    
    def _get_headers(self) -> Dict[str, str]:
        """Get common headers for API requests"""
        return {
            "Authorization": self.auth_header,
            "Content-Type": "application/json",
        }
    
    async def _request_with_retry(
        self, 
        method: str, 
        url: str, 
        max_retries: int = 3,
        **kwargs
    ) -> httpx.Response:
        """Make HTTP request with exponential backoff retry"""
        last_exception = None
        
        for attempt in range(max_retries):
            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    response = await client.request(method, url, **kwargs)
                    response.raise_for_status()
                    return response
            except httpx.HTTPError as e:
                last_exception = e
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt
                    print(f"⚠️  Request failed (attempt {attempt + 1}/{max_retries}), retrying in {wait_time}s...")
                    await asyncio.sleep(wait_time)
                else:
                    print(f"❌ Request failed after {max_retries} attempts")
        
        raise last_exception
    
    async def get_work_item(self, work_item_id: int) -> Dict[str, Any]:
        """
        Retrieve work item details by ID
        
        Returns dict with: id, title, description, acceptance_criteria, assigned_to
        """
        url = (
            f"{self.base_url}/_apis/wit/workitems/{work_item_id}"
            f"?api-version={self.api_version}"
        )
        
        print(f"📥 Fetching work item {work_item_id}...")
        
        try:
            response = await self._request_with_retry(
                "GET", 
                url, 
                headers=self._get_headers()
            )
            data = response.json()
            
            fields = data.get("fields", {})
            
            work_item = {
                "id": work_item_id,
                "title": fields.get("System.Title", ""),
                "description": fields.get("System.Description", ""),
                "acceptance_criteria": fields.get("Microsoft.VSTS.Common.AcceptanceCriteria", ""),
                "assigned_to": fields.get("System.AssignedTo", {}).get("displayName", ""),
                "state": fields.get("System.State", ""),
                "work_item_type": fields.get("System.WorkItemType", ""),
            }
            
            print(f"✅ Fetched work item: {work_item['title']}")
            return work_item
            
        except Exception as e:
            print(f"❌ Failed to fetch work item {work_item_id}: {e}")
            raise
    
    async def update_work_item_state(self, work_item_id: int, state: str) -> None:
        """Update work item state (e.g., 'In Progress', 'Review')"""
        url = (
            f"{self.base_url}/_apis/wit/workitems/{work_item_id}"
            f"?api-version={self.api_version}"
        )
        
        payload = [
            {
                "op": "add",
                "path": "/fields/System.State",
                "value": state
            }
        ]
        
        headers = self._get_headers()
        headers["Content-Type"] = "application/json-patch+json"
        
        print(f"🔄 Updating work item {work_item_id} state to '{state}'...")
        
        try:
            await self._request_with_retry(
                "PATCH",
                url,
                headers=headers,
                json=payload
            )
            print(f"✅ Updated work item state to '{state}'")
            
        except Exception as e:
            print(f"❌ Failed to update work item state: {e}")
            raise
    
    async def comment_work_item(self, work_item_id: int, text: str) -> None:
        """Post a comment on a work item"""
        url = (
            f"{self.base_url}/_apis/wit/workitems/{work_item_id}/comments"
            f"?api-version={self.api_version}"
        )
        
        payload = {
            "text": text
        }
        
        print(f"💬 Posting comment to work item {work_item_id}...")
        
        try:
            await self._request_with_retry(
                "POST",
                url,
                headers=self._get_headers(),
                json=payload
            )
            print(f"✅ Posted comment to work item")
            
        except Exception as e:
            print(f"❌ Failed to post comment: {e}")
            raise
    
    async def create_pull_request(
        self, 
        work_item_id: int,
        title: str, 
        source_branch: str,
        summary: str
    ) -> Dict[str, Any]:
        """
        Create a pull request
        
        Args:
            work_item_id: Work item ID to link
            title: PR title
            source_branch: Source branch name (without refs/heads/)
            summary: PR description/summary
        
        Returns:
            Dict with PR details including pr_id and url
        """
        url = (
            f"https://dev.azure.com/{self.org}/{self.project}/_apis/git/"
            f"repositories/{self.repo_name}/pullrequests?api-version={self.api_version}"
        )
        
        # Ensure branches have proper format
        source_ref = f"refs/heads/{source_branch}"
        target_ref = f"refs/heads/{Config.TARGET_BRANCH}"
        
        payload = {
            "sourceRefName": source_ref,
            "targetRefName": target_ref,
            "title": title,
            "description": summary,
            "workItemRefs": [
                {
                    "id": str(work_item_id)
                }
            ]
        }
        
        print(f"🔀 Creating pull request: {title}...")
        
        try:
            response = await self._request_with_retry(
                "POST",
                url,
                headers=self._get_headers(),
                json=payload
            )
            pr_data = response.json()
            
            pr_info = {
                "pr_id": pr_data.get("pullRequestId"),
                "url": pr_data.get("url"),
                "web_url": f"https://dev.azure.com/{self.org}/{self.project}/_git/{self.repo_name}/pullrequest/{pr_data.get('pullRequestId')}"
            }
            
            print(f"✅ Created pull request #{pr_info['pr_id']}")
            print(f"🔗 URL: {pr_info['web_url']}")
            
            return pr_info
            
        except Exception as e:
            print(f"❌ Failed to create pull request: {e}")
            raise
