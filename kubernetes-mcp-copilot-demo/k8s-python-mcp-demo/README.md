# Kubernetes MCP demo: three Python applications

Run three independent Python APIs with synthetic data, diagnose one startup failure through VS Code Copilot, and fix its configuration.

| Application | Endpoint | Initial state |
| --- | --- | --- |
| customers-api | /customers | Healthy |
| orders-api | /orders | Healthy |
| payments-api | /payments | Fails at startup: PAYMENT_PROVIDER is missing |

Each Deployment requests one replica. Python source files are mounted through ConfigMaps into the official `python:3.13-alpine` image. No image builds or pip dependencies are needed. All services also expose `/health`. These are independent mock APIs; payments does not contact a real payment provider.

## 1. Install local prerequisites on macOS

These commands assume Homebrew, VS Code, and a signed-in GitHub Copilot account. If Homebrew is missing, install it from https://brew.sh first. Use a local VS Code window for this demo.

```bash
brew install minikube kubectl node python
```

Minikube needs a container or VM driver. This walkthrough uses Docker Desktop only as Minikube's local runtime. The MCP server runs directly through Node.js.

If Docker Desktop is not installed:

```bash
brew install --cask docker
```

Open Docker Desktop, finish its initial setup, and wait until its engine is running:

```bash
open -a Docker
docker info
```

Verify the command line tools:

```bash
minikube version
kubectl version --client
node --version
npx --version
python3 --version
```

## 2. Create a dedicated local Kubernetes cluster

```bash
minikube start -p mcp-demo --driver=docker --cpus=2 --memory=3072
kubectl --context=mcp-demo get nodes
```

Wait for the node to become Ready. The named profile creates the `mcp-demo` kubeconfig context. All provided commands explicitly select it.

Preload the one base image used by all three applications:

```bash
minikube -p mcp-demo image pull python:3.13-alpine
```

If the image cannot be pulled, resolve the registry/network error before recording; the planned failure is an application startup error, not an image pull failure.

## 3. Open this project

Extract `k8s-python-mcp-demo.zip`, then enter its folder:

```bash
cd k8s-python-mcp-demo
```

Open this folder using VS Code's File > Open Folder. If the `code` command is installed, you can instead run:

```bash
code .
```

## 4. Review the application code

Source files:

- `apps/customers-api.py`: returns two sample customers.
- `apps/orders-api.py`: returns one sample order.
- `apps/payments-api.py`: requires PAYMENT_PROVIDER before starting its HTTP server.

The intentional failure is:

```python
PROVIDER = os.environ.get("PAYMENT_PROVIDER")
if not PROVIDER:
    raise RuntimeError("Missing required environment variable: PAYMENT_PROVIDER")
```

`k8s/deployments.yaml` intentionally omits this variable. Kubernetes repeatedly restarts that container after Python exits. `Recreate` is used for this small demo so updating a Deployment does not intentionally surge a second replica.

## 5. Deploy all three applications

```bash
bash deploy.sh
```

The script creates the namespace, creates a ConfigMap for each application's code, applies three Deployments and three ClusterIP Services, and waits for the two healthy Deployments. It does not wait for payments to become healthy.

The commands inside `deploy.sh` are:

```bash
kubectl --context=mcp-demo apply -f k8s/namespace.yaml

for app in customers-api orders-api payments-api; do
  kubectl --context=mcp-demo -n mcp-demo create configmap "$app-code" \
    --from-file="app.py=apps/$app.py" --dry-run=client -o yaml |
    kubectl --context=mcp-demo -n mcp-demo apply -f -
done

kubectl --context=mcp-demo apply -f k8s/deployments.yaml
kubectl --context=mcp-demo apply -f k8s/services.yaml
```

Watch the namespace:

```bash
kubectl --context=mcp-demo -n mcp-demo get pods -w
```

Press Ctrl+C to stop watching. Once the healthy apps have started, expect:

| Application pod | Ready | Status |
| --- | --- | --- |
| customers-api | 1/1 | Running |
| orders-api | 1/1 | Running |
| payments-api | 0/1 | Error or CrashLoopBackOff |

