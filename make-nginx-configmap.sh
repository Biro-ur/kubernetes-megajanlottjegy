#!/bin/bash
# Builds k8s/nginx-configmap.yaml from nginx/nginx.conf and nginx/index.html,
# and copies the HTML page into the Helm chart.
cd "$(dirname "$0")"
{
  echo "apiVersion: v1"
  echo "kind: ConfigMap"
  echo "metadata:"
  echo "  name: nginx-config"
  echo "  namespace: ba64fc"
  echo "data:"
  echo "  nginx.conf: |"
  sed 's/^/    /' nginx/nginx.conf
  echo "  index.html: |"
  sed 's/^/    /' nginx/index.html
} > k8s/nginx-configmap.yaml
cp nginx/index.html helm/webapp/files/index.html
echo "Updated: k8s/nginx-configmap.yaml, helm/webapp/files/index.html"
