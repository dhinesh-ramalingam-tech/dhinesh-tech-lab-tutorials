#!/usr/bin/env bash
set -euo pipefail

DEMO_CONTEXT="mcp-demo"
DEMO_NAMESPACE="mcp-demo"

# Remove the controllers before removing any remaining pods.
kubectl --context="$DEMO_CONTEXT" -n "$DEMO_NAMESPACE" \
  delete deployments --all --ignore-not-found=true

kubectl --context="$DEMO_CONTEXT" -n "$DEMO_NAMESPACE" \
  delete pods --all --ignore-not-found=true

echo "Deleted all Deployments and Pods in $DEMO_CONTEXT/$DEMO_NAMESPACE."
