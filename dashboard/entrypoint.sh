#!/bin/sh
# Swap the NEXT_PUBLIC_* placeholders baked into .next/ at build time for this deploy's
# values (upstream's approach, see the Dockerfile), then start the dashboard.
set -e
cd /app

NEXT_PUBLIC_API_URL="${NEXT_PUBLIC_API_URL%/}"
NEXT_PUBLIC_INSTANCE_NAME="${NEXT_PUBLIC_INSTANCE_NAME:-Mem0}"
case "$NEXT_PUBLIC_API_URL" in
  http://?*|https://?*) ;;
  *) echo "==> NEXT_PUBLIC_API_URL is '$NEXT_PUBLIC_API_URL'; it should be the Mem0 service's public URL (https://...). Give the Mem0 service a domain and redeploy." >&2 ;;
esac
export NEXT_PUBLIC_API_URL NEXT_PUBLIC_INSTANCE_NAME

for key in NEXT_PUBLIC_API_URL NEXT_PUBLIC_INSTANCE_NAME; do
  eval "value=\$$key"
  escaped=$(printf '%s' "$value" | sed -e 's/[\\&|]/\\&/g')
  grep -rl "$key" .next/ 2>/dev/null | while read -r f; do
    sed -i "s|$key|$escaped|g" "$f"
  done
done
echo "==> Mem0 dashboard: API at $NEXT_PUBLIC_API_URL (server side via ${API_INTERNAL_URL:-the public URL})"
exec "$@"