Pod names have generated suffixes. Payments may briefly display Running during a restart; inspect readiness, restart count, and container state. CrashLoopBackOff is a retry condition, not the root cause.

## 6. Check the healthy APIs

In terminal 1:

```bash
kubectl --context=mcp-demo -n mcp-demo port-forward service/customers-api 8081:80
```

In terminal 2:

```bash
kubectl --context=mcp-demo -n mcp-demo port-forward service/orders-api 8082:80
```

Keep both commands running. In terminal 3:

```bash
curl http://localhost:8081/customers
curl http://localhost:8082/orders
```

The first request returns Asha and Ravi; the second returns order 101.

## 7. Configure Kubernetes MCP

Check that the package can start:

```bash
npx -y kubernetes-mcp-server@latest --help
```

Then generate the local connection configuration:

```bash
bash configure-mcp.sh
```

This exports only the `mcp-demo` cluster context to `kubeconfig.local` and writes `.mcp.json` with absolute paths for your computer. The kubeconfig contains local cluster credentials; it and the generated connection file are gitignored. Re-run this script after moving the folder or recreating the cluster.

`mcp-config.toml` contains:

```toml
read_only = true
toolsets = ["core"]
```

`read_only` filters exposed MCP tools; it does not revoke the underlying identity's Kubernetes RBAC permissions. This walkthrough uses your dedicated local cluster and applies the fix manually in a terminal.

The generated `.mcp.json` uses this structure, with real absolute paths substituted:

```json
{
  "mcpServers": {
    "kubernetes": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "kubernetes-mcp-server@latest", "--config", "/absolute/path/k8s-python-mcp-demo/mcp-config.toml"],
      "env": {
        "KUBECONFIG": "/absolute/path/k8s-python-mcp-demo/kubeconfig.local"
      },
      "tools": ["*"]
    }
  }
}
```

In current VS Code, select Copilot for the chat session, run `Chat: Open Customizations`, and open MCP Servers. Enable/start `kubernetes` and complete the server trust prompt when shown. Confirm its tools are available. Reload the VS Code window if the newly generated configuration is not detected.

Older VS Code installations using editor-managed MCP expect `.vscode/mcp.json` with a top-level `servers` object. Only if your version uses that format, convert the generated definition using:

```bash
python3 - <<'PY'
import json
from pathlib import Path
servers = json.loads(Path('.mcp.json').read_text())['mcpServers']
for server in servers.values():
    server.pop('tools', None)
Path('.vscode').mkdir(exist_ok=True)
Path('.vscode/mcp.json').write_text(json.dumps({'servers': servers}, indent=2) + '\n')
Path('.mcp.json').rename('.mcp.json.disabled')
PY
```

Then use `MCP: List Servers` to start the server in that version. The TOML configuration is shared by both formats.

## 8. Diagnose using Copilot

Use Agent mode where available. To demonstrate MCP explicitly, enable the Kubernetes tools and disable terminal/file tools for this chat when your version permits it. Start a fresh chat so the diagnosis comes from live cluster evidence.

Prompt 1:

> Use only the Kubernetes MCP tools. In namespace mcp-demo, list the pods and report which applications are ready. Do not use terminal commands or local source files, and do not change anything.

Prompt 2:

> Investigate the unhealthy application in namespace mcp-demo. Read its pod details, current or previous container logs, and relevant events through MCP. Explain the root cause and distinguish it from the restart symptom. Do not change anything.

Prompt 3:

> Give me the smallest kubectl command to fix the missing startup configuration for payments-api, using PAYMENT_PROVIDER=demo and context mcp-demo. Explain why it should work, but do not execute it.

Expand the tool calls on screen. The evidence should include:

```text
RuntimeError: Missing required environment variable: PAYMENT_PROVIDER
```

The application exits before its HTTP server starts, leaving its readiness check unsuccessful. Kubernetes restarts it with increasing backoff. Since this is a crashing container, previous-container logs are useful when available; on the very first attempt, use current logs.

Terminal equivalents for rehearsal:

