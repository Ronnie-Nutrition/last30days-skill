# N8N Integration for last30days

Run last30days research from Telegram via N8N.

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│ Telegram        │────▶│ N8N Workflow    │────▶│ last30days API  │
│ /research topic │     │ (Elest.io)      │     │ (same VPS)      │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                               │
                               ▼
                        ┌─────────────────┐
                        │ Claude API      │
                        │ (Anthropic)     │
                        └─────────────────┘
                               │
                               ▼
                        ┌─────────────────┐
                        │ Telegram        │
                        │ Response        │
                        └─────────────────┘
```

## Setup Instructions

### 1. Deploy the API to Your N8N VPS

SSH into your Elest.io N8N VPS:

```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/last30days-skill.git ~/last30days

# Or copy files manually via scp:
# scp -r /path/to/last30days-skill user@your-vps:~/last30days

# Run installer
cd ~/last30days/n8n-integration
chmod +x install.sh
./install.sh
```

### 2. Configure API Keys

Create `~/.config/last30days/.env`:

```bash
nano ~/.config/last30days/.env
```

Add your keys:

```
OPENAI_API_KEY=sk-your-openai-key
XAI_API_KEY=xai-your-xai-key
```

### 3. Start the API Service

```bash
# Enable and start
systemctl --user daemon-reload
systemctl --user enable last30days-api
systemctl --user start last30days-api

# Check it's running
curl http://localhost:5050/health
# Should return: {"status":"ok","service":"last30days-api"}
```

### 4. Import N8N Workflow

1. Open your N8N instance
2. Go to **Workflows** → **Import from File**
3. Select `n8n-workflow.json`
4. Update credentials:
   - Click each Telegram node → Set your Telegram Bot credentials
   - Click the Claude Synthesis node → Set your Anthropic API credentials
5. If your API runs on a different port, update the HTTP Request node URL

### 5. Activate the Workflow

Toggle the workflow to **Active** in N8N.

## Usage

Send a message to your Telegram bot:

```
/research prompting tips for Midjourney
```

Options:
- `/research [topic]` - Default depth
- `/research [topic] --quick` - Faster, fewer results
- `/research [topic] --deep` - More comprehensive

## API Endpoints

### `GET /health`
Health check.

### `POST /research`
Run research and return raw results.

```json
{
  "topic": "your topic here",
  "format": "compact",
  "depth": "default",
  "sources": "auto"
}
```

### `POST /research/with-synthesis`
Run research and return results + a synthesis prompt for Claude.

```json
{
  "topic": "your topic here",
  "depth": "default"
}
```

Returns:
```json
{
  "success": true,
  "topic": "...",
  "research": "... raw research ...",
  "synthesis_prompt": "... ready for Claude API ..."
}
```

## Troubleshooting

### API not responding
```bash
# Check service status
systemctl --user status last30days-api

# Check logs
journalctl --user -u last30days-api -f
```

### Missing API keys
```bash
# Verify keys exist
cat ~/.config/last30days/.env
```

### Test API manually
```bash
curl -X POST http://localhost:5050/research \
  -H "Content-Type: application/json" \
  -d '{"topic": "AI news", "depth": "quick"}'
```
