#!/usr/bin/env bash
set -euo pipefail
kubectl --context=mcp-demo -n mcp-demo set env deployment/payments-api PAYMENT_PROVIDER=demo
kubectl --context=mcp-demo -n mcp-demo rollout status deployment/payments-api --timeout=120s
kubectl --context=mcp-demo -n mcp-demo get pods
