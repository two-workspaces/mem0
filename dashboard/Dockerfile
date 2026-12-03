# The Mem0 dashboard (server/dashboard in mem0ai/mem0) at the same pinned release as the API
# (../Dockerfile). Upstream publishes no dashboard image. Build steps follow upstream's own
# dashboard/Dockerfile; the entrypoint swaps the NEXT_PUBLIC_* placeholders for the
# deploy's real values at start, so one image serves every deploy.
# upgrade: github mem0ai/mem0
ARG MEM0_VERSION=2.2.1
# upgrade: skip
FROM node:20-alpine AS src
ARG MEM0_VERSION
ADD https://github.com/mem0ai/mem0/archive/refs/tags/v${MEM0_VERSION}.tar.gz /tmp/mem0.tar.gz
RUN mkdir /src && tar -xzf /tmp/mem0.tar.gz -C /tmp \
 && cp -a /tmp/mem0-${MEM0_VERSION}/server/dashboard/. /src/

FROM node:20-alpine AS builder
RUN apk add --no-cache libc6-compat
WORKDIR /app
COPY --from=src /src/ ./
RUN corepack enable pnpm && pnpm i --frozen-lockfile
ENV NEXT_TELEMETRY_DISABLED=1
# Placeholders replaced at runtime by entrypoint.sh
ENV NEXT_PUBLIC_API_URL=NEXT_PUBLIC_API_URL
ENV NEXT_PUBLIC_INSTANCE_NAME=NEXT_PUBLIC_INSTANCE_NAME
RUN pnpm run build

# upgrade: skip
FROM node:20-alpine
RUN apk add --no-cache libc6-compat
WORKDIR /app
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 PORT=3000 HOSTNAME=0.0.0.0
RUN addgroup --system --gid 1001 nodejs && adduser --system --uid 1001 nextjs
COPY --from=builder /app/public ./public
COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static
COPY --chown=nextjs:nodejs --chmod=0755 dashboard/entrypoint.sh /home/nextjs/entrypoint.sh
USER nextjs
EXPOSE 3000
ENTRYPOINT ["/home/nextjs/entrypoint.sh"]
CMD ["node", "server.js"]
