#!/usr/bin/env bash
# cam_upload.sh - send a CAM-built file's bytes to a put_document(upload:true) signed URL.
# CAM cannot hand-transcribe a .docx as base64, so it mints an upload URL and pipes the file here.
#   Usage: bash cam_upload.sh "<upload_url>" <file>
# Prints the CAM Service JSON reply, e.g. {"ok":true,"item_id":"r2-...","bytes":48213}. Thread item_id into refs.
set -euo pipefail
URL="${1:-}"; FILE="${2:-}"
[ -n "$URL" ]  || { echo '{"ok":false,"message":"usage: cam_upload.sh <upload_url> <file>"}'; exit 2; }
[ -f "$FILE" ] || { echo "{\"ok\":false,\"message\":\"file not found: $FILE\"}"; exit 2; }
curl -sS --fail-with-body --data-binary @"$FILE" -H "Content-Type: application/octet-stream" "$URL"
