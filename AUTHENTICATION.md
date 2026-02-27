# 🔑 Authentication Configuration

Claude Code CLI supports **2 authentication methods**. Choose the one that best fits your needs.

---

## Option 1: API Key (Recommended for Automation) ✅

**Advantages:**
- ✅ Pay-per-use (no monthly subscription)
- ✅ Budget control via `--max-budget-usd`
- ✅ Perfect for automation/CI/CD
- ✅ Transparent pricing at token level

**Cost:** ~$3 per million input tokens, ~$15 per million output tokens (Claude Sonnet 4)

### Setup Instructions

1. **Get your API key** from [console.anthropic.com](https://console.anthropic.com)
   - Sign up / Log in
   - Go to "API Keys"
   - Click "Create Key"
   - Copy the key (starts with `sk-ant-api03-...`)

2. **Add to .env file:**

```bash
# Uncomment and paste your API key
ANTHROPIC_API_KEY=sk-ant-api03-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

3. **Restart the server:**

```powershell
# The server will auto-detect the API key
python -m uvicorn main:app --reload --port 8000
```

4. **Verify (optional):**

```powershell
# Check if API key is detected
$env:ANTHROPIC_API_KEY
```

---

## Option 2: OAuth via claude.ai (Claude Pro Subscription)

**Advantages:**
- ✅ Unlimited usage (within fair use policy)
- ✅ Fixed cost ($20/month)
- ✅ Includes claude.ai web access

**Cost:** $20/month (Claude Pro subscription)

### Setup Instructions

1. **Subscribe to Claude Pro** at [claude.ai](https://claude.ai)

2. **Authenticate Claude Code CLI:**

```powershell
claude auth login
```

3. **Follow browser authentication flow**

4. **Verify authentication:**

```powershell
claude auth status
```

Expected output:
```json
{
  "loggedIn": true,
  "authMethod": "claude.ai",
  "subscriptionType": "pro"
}
```

---

## Which Method is Active?

When you trigger the agent, you'll see one of these messages:

```
🔑 Using Anthropic API Key (len=108)      ← API Key method
🔑 No API key found, using OAuth authentication  ← OAuth method
```

---

## Troubleshooting

### API Key Not Working

**Symptoms:** Error "Authentication failed" or "Invalid API key"

**Solutions:**
1. Verify the key format (must start with `sk-ant-api03-`)
2. Check for extra spaces/newlines in `.env`
3. Ensure you have credits in your Anthropic Console account
4. Restart the server after adding the key

### OAuth Token Expired

**Symptoms:** Error "loggedIn: false" or "401 Unauthorized"

**Solution:**
```powershell
# Re-authenticate
claude auth logout
claude auth login
```

### Budget Limit (API Key only)

You can set a maximum spend per execution in `.feature-flags.json`:

```json
"claude": {
  "command": "claude",
  "args": ["-p", "{prompt}", "--permission-mode", "bypassPermissions", "--max-budget-usd", "0.50"]
}
```

This limits each agent execution to $0.50 maximum.

---

## Comparison Table

| Feature | API Key | OAuth (Claude Pro) |
|---------|---------|-------------------|
| **Cost Model** | Pay-per-use (~$0.01-0.50/request) | $20/month unlimited |
| **Setup Complexity** | Easy (paste key) | Easy (browser login) |
| **Best For** | Automation, CI/CD, testing | Heavy usage, personal projects |
| **Budget Control** | Precise (`--max-budget-usd`) | Fixed monthly |
| **Token Expiry** | Never (unless revoked) | Periodic re-auth needed |
| **Includes Web Access** | ❌ No | ✅ Yes (claude.ai) |

---

## Recommendation

- **For this project (DevOps automation):** Use **API Key** ✅
  - More predictable costs
  - No token expiration issues
  - Better for long-running automation

- **For personal heavy usage:** Use **OAuth/Claude Pro**
  - Unlimited usage
  - Also get claude.ai web access
  - Fixed monthly budget
