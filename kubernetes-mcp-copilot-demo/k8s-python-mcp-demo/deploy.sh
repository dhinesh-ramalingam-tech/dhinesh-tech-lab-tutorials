#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

kubectl --context=mcp-demo apply -f k8s/namespace.yaml

for app in customers-api orders-api payments-api; do
  kubectl --context=mcp-demo -n mcp-demo create configmap "$app-code" \
    --from-file="app.py=apps/$app.py" --dry-run=client -o yaml |
    kubectl --context=mcp-demo -n mcp-demo apply -f -
done

kubectl --context=mcp-demo apply -f k8s/deployments.yaml
kubectl --context=mcp-demo apply -f k8s/services.yaml
kubectl --context=mcp-demo -n mcp-demo rollout status deployment/customers-api --timeout=120s
kubectl --context=mcp-demo -n mcp-demo rollout status deployment/orders-api --timeout=120s
kubectl --context=mcp-demo -n mcp-demo get pods
