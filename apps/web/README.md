# InteractionCost web application

This directory contains the Next.js App Router interface. The application is part of the InteractionCost monorepo; use the repository root for setup, development, testing, and deployment instructions.

From the repository root:

```sh
uv sync --all-groups
cd apps/web && pnpm install --frozen-lockfile
cd ../.. && make dev
```

The interface reads `NEXT_PUBLIC_API_URL` at build time. For local development it defaults to `http://localhost:8000`. See the root [README](../../README.md) and [deployment guide](../../docs/DEPLOYMENT.md) for configuration and limitations.
