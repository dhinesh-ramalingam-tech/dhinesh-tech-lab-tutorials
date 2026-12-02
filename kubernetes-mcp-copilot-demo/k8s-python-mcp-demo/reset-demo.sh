#!/usr/bin/env bash
set -euo pipefail
kubectl --context=mcp-demo -n mcp-demo set env deployment/payments-api PAYMENT_PROVIDER-
kubectl --context=mcp-demo -n mcp-demo get pods