```bash
kubectl --context=mcp-demo -n mcp-demo logs deployment/payments-api --tail=50
kubectl --context=mcp-demo -n mcp-demo logs deployment/payments-api --previous --tail=50
kubectl --context=mcp-demo -n mcp-demo describe pods -l app=payments-api
kubectl --context=mcp-demo -n mcp-demo get events --sort-by=.metadata.creationTimestamp
```

## 9. Fix payments and verify recovery

```bash
kubectl --context=mcp-demo -n mcp-demo set env deployment/payments-api PAYMENT_PROVIDER=demo
kubectl --context=mcp-demo -n mcp-demo rollout status deployment/payments-api --timeout=120s
kubectl --context=mcp-demo -n mcp-demo get pods
```

Or run `bash fix-payments.sh`. After rollout, all three applications should be Ready and Running. Updating the Deployment creates a replacement payments pod; its name changes.

Ask Copilot:

> Use Kubernetes MCP to recheck all three applications in namespace mcp-demo. Confirm their readiness and inspect the new payments pod logs. Has the startup issue been resolved?

In another terminal:

```bash
kubectl --context=mcp-demo -n mcp-demo port-forward service/payments-api 8083:80
```

Then request:

```bash
curl http://localhost:8083/payments
```

Expected JSON:

```json
{"provider": "demo", "payments": [{"id": 501, "status": "paid"}]}
```

## 10. Reset for another recording

Stop the payments port-forward with Ctrl+C, then remove its environment variable:

```bash
bash reset-demo.sh
kubectl --context=mcp-demo -n mcp-demo get pods -w
```

This triggers a fresh failing payments pod. Wait for Error/CrashLoopBackOff before recording. Start a fresh Copilot chat. Old events may remain; ask it to inspect the current pod and current/recent evidence.

If you edit Python files after deployment, run `bash deploy.sh` to update the ConfigMaps, then restart the affected Deployment to reload its code. HTTP servers do not automatically reload source files.

## 11. Clean up when finished

Stop port-forwards and disable/stop this MCP server in VS Code. Remove the demo namespace:

```bash
kubectl --context=mcp-demo delete namespace mcp-demo
```

Stop the dedicated cluster:

```bash
minikube stop -p mcp-demo
```

If you want to remove that entire dedicated local cluster instead:

```bash
minikube delete -p mcp-demo
```

## Troubleshooting

| Symptom | Check |
| --- | --- |
| docker info fails | Start Docker Desktop and finish initial setup. |
| Minikube memory error | Make at least 3 GiB available to the driver, or reduce the profile's memory allocation if appropriate. |
| All pods fail to pull the image | Check registry access and run the image preload command. This is not the intentional fault. |
| kubernetes MCP cannot find npx | Restart VS Code after installing Node, or replace `command` with the output of `command -v npx`. |
| MCP connects to the wrong cluster | Re-run configure-mcp.sh and restart the MCP server. Its KUBECONFIG must reference this folder's kubeconfig.local. |
| payments is already healthy before recording | Run reset-demo.sh to explicitly remove PAYMENT_PROVIDER. Reapplying manifests alone may preserve an environment variable added outside kubectl apply. |
| No previous logs exist | The first container has not restarted yet; read current logs and inspect pod details. |
| Port-forward stops after the payments fix | The pod was replaced. Restart the port-forward. |

## Validation performed

The Python APIs were started locally to check `/health`, their data endpoints, and 404 responses. Payments was checked both without its required variable (expected failure) and with PAYMENT_PROVIDER=demo (expected success). Shell syntax and YAML parsing were checked. This package has not been run against a Kubernetes cluster or a live VS Code MCP connection in the authoring environment.

## References

- https://minikube.sigs.k8s.io/docs/start/
- https://minikube.sigs.k8s.io/docs/drivers/docker/
- https://github.com/containers/kubernetes-mcp-server
- https://github.com/containers/kubernetes-mcp-server/blob/main/docs/configuration.md
- https://code.visualstudio.com/docs/agents/reference/mcp-configuration
- https://hub.docker.com/_/python
