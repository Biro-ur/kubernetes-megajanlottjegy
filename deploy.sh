#!/bin/bash
# Installs or upgrades the whole application with Helm.
# Usage: ./deploy.sh   (extra arguments are passed to helm, e.g. ./deploy.sh --set python.image.tag=2.0)
set -e

RELEASE=webapp
NAMESPACE=ba64fc
CHART=./helm/webapp

cd "$(dirname "$0")"

if ! command -v helm > /dev/null 2>&1; then
  echo "Error: helm is not installed."
  exit 1
fi

if helm status "$RELEASE" -n "$NAMESPACE" > /dev/null 2>&1; then
  echo "Release '$RELEASE' exists -> upgrading"
  helm upgrade "$RELEASE" "$CHART" -n "$NAMESPACE" --force-conflicts "$@"
else
  echo "Release '$RELEASE' not found -> installing"
  helm install "$RELEASE" "$CHART" -n "$NAMESPACE" --create-namespace "$@"
fi

echo
helm status "$RELEASE" -n "$NAMESPACE"
