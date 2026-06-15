# Basecamp Classic MCP

A read-only [Model Context Protocol](https://modelcontextprotocol.io) server for **Basecamp Classic** (Basecamp 2 / BCX). It exposes your projects, to-do lists, to-dos, messages, and people to MCP-compatible clients like Claude Code, Claude Desktop, and others.

> **Note:** This targets the Basecamp Classic API (`https://basecamp.com/<account>/api/v1`) using HTTP Basic auth, not the Basecamp 3 / Basecamp 4 OAuth API.

## Tools

| Tool | Description |
| --- | --- |
| `list_projects` | List active projects (`include_archived=True` to also fetch archived). |
| `get_project` | Get a single project with resource counts. |
| `find_project_by_name` | Fuzzy-search active projects by name when you don't know the ID. |
| `list_todo_lists` | List a project's to-do lists (`completed=True` for completed lists). |
| `get_todo_list` | Get a to-do list with its to-dos, comments, and subscribers. |
| `get_todo` | Get a single to-do item. |
| `list_topics` | List a project's topics (messages, docs, events, uploads, etc.), paginated. |
| `get_message` | Get a message with its full comment thread. |
| `list_people` | List all people on the account. |
| `get_person` | Get a person by ID (or `me` for the authenticated user). |

All tools are read-only — the server never writes to Basecamp.

## Requirements

- Python 3.10+
- A Basecamp Classic account and login credentials

## Setup

```bash
git clone https://github.com/patthewebrat/basecamp-classic-mcp.git
cd basecamp-classic-mcp

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# then edit .env with your credentials
```

### Environment variables

| Variable | Description |
| --- | --- |
| `BC2_ACCOUNT_ID` | Your Basecamp account ID (the number in your Basecamp URL). |
| `BC2_USERNAME` | Your Basecamp login email. |
| `BC2_PASSWORD` | Your Basecamp password. |
| `USER_AGENT` | Identifies your app to Basecamp (required by their API). Include a contact email. |

## Usage

### Claude Code

```bash
claude mcp add basecamp-classic -- /absolute/path/to/venv/bin/python /absolute/path/to/server.py
```

### Claude Desktop / other MCP clients

Add to your MCP config (e.g. `claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "basecamp-classic": {
      "command": "/absolute/path/to/basecamp-classic-mcp/venv/bin/python",
      "args": ["/absolute/path/to/basecamp-classic-mcp/server.py"]
    }
  }
}
```

Credentials are read from the `.env` file next to `server.py`.

## License

MIT
