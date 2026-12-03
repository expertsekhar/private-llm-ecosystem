# Enterprise AI Operations Dashboard

A responsive, dependency-free browser dashboard is available in `dashboard/index.html`.

## Preview locally

From the repository root:

```bash
python -m http.server 8081 --directory dashboard
```

Open `http://localhost:8081` in a browser and select **Preview demo**. The demo data is illustrative and is explicitly labelled. It is not connected to a backend.

## Connect to a real Control Plane

1. Deploy the FastAPI Control Plane using the OIDC configuration in `.env.control-plane.example`.
2. Serve this static dashboard over HTTPS (for example, an internal static web host or GitHub Pages).
3. Configure `CONTROL_PLANE_CORS_ORIGINS` on the API with the exact dashboard origin, such as `https://your-org.github.io`. Do not use a wildcard.
4. Open the dashboard, enter the API base URL and a valid OIDC access token, and select **Connect**.
5. The identity must have the `audit:read` permission to view the operational overview.

Example:

```bash
CONTROL_PLANE_CORS_ORIGINS=https://your-org.github.io
uvicorn capstone.control_plane.api:create_app --factory --host 0.0.0.0 --port 8080
```

The dashboard sends the token as an Authorization bearer header. It holds the token only in page memory; it does not write it to localStorage, sessionStorage, cookies or the URL. Closing or refreshing the page clears it. Use short-lived access tokens and serve the dashboard only over HTTPS.

## Dashboard contents

- Model and agent inventory
- Pending approval queue (read-only)
- Model release lifecycle distribution
- Model release register
- Recent tenant-scoped audit activity

The current UI does not approve or reject actions, promote releases, or initiate rollbacks. Those operations remain behind the separately secured control-plane workflows.

## Current limitations

- No latency, token-volume, cost or drift charts are shown yet. The available telemetry file format is not tenant-attributed, so exposing it in a tenant dashboard would risk cross-tenant disclosure.
- No automatic refresh is enabled. Reconnect to fetch a fresh snapshot.
- The dashboard requires network access to the Control Plane and a valid OIDC access token.
- The API must be reachable from the browser and configured with an exact CORS origin allow-list.
- This is a reference UI, not a complete enterprise frontend. Add organisation-specific branding, CSP, SSO browser flow, security review, accessibility review and deployment controls before production use.
