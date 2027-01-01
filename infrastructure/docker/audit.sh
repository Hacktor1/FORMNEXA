#!/bin/sh
# Run locally or in a CI runner with Trivy installed. No credentials required.
set -eu
cd "$(dirname "$0")/../.."
image=${1:-formnexa-api:ci}
trivy fs --scanners vuln,secret --severity HIGH,CRITICAL --exit-code 1 \
  --skip-dirs node_modules --skip-dirs .next --skip-dirs .venv --skip-dirs storage \
  apps/web
trivy fs --scanners vuln,secret --severity HIGH,CRITICAL --exit-code 1 \
  --skip-dirs .venv --skip-dirs storage apps/api
trivy image --scanners vuln,secret --severity HIGH,CRITICAL --exit-code 1 "$image"
