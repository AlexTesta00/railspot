# syntax=docker/dockerfile:1
# RailSpot web image. The Vue application is built with the locked toolchain and served as static
# files by an unprivileged NGINX, which also proxies /api and /health to the API container.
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
COPY tests/e2e/package.json tests/e2e/package.json
RUN --mount=type=cache,id=pnpm-store,target=/pnpm/store \
    pnpm install --frozen-lockfile --ignore-scripts --filter "@railspot/web..."
COPY packages/api-client packages/api-client
COPY apps/web apps/web
RUN pnpm --filter @railspot/web run build

FROM nginxinc/nginx-unprivileged:1.30.6-alpine-slim@sha256:5d8bb9437d74a600ec5dbf90c035451c724dc33eac8d3a71078f6f8612c345f6 AS runtime
COPY infra/docker/nginx/default.conf /etc/nginx/conf.d/default.conf
COPY --from=build /src/apps/web/dist /usr/share/nginx/html
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD ["wget", "--quiet", "--spider", "http://127.0.0.1:8080/"]
