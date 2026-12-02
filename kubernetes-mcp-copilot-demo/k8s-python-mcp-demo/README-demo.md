# Show the initial state briefly:
kubectl --context=mcp-demo -n mcp-demo get pods

# Start by deploying the applications
bash deploy.sh

# Show the state briefly after starting the pods:
kubectl --context=mcp-demo -n mcp-demo get pods

# Setup k8s MCP
npx -y kubernetes-mcp-server@latest

# Ask Copilot about the pods
Use Kubernetes MCP to check namespace mcp-demo.
How many pods are ready and healthy? Show their status
and restart counts.
--------------------------------------------------------------
Are there any problems with these applications?
Investigate unhealthy pods using their details,
events, and container logs.
--------------------------------------------------------------
Why is payments-api crashing?
Show the evidence from its logs and explain the root cause.
--------------------------------------------------------------
How can I fix payments-api?
Give me the smallest kubectl command to resolve the issue.
Use context mcp-demo and namespace mcp-demo.
Do not apply the change yet
--------------------------------------------------------------

# Fix command
kubectl --context mcp-demo -n mcp-demo set env deployment/payments-api PAYMENT_PROVIDER=YOUR_PROVIDER_VALUE

# Check pods
kubectl --context=mcp-demo -n mcp-demo get pods