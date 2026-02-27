# DevOps Autonomous Agent

An autonomous development workflow system that automatically implements Azure DevOps work items using Claude Code CLI.

## Overview

This project creates a complete automation pipeline:

```
Azure DevOps Work Item (assigned to you)
    ↓
Webhook → FastAPI Server
    ↓
Git Branch Creation
    ↓
Claude Code CLI (autonomous implementation)
    ↓
Git Commit & Push
    ↓
Pull Request Creation
    ↓
Work Item Comment & State Update
```

## Features

- 🤖 **Autonomous Implementation**: Claude Code analyzes, implements, and self-reviews code changes
- 🔄 **Self-Correction Loop**: Iterative review-fix cycles until code is production-ready (configurable)
- 🎯 **Quality Enforcement**: Mandatory tests, documentation, and convention compliance
- 🔄 **Complete Workflow**: From work item assignment to PR creation, fully automated
- 📋 **Queue Management**: Processes work items sequentially to avoid git conflicts
- ✅ **Self-Review**: Built-in logic and standards review passes before committing
- 🔐 **Secure**: Optional webhook secret validation
- 📊 **Observable**: Health checks and queue status endpoints
- 🎛️ **Configurable**: Feature flags to enable/disable any workflow step

## Feature Flags

Control every aspect of the workflow with `.feature-flags.json`:

```json
{
  "git_operations": {
    "create_branch": {"enabled": true},
    "push_to_remote": {"enabled": true}
  },
  "devops_integration": {
    "create_pull_request": {"enabled": true},
    "comment_on_success": {"enabled": true}
  },
  "ai_agent": {
    "enabled": true,
    "provider": "claude"
  },
  "quality_enforcement": {
    "enabled": true,
    "iterative_review": {
      "enabled": true,
      "max_iterations": 3
    },
    "require_tests": {"enabled": true},
    "enforce_conventions": {"enabled": true}
  }
}
```

**Use cases:**
- 🧪 **Dry-run mode**: Test without modifying Azure DevOps
- 💻 **Local testing**: Execute Claude Code without git operations
- 🔍 **Manual review**: Code locally, push manually after review
- 🚨 **Maintenance**: Disable workflow temporarily

See [FEATURE_FLAGS.md](FEATURE_FLAGS.md) for complete documentation.

## Prerequisites

Before you begin, ensure you have:

- **Python 3.11+** installed
- **Node.js** (for Claude Code CLI)
- **Git** configured with access to your repository
- **Azure DevOps** account with:
  - Personal Access Token (PAT) with Code (Read & Write) and Work Items (Read & Write) permissions
  - A project and repository
- **Claude Code CLI** installed: `npm install -g @anthropic-ai/claude-code`
- **cloudflared** for webhook tunneling (see installation below)

### Installing cloudflared

**macOS:**
```bash
brew install cloudflare/cloudflare/cloudflared
```

**Linux:**
```bash
# Download from: https://github.com/cloudflare/cloudflared/releases
# Example for Linux AMD64:
wget https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64
chmod +x cloudflared-linux-amd64
sudo mv cloudflared-linux-amd64 /usr/local/bin/cloudflared
```

