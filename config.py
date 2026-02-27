"""
Configuration management for DevOps Agent.
Loads environment variables and provides configuration access.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Central configuration class"""
    
    # Azure DevOps configuration
    DEVOPS_ORG: str = os.getenv("DEVOPS_ORG", "")
    DEVOPS_PROJECT: str = os.getenv("DEVOPS_PROJECT", "")
    DEVOPS_PAT: str = os.getenv("DEVOPS_PAT", "")
    DEVOPS_REPO_NAME: str = os.getenv("DEVOPS_REPO_NAME", "")
    
    # Repository configuration
    REPO_PATH: str = os.getenv("REPO_PATH", "")
    TARGET_BRANCH: str = os.getenv("TARGET_BRANCH", "develop")
    
    # User configuration
    MY_NAME: str = os.getenv("MY_NAME", "")
    
    # Webhook configuration
    WEBHOOK_SECRET: str = os.getenv("WEBHOOK_SECRET", "")
    
    # Agent configuration
    MAX_AGENT_TIMEOUT: int = int(os.getenv("MAX_AGENT_TIMEOUT", "600"))
    
    @classmethod
    def validate(cls) -> list[str]:
        """Validate required configuration values"""
        errors = []
        
        required_fields = [
            ("DEVOPS_ORG", cls.DEVOPS_ORG),
            ("DEVOPS_PROJECT", cls.DEVOPS_PROJECT),
            ("DEVOPS_PAT", cls.DEVOPS_PAT),
            ("DEVOPS_REPO_NAME", cls.DEVOPS_REPO_NAME),
            ("REPO_PATH", cls.REPO_PATH),
            ("MY_NAME", cls.MY_NAME),
        ]
        
        for field_name, field_value in required_fields:
            if not field_value:
                errors.append(f"Missing required config: {field_name}")
        
        # Validate repo path exists
        if cls.REPO_PATH and not Path(cls.REPO_PATH).exists():
            errors.append(f"REPO_PATH does not exist: {cls.REPO_PATH}")
        
        return errors
    
    @classmethod
    def get_devops_base_url(cls) -> str:
        """Get base URL for Azure DevOps API"""
        return f"https://dev.azure.com/{cls.DEVOPS_ORG}/{cls.DEVOPS_PROJECT}"


# Validate configuration on import
config_errors = Config.validate()
if config_errors:
    print("⚠️  Configuration warnings:")
    for error in config_errors:
        print(f"  - {error}")
    print("Please check your .env file")
