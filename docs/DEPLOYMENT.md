# Deployment

Local containers are provided with `docker compose up --build`. The API reads data and model folders as read-only mounts and runs a health check. The web container builds Next.js in standalone mode. Set `INTERACTIONCOST_DEMO_MODE=false` for a deployment without the synthetic demo model and mount a trusted local artifact if needed.

This Compose setup is for a single-host demonstration, not a hardened public production deployment. The API has no authentication, rate limiting, request quotas, or public-deployment mode; the web server does not terminate TLS. Do not expose it directly to the public internet. Public deployment requires a trusted ingress with HTTPS, access controls, request limits, and a reviewed data/artifact boundary.
