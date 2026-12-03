# The Mem0 REST API (server/ in mem0ai/mem0) at a pinned release, with the mem0ai library
# from PyPI at the same version. Upstream's own image (mem0/mem0-api-server) stopped at
# 2025-09 and runs uvicorn with --reload, so we build the release ourselves.
# The wrapper adds what Railway needs: the app database created on first boot, migrations,
# a first admin seeded from variables (upstream leaves /auth/register open to whoever comes
# first), an OpenRouter shortcut, a dual-stack listener, and a notice page instead of a
# crash loop when the model key or database is wrong.
# upgrade: github mem0ai/mem0
ARG MEM0_VERSION=2.2.1
# upgrade: skip
FROM python:3.12-slim
ARG MEM0_VERSION

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app

ADD https://github.com/mem0ai/mem0/archive/refs/tags/v${MEM0_VERSION}.tar.gz /tmp/mem0.tar.gz
RUN tar -xzf /tmp/mem0.tar.gz -C /tmp \
 && cp -a /tmp/mem0-${MEM0_VERSION}/server/. /app/ \
 && rm -rf /tmp/mem0.tar.gz /tmp/mem0-${MEM0_VERSION} /app/dashboard \
 && grep -q '^mem0ai' requirements.txt \
 && sed -i "s/^mem0ai.*/mem0ai==${MEM0_VERSION}/" requirements.txt \
 && pip install -r requirements.txt \
 && python -c "import mem0, importlib.metadata as m; assert m.version('mem0ai') == '${MEM0_VERSION}', m.version('mem0ai')"

COPY --chmod=0755 railway/ /app/railway/
RUN mkdir -p /app/history
ENTRYPOINT ["/app/railway/entrypoint.sh"]
CMD []
