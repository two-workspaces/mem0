#!/bin/bash
# Starts the Mem0 REST API on Railway: database, migrations, first admin, model key check.
set -uo pipefail
cd /app
export PORT="${PORT:-8000}"

# Railway passes variables left blank in the template as empty strings; the mem0 library
# would take an empty OPENAI_BASE_URL as a real (broken) URL. Treat empty as unset.
while IFS= read -r v; do [ -z "${!v}" ] && unset "$v"; done < <(compgen -e)

# Never crash-loop on a configuration problem: serve a page saying what to fix, with the
# healthcheck path answering 200 so the deploy settles. The deploy logs say the same.
notice() {
  echo "==> Mem0 is not running: $1" >&2
  exec python /app/railway/notice.py "$1"
}

secret="${JWT_SECRET:-}"
[ "${#secret}" -ge 32 ] || notice "JWT_SECRET is missing or shorter than 32 characters. Set a long random value on the Mem0 service and redeploy."
if [ -n "${ADMIN_API_KEY:-}" ] && [ "${#ADMIN_API_KEY}" -lt 32 ]; then
  notice "ADMIN_API_KEY is shorter than 32 characters. Use a long random value (or delete the variable) and redeploy."
fi
case "${AUTH_DISABLED:-false}" in
  1|true|TRUE|True|yes|on) notice "AUTH_DISABLED is on, which would let anyone with the URL read every memory and spend your model key. Delete the variable and redeploy." ;;
esac
export AUTH_DISABLED=false

# OpenRouter (or another OpenAI-compatible endpoint) through OPENAI_BASE_URL: the mem0
# library sends both chat and embeddings there, and OpenRouter wants vendor-prefixed models.
case "${OPENAI_BASE_URL:-}" in
  *openrouter.ai*)
    export MEM0_DEFAULT_LLM_MODEL="${MEM0_DEFAULT_LLM_MODEL:-openai/gpt-5-mini}"
    export MEM0_DEFAULT_EMBEDDER_MODEL="${MEM0_DEFAULT_EMBEDDER_MODEL:-openai/text-embedding-3-small}" ;;
esac
# The library would switch to its separate OpenRouter path on this variable; one key is enough.
unset OPENROUTER_API_KEY

# Postgres: wait for it and create the app database (users, API keys, settings) that
# upstream's compose makes with an init script. Memories live in POSTGRES_DB.
msg=$(python /app/railway/prepare_db.py) || notice "$msg"

out=$(alembic upgrade head 2>&1) || { echo "$out" | tail -n 30 >&2; notice "Database migrations failed; the error is in the deploy logs above."; }
echo "$out" | grep -v '^INFO  \[alembic.runtime.migration\] \(Context\|Will assume\)' | tail -n 5

msg=$(python /app/railway/seed_admin.py) || notice "$msg"
echo "$msg"

# A missing or rejected model key would only show up later as failed requests (and with no
# key the mem0 library can't even start).
msg=$(python /app/railway/check_llm.py) || notice "$msg"
[ -n "$msg" ] && echo "==> $msg" >&2

echo "==> Programmatic access: send 'X-API-Key: <ADMIN_API_KEY from this service's variables>',"
echo "    or create per-user keys in the dashboard under API Keys."
echo "==> Starting the Mem0 API on port $PORT"
exec python /app/railway/serve.py
