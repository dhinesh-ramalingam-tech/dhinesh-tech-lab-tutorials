#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

# Contains credentials for this local demo cluster. Excluded from source control.
umask 077
kubectl --context=mcp-demo config view --minify --flatten --raw > kubeconfig.local

python3 - <<'PY'
import json
from pathlib import Path

root = Path.cwd()
server = {
    "type": "stdio",
    "command": "npx",
    "args": ["-y", "kubernetes-mcp-server@latest", "--config", str(root / "mcp-config.toml")],
    "env": {"KUBECONFIG": str(root / "kubeconfig.local")},
    "tools": ["*"],
}
Path(".mcp.json").write_text(json.dumps({"mcpServers": {"kubernetes": server}}, indent=2) + "\n")
print("Created .mcp.json with absolute paths for this computer.")
PY
