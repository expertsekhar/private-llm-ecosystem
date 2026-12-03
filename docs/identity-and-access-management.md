# Identity and access management

## OIDC bearer authentication
The API validates signed JWT bearer tokens using the configured issuer, audience and JWKS endpoint. It checks the signing key, allowed algorithms, issuer, audience and required time/subject claims. Tenant, actor and roles are read from verified claims only.

For Microsoft Entra ID, configure an API app registration, expose an audience/scope, define app roles and assign them to users or service principals. Configure the tenant-specific issuer and JWKS endpoint. Confirm the actual role and actor claim names in tokens issued by your tenant; do not assume all Entra token configurations use identical claims.

## Required configuration
Copy \`.env.control-plane.example\` into a secure deployment configuration. Never commit actual client secrets, signing keys or tokens. The API uses public signing keys from JWKS and does not require a client secret to validate access tokens.

## Roles
- admin: all control-plane permissions
- operator: prompt and agent administration; request approvals
- reviewer: decide approvals, but cannot perform operator writes
- viewer: read-only access

The permission map is centralized in \`permissions.py\`. Users with multiple assigned roles receive the union of their permissions. Enforce separation of duties in the approval service so requesters cannot approve their own actions.

## Deployment controls
Use TLS, short-lived access tokens, key rotation, issuer/audience pinning, least-privilege app roles, rate limiting, network restrictions, secret management, audit export and alerting. Validate token revocation/session policies at the gateway because offline JWT validation alone does not provide immediate revocation.

The sample does not implement conditional access, token introspection, workload identity federation, fine-grained ABAC, or production-grade approval separation-of-duties. Validate the issuer and claims against your identity provider before deployment.