**Windows:**
Download from [cloudflared releases](https://github.com/cloudflare/cloudflared/releases) and add to PATH.

## Installation

1. **Navigate to the project directory:**
   ```bash
   cd DevPilot
   ```

2. **Run the setup script:**
   ```bash
   chmod +x setup.sh start.sh
   ./setup.sh
   ```

3. **Configure environment variables:**
   
   Edit `.env` file with your Azure DevOps details:
   
   ```env
   DEVOPS_ORG=your-org-name
   DEVOPS_PROJECT=your-project-name
   DEVOPS_PAT=your-personal-access-token
   DEVOPS_REPO_NAME=your-repo-name
   REPO_PATH=/absolute/path/to/your/local/repo
   TARGET_BRANCH=develop
   MY_NAME=Your Name
   WEBHOOK_SECRET=optional-secret-token
   MAX_AGENT_TIMEOUT=600
   ```

   **To get your Personal Access Token (PAT):**
   - Go to `https://dev.azure.com/{YOUR_ORG}/_usersSettings/tokens`
   - Click "New Token"
   - Give it a name (e.g., "DevOps Agent")
   - Set expiration date
   - Select scopes:
     - ✅ Code: Read & Write
     - ✅ Work Items: Read & Write
   - Click "Create" and copy the token

## Usage

### Starting the Server

1. **Start the server and tunnel:**
   ```bash
   ./start.sh
   ```

2. **Copy the webhook URL** from the output (looks like `https://xyz.trycloudflare.com/webhook/devops`)

### Configuring Azure DevOps Webhook

1. **Navigate to Service Hooks:**
   - Go to your Azure DevOps project
   - Click on "Project Settings" (bottom left)
   - Under "General", click "Service Hooks"

2. **Create a new subscription:**
   - Click "+ Create subscription"
   - Select "Web Hooks" from the list
   - Click "Next"

3. **Configure the trigger:**
   - **Event type**: Select "Work item updated"
   - **Filters** (optional but recommended):
     - Work item type: Bug, User Story, Task, etc.
     - Area path: Specific area if needed
   - Click "Next"

4. **Configure the action:**
   - **URL**: Paste your webhook URL (from start.sh output)
     - Example: `https://xyz.trycloudflare.com/webhook/devops`
   - **HTTP headers** (optional, if you set WEBHOOK_SECRET):
     - Add header: `X-Webhook-Secret: your-secret-value`
   - Click "Test" to verify connection
   - Click "Finish"

### Testing

#### Manual Testing (without webhook)

You can manually trigger the agent for any work item:

```bash
# Using curl
curl -X POST http://localhost:8000/trigger/12345

# Or using the public URL
curl -X POST https://xyz.trycloudflare.com/trigger/12345
```

Replace `12345` with your actual work item ID.

#### Automatic Testing (with webhook)

1. Create or update a work item in Azure DevOps
2. Assign it to yourself (the name configured in MY_NAME)
3. The agent should automatically start processing it
4. Watch the server logs for progress
5. Check your repo for the new branch and eventually the PR

### Monitoring

**Check server health:**
```bash
curl http://localhost:8000/health
```

**Check queue status:**
```bash
curl http://localhost:8000/queue
```

**View API documentation:**
Open `http://localhost:8000/docs` in your browser (when running locally)

## How It Works

### Agent Workflow

When a work item is assigned to you, the agent:

1. **Fetches work item details** from Azure DevOps API
2. **Updates state** to "In Progress"
3. **Creates a feature branch** (`feature/WI{id}-{title-slug}`)
4. **Generates a comprehensive prompt** with:
   - Project context and stack information
   - Work item details and acceptance criteria
   - Structured phases for implementation
5. **Executes Claude Code CLI** with the prompt
6. **Claude Code autonomously**:
   - Analyzes the codebase structure
   - Reads existing code to understand patterns
   - Creates an implementation plan
   - Implements the feature
   - **Self-correction loop** (if quality_enforcement enabled):
     - Reviews own code critically
     - Identifies issues (logic, conventions, tests)
     - **Immediately fixes** any issues found
     - Re-reviews until production-ready (max 3 iterations)
     - Documents each correction iteration
   - Generates a summary document with iteration details
7. **Commits and pushes** changes to the feature branch
8. **Creates a Pull Request** in Azure DevOps
9. **Comments on the work item** with summary and PR link
10. **Updates state** to "Review"

### Quality Enforcement System (Self-Correction Loop)

When `quality_enforcement.iterative_review` is enabled, Claude Code doesn't just implement and finish - it enters a **self-correction loop** to ensure production-ready code.

**How the loop works:**

1. **Initial Implementation**: Claude implements the feature according to requirements
2. **Critical Self-Review**: Claude re-reads ALL modified code looking for:
   - Logic errors or edge cases not handled
   - Null/undefined reference risks
   - Code not matching existing conventions
   - Missing tests or incomplete test coverage
   - Missing documentation for public APIs
   - Code smells or potential bugs
3. **Immediate Correction**: **If ANY issues are found**, Claude:
   - Fixes them immediately (not just documents them)
   - Re-reads the fixed code
   - Verifies no new issues were introduced
4. **Iteration**: Repeat steps 2-3 until Claude confirms **"no known issues"**
5. **Documentation**: Each iteration is documented in `/tmp/wi_{id}_summary.md`:

```markdown
## Self-Review Iterations

### Iteration 1
- **Issues Found**: 
  - Missing null check in UserService.GetById()
  - Test doesn't cover empty array case
  - Method name doesn't follow PascalCase convention
- **Fixes Applied**:
  - Added null guard with ArgumentNullException
  - Added test case: Should_ReturnEmptyList_When_NoUsers()
  - Renamed getUserData() → GetUserData()

### Iteration 2
- **Issues Found**: 
  - None found - code reviewed and ready
- **Fixes Applied**: N/A

### Final Confidence
✅ Code is production-ready with no known issues
```

**Why this matters:**

- **Before** (passive review): Claude might identify issues but leave them for humans to fix
- **After** (active correction): Claude MUST fix issues before completing - guarantees higher quality

**Configuration:**

```json
{
  "quality_enforcement": {
    "iterative_review": {
      "enabled": true,
      "max_iterations": 3  // Prevents infinite loops
    },
    "require_tests": {"enabled": true},
    "enforce_conventions": {"enabled": true},
    "require_documentation": {"enabled": true}
  }
}
```

**When to disable:**
- Quick prototypes where quality isn't critical
- Trivial changes (typo fixes, simple field additions)
- Emergency hotfixes where speed > perfection

**Recommendation**: ✅ **Keep enabled for production workflows** - the small extra time investment results in significantly higher code quality and fewer PR review cycles.

📄 **See [EXAMPLE_SUMMARY.md](EXAMPLE_SUMMARY.md)** for a real-world example of what the self-correction loop produces.

### Project Structure

```
DevPilot/
├── .github/
│   └── prompts/              # Custom workflow prompts
│       ├── nexkit.implement.prompt.md
│       ├── nexkit.fix-bug.prompt.md
│       └── nexkit.review.prompt.md
├── main.py                   # FastAPI server with webhook endpoint
├── agent.py                  # Agent orchestrator (git + Claude Code)
├── devops_client.py          # Azure DevOps API client
├── prompt_builder.py         # Prompt generation for Claude Code
├── prompt_mapping.json       # Work item type → prompt file mapping
├── feature_flags.py          # Feature flags management system
├── .feature-flags.json       # Feature flags configuration
├── queue_manager.py          # Async queue for serialized processing
├── config.py                 # Configuration management
├── requirements.txt          # Python dependencies
├── setup.sh                  # Installation script
├── start.sh                  # Server startup script
├── .env.example              # Environment variables template
├── .env                      # Your configuration (create from .env.example)
├── .gitignore                # Git ignore rules
├── README.md                 # This file
├── FEATURE_FLAGS.md          # Feature flags documentation
├── PROMPT_MAPPING.md         # Prompt customization guide
└── EXAMPLE_SUMMARY.md        # Example of self-correction loop output
```

## Customizing Prompts

The agent uses sophisticated workflow prompts from your `.github/prompts/` directory. You can customize which prompt is used for each work item type.

### Prompt Mapping Configuration

Edit `prompt_mapping.json` to control prompt selection:

```json
{
  "default_prompt": ".github/prompts/nexkit.implement.prompt.md",
  
  "type_mappings": {
    "Bug": {
      "prompt_file": ".github/prompts/nexkit.fix-bug.prompt.md",
      "description": "Systematic bug fixing workflow"
    },
    "User Story": {
      "prompt_file": ".github/prompts/nexkit.implement.prompt.md",
      "description": "Feature implementation"
    }
  }
}
```

### Default Mappings

| Work Item Type | Prompt Used | Workflow |
|----------------|-------------|----------|
| Bug | `nexkit.fix-bug.prompt.md` | 477-line systematic debugging |
| User Story | `nexkit.implement.prompt.md` | Complete 11-phase implementation |
| Feature | `nexkit.implement.prompt.md` | Feature development workflow |
| Task | `nexkit.implement.prompt.md` | General task implementation |

### Creating Prompt Versions

To create a v2 of your prompts:

1. Create new prompt: `.github/prompts/v2/fix-bug-v2.prompt.md`
2. Update `prompt_mapping.json`:
   ```json
   {
     "type_mappings": {
       "Bug": {
         "prompt_file": ".github/prompts/v2/fix-bug-v2.prompt.md"
       }
     }
   }
   ```
3. Changes take effect immediately (no restart needed)

**Important:** Your original prompt files are never modified. The agent reads them and adapts them in-memory for autonomous execution.

See [PROMPT_MAPPING.md](PROMPT_MAPPING.md) for detailed customization guide.

## Troubleshooting

### "Claude Code CLI not found"

**Solution:** Install Claude Code CLI:
```bash
npm install -g @anthropic-ai/claude-code
```

Verify installation:
```bash
claude --version
```

### "cloudflared not found"

**Solution:** Install cloudflared using the instructions in [Prerequisites](#installing-cloudflared)

### "Failed to fetch work item"

**Possible causes:**
- Invalid Personal Access Token (PAT)
- Incorrect organization or project name
- PAT doesn't have required permissions

**Solution:** 
- Verify your `.env` file settings
- Generate a new PAT with correct permissions
- Check organization and project names in Azure DevOps URL

### "Repository path does not exist"

**Solution:** 
- Ensure REPO_PATH in `.env` points to an existing git repository
- Use absolute path (e.g., `/home/user/projects/my-repo`)
- Verify the path exists: `ls -la $REPO_PATH`

### Webhook not triggering

**Possible causes:**
- Cloudflare tunnel URL changed (happens on restart)
- Webhook secret mismatch
- Work item not assigned to MY_NAME

**Solution:**
- Update the webhook URL in Azure DevOps Service Hooks after restarting
- Verify WEBHOOK_SECRET matches in both .env and Azure DevOps
- Check server logs for incoming webhooks
- Verify MY_NAME exactly matches your display name in Azure DevOps

### Agent timeout

**Solution:**
- Increase MAX_AGENT_TIMEOUT in `.env` (default is 600 seconds)
- For complex work items, consider setting it to 1200 or higher

### Git conflicts

The queue manager processes work items sequentially to prevent conflicts. If you still encounter conflicts:

**Solution:**
- Ensure only one instance of the server is running
- Check queue status: `curl http://localhost:8000/queue`
- Manually resolve any stuck branches in your repository

## API Reference

### Endpoints

- `GET /` - API information
- `GET /health` - Health check and configuration status
- `GET /queue` - Current queue status
- `POST /webhook/devops` - Azure DevOps webhook endpoint (for Service Hooks)
- `POST /trigger/{work_item_id}` - Manual trigger for testing
- `GET /docs` - Interactive API documentation (Swagger UI)

### Webhook Payload

The agent expects Azure DevOps "Work item updated" webhook events with:

```json
{
  "eventType": "workitem.updated",
  "resource": {
    "id": 12345,
    "fields": {
      "System.AssignedTo": {
        "displayName": "Your Name"
      }
    }
  }
}
```

## Security Considerations

- **Never commit `.env` file** - it contains your PAT
- **Use WEBHOOK_SECRET** in production to validate incoming webhooks
- **Restrict PAT permissions** to only what's needed (Code R/W, Work Items R/W)
- **Monitor cloudflared logs** for unauthorized access attempts
- **Consider using Azure DevOps IP ranges** for additional security

## Limitations

- Processes one work item at a time (by design, to avoid git conflicts)
- Requires local git repository with proper access
- Cloudflare tunnel URL changes on restart (requires webhook URL update)
- Claude Code CLI must be properly authenticated

## Future Enhancements

Potential improvements:
- [ ] Support for multiple repositories
- [ ] Parallel processing with separate git clones
- [ ] Persistent tunnel URL (cloudflared named tunnel)
- [ ] Docker containerization
- [ ] Metrics and analytics dashboard
- [ ] Rollback mechanism for failed implementations
- [ ] Integration tests for the agent

## Contributing

This is an autonomous agent template. Feel free to customize:

- **Prompt template** in `prompt_builder.py` for your stack/patterns
- **Work item state transitions** in `agent.py`
- **Queue logic** in `queue_manager.py` for parallel processing
- **Webhook filters** in `main.py` for different event types

## License

MIT License - feel free to use and modify for your needs.

## Support

For issues or questions:

1. Check the [Troubleshooting](#troubleshooting) section
2. Review server logs for detailed error messages
3. Verify configuration in `.env` file
4. Test with manual trigger endpoint first

---

**Made with ❤️ for autonomous development workflows**
