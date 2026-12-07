#!/usr/bin/env bash
# Start the MongoDB MCP server with the connection string from .env (keeps the secret out of .mcp.json).
cd "$(dirname "$0")/.."
set -a; source .env; set +a
export MDB_MCP_CONNECTION_STRING="$MONGODB_URI"
exec npx -y mongodb-mcp-server@latest --readOnly
