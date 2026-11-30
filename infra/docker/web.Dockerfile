# syntax=docker/dockerfile:1
# RailSpot web image. The Vue application is built with the locked toolchain and served as static
# files by NGINX as an unprivileged user, which also proxies /api and /health to the API container.
# Build from the repository root: docker build --file infra/docker/web.Dockerfile .

FROM node:26.13.1-trixie-slim@sha256:abe7e5a82b61a8ef67b315b85497c9e65173387ccf2f4a029248184b8e020be5 AS build
# Node.js 26 no longer bundles Corepack: install the pnpm version pinned by packageManager.
# renovate: datasource=npm depName=pnpm
ARG PNPM_VERSION=12.23.0
RUN npm install --global "pnpm@${PNPM_VERSION}"
ENV pnpm_config_store_dir=/pnpm/store
WORKDIR /src
# Workspace manifests and lockfile first: source changes do not invalidate the install layer.
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY apps/web/package.json apps/web/package.json
COPY packages/api-client/package.json packages/api-client/package.json
COPY packages/design-tokens/package.json packages/design-tokens/package.json
COPY tests/e2e/package.json tests/e2e/package.json
RUN --mount=type=cache,id=pnpm-store,target=/pnpm/store \
    pnpm install --frozen-lockfile --ignore-scripts --filter "@railspot/web..."
COPY packages/api-client packages/api-client
COPY packages/design-tokens packages/design-tokens
COPY apps/web apps/web
RUN pnpm --filter @railspot/web run build

FROM nginx:1.30.8-alpine-slim@sha256:e9eaa7298465eab06d618c51556fdcf3fb5061f9ff40bd28ee898fbd7ee7f900 AS runtime
# Fixes Alpine published after the base image was built: zlib 1.4 for CVE-2026-4738. Drop the
# line once the base image ships them; the image scan fails while a fixable one is missing.
RUN apk add --no-cache --upgrade "zlib>=1.4"
COPY infra/docker/nginx/nginx.conf /etc/nginx/nginx.conf
COPY infra/docker/nginx/default.conf /etc/nginx/conf.d/default.conf
COPY --from=build /src/apps/web/dist /usr/share/nginx/html
# The image's own unprivileged user: nginx.conf keeps every file NGINX writes under /tmp.
USER 101
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD ["wget", "--quiet", "--spider", "http://127.0.0.1:8080/"]
