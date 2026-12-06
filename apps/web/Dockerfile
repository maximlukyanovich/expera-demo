# Образ веба для VPS (демо-стенд): Next.js standalone.
# Контекст сборки — корень монорепо: docker build -f apps/web/Dockerfile .
#
# NEXT_PUBLIC_* вшиваются в бандл при сборке, поэтому берутся из
# apps/web/.env.production.local (на сервере, вне git; шаблон — env/web.demo.env).
# Серверные переменные (API_BASE_URL, REVALIDATE_SECRET) задаются при запуске.

# Версия закреплена: на node 24.22 Turbopack не собирает next/font/google
# («next/font/google queries have exactly one entry»), на 24.14 — собирает.
FROM node:24.14.0-bookworm-slim AS deps
ENV PNPM_HOME=/pnpm PATH=/pnpm:$PATH
RUN corepack enable
WORKDIR /repo
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY apps/web/package.json apps/web/
COPY packages/types/package.json packages/types/
RUN --mount=type=cache,id=pnpm,target=/pnpm/store \
    pnpm install --frozen-lockfile --filter web...

FROM deps AS build
COPY packages/types packages/types
COPY apps/web apps/web
ENV NEXT_OUTPUT=standalone NEXT_TELEMETRY_DISABLED=1
RUN pnpm -C apps/web build

FROM node:24.14.0-bookworm-slim AS runner
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 PORT=3000 HOSTNAME=0.0.0.0
WORKDIR /app
COPY --from=build --chown=node:node /repo/apps/web/.next/standalone ./
COPY --from=build --chown=node:node /repo/apps/web/.next/static ./apps/web/.next/static
COPY --from=build --chown=node:node /repo/apps/web/public ./apps/web/public
USER node
EXPOSE 3000
HEALTHCHECK --interval=15s --timeout=3s --start-period=20s --retries=5 \
    CMD node -e "fetch('http://127.0.0.1:3000/robots.txt').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"
CMD ["node", "apps/web/server.js"]
