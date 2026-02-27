"""
Feature flags management for DevOps Agent.
Controls which features and workflow steps are enabled.
"""
import json
from pathlib import Path
from typing import Any, Dict, Optional


class FeatureFlags:
    """Centralized feature flag management"""
    
    _instance = None
    _flags: Dict[str, Any] = {}
    _file_path = Path(__file__).parent / ".feature-flags.json"
    
    def __new__(cls):
        """Singleton pattern to ensure single instance"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load_flags()
        return cls._instance
    
    def _load_flags(self) -> None:
        """Load feature flags from JSON file"""
        if not self._file_path.exists():
            print(f"⚠️  Feature flags file not found: {self._file_path}")
            print("⚠️  All features enabled by default")
            self._flags = self._get_default_flags()
            return
        
        try:
            with open(self._file_path, 'r', encoding='utf-8') as f:
                self._flags = json.load(f)
            print(f"✅ Loaded feature flags from {self._file_path.name}")
        except Exception as e:
            print(f"⚠️  Failed to load feature flags: {e}")
            print("⚠️  All features enabled by default")
            self._flags = self._get_default_flags()
    
    def reload(self) -> None:
        """Reload flags from file (useful for runtime changes)"""
        self._load_flags()
    
    def _get_default_flags(self) -> Dict[str, Any]:
        """Default flags when file is not found"""
        return {
            "workflow": {"enabled": True},
            "git_operations": {
                "create_branch": {"enabled": True},
                "pull_before_branch": {"enabled": True},
                "commit_changes": {"enabled": True},
                "push_to_remote": {"enabled": True},
                "cleanup_on_error": {"enabled": True}
            },
            "devops_integration": {
                "update_state_in_progress": {"enabled": True},
                "update_state_review": {"enabled": True},
                "create_pull_request": {"enabled": True},
                "comment_on_success": {"enabled": True},
                "comment_on_error": {"enabled": True},
                "link_work_item_to_pr": {"enabled": True}
            },
            "ai_agent": {"enabled": True, "provider": "claude"},
            "prompt_phases": {
                "use_custom_prompts": {"enabled": True},
                "adapt_for_autonomous": {"enabled": True},
                "require_plan_file": {"enabled": True},
                "require_summary_file": {"enabled": True}
            },
            "validation": {
                "verify_summary_exists": {"enabled": True},
                "verify_git_changes": {"enabled": False}
            },
            "notifications": {
                "log_to_console": {"enabled": True},
                "log_webhook_events": {"enabled": True}
            },
            "queue_behavior": {
                "sequential_processing": {"enabled": True},
                "allow_duplicate_enqueue": {"enabled": False}
            },
            "timeout_overrides": {
                "claude_code_timeout": None
            }
        }
    
    def is_enabled(self, *path: str) -> bool:
        """
        Check if a feature is enabled
        
        Args:
            *path: Nested path to the feature flag
                   e.g., is_enabled("git_operations", "create_branch")
        
        Returns:
            True if enabled, False otherwise
        """
        current = self._flags
        
        for key in path:
            if not isinstance(current, dict):
                return True  # Default to enabled if path doesn't exist
            current = current.get(key, {})
        
        # Handle both {"enabled": true} and direct boolean
        if isinstance(current, dict):
            return current.get("enabled", True)
        return bool(current)
    
    def get(self, *path: str, default: Any = None) -> Any:
        """
        Get a configuration value
        
        Args:
            *path: Nested path to the config value
            default: Default value if not found
        
        Returns:
            Configuration value or default
        """
        current = self._flags
        
        for key in path:
            if not isinstance(current, dict):
                return default
            current = current.get(key)
            if current is None:
                return default
        
        return current
    
    def log(self, message: str, level: str = "info") -> None:
        """
        Conditional logging based on flags
        
        Args:
            message: Message to log
            level: Log level (info, error, debug)
        """
        if self.is_enabled("notifications", "log_to_console"):
            print(message)
    
    def get_summary(self) -> Dict[str, bool]:
        """Get summary of all feature states"""
        summary = {}
        
        def flatten(d: Dict, prefix: str = ""):
            for key, value in d.items():
                if key.startswith("_"):
                    continue
                
                new_key = f"{prefix}.{key}" if prefix else key
                
                if isinstance(value, dict):
                    if "enabled" in value:
                        summary[new_key] = value["enabled"]
                    else:
                        flatten(value, new_key)
        
        flatten(self._flags)
        return summary


# Global instance
feature_flags = FeatureFlags()


# Convenience functions
def is_enabled(*path: str) -> bool:
    """Check if a feature is enabled"""
    return feature_flags.is_enabled(*path)


def get_flag(*path: str, default: Any = None) -> Any:
    """Get a feature flag value"""
    return feature_flags.get(*path, default=default)


def reload_flags() -> None:
    """Reload feature flags from file"""
    feature_flags.reload()


def log(message: str, level: str = "info") -> None:
    """Conditional logging"""
    feature_flags.log(message, level)
