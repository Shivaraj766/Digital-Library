# Security and reliability boundaries

[Portfolio](../README.md) · [Deployment](DEPLOYMENT.md)

These are implemented controls and known gaps, not a penetration-test certification.

## Shared identity

- The Next.js gateway verifies the exact Supabase access token using `getUser`, accepting cookie sessions or mobile bearer authentication.
- Explicit malformed/expired credentials do not fall back to a valid cookie or anonymous chat. Document routes require authentication before forwarding work.
- Backend identity and service headers are built from the verified user. Client-provided user IDs are discarded.
- Flutter persists sessions using platform secure storage, checks the API origin before attaching a token, shares concurrent refresh work and permits one authenticated 401 retry. Multipart uploads are not automatically replayed.
- Private chat/document state is cleared on account switch or logout. Web redirect targets and native recovery state have dedicated validation.

Sources: [gateway](../Digital-Library/src/lib/chitti/server.js), [native network client](../Digital-Library-Mobile/lib/src/core/network/api_client.dart), [local auth](../Chitti-AI/src/chitti_ai/core/auth.py).

![Authentication and authorization flow](assets/architecture/auth-flow.svg)

*Editable Mermaid source: [`auth-flow.mmd`](assets/architecture/auth-flow.mmd).*

## Signed cloud requests

Only the server knows `CHITTI_CLOUD_SECRET`. HMAC-SHA256 binds the JSON body, subject, timestamp and random nonce. The Space verifies signatures with a constant-time comparison, rejects requests older than 120 seconds or more than 15 seconds ahead, and rejects duplicate nonces transactionally before GPU allocation.

The quota ledger stores hashed identities, nonces and timestamps, not prompts or access tokens. Current application limits are four requests per identity per minute, twenty per rolling day, eighty total per rolling day, one shared inference slot and a queue of four. Anonymous website requests share one identity bucket.

**The SQLite ledger is ephemeral.** Restarting the Space resets application quota and replay state; a still-valid signed request could be accepted again after state loss. HF’s separate daily GPU quota is not a replacement for durable replay protection. Persistent admission/replay storage is follow-up work. Cancellation does not imply a GPU-quota refund.

## Documents and storage

The FastAPI service validates filename, size, supported format and file contents; archives have an uncompressed-size bound. Document retrieval and management are scoped to the authenticated owner. SQLite is a local fallback; Supabase implements an alternative PostgreSQL/pgvector store and private Storage bucket.

[The SQL migration](../Chitti-AI/supabase/migrations/20261206_document_rag.sql) defines ownership policies and auth-scoped retrieval. **We have not established that these policies are applied and effective in the production project.** Service-role credentials bypass RLS, so server-side filters and real two-user tests remain essential. Do not apply the migration blindly: review its policy and schema operations first.

Academic catalogue links are different from private uploads. Catalogue JSON and Google Drive links are publicly discoverable. Login protection on `/subject-pdfs` does not make the underlying files private; access depends on the storage provider’s sharing settings. That legacy web page includes sample unit rows and is not evidence of a fully backed materials listing.

## Secret handling and signing

Never commit `.env` files, `*.local.json` deployment settings, service-role keys, JWT/shared secrets, HF/Vercel tokens, Android keystores or signing passwords. Client configurations contain only the public API origin and public Supabase settings. Server secrets must never have a `NEXT_PUBLIC_` prefix or be passed as Flutter build defines.

Flutter validates production HTTPS origins and rejects common loopback/private hosts and privileged key formats. This is configuration protection, not a general-purpose network firewall. Startup diagnostics display origins and key presence, not credential values.

Android signing loads ignored `android/key.properties` and a local keystore. **If properties are absent, the current Gradle configuration falls back to debug signing.** A successful release build alone does not prove release-certificate use. Inspect and verify the APK certificate before distributing it; maintain a separate secure signing-key backup.

## Pending verification

- Real two-user Supabase Storage/pgvector isolation and revoked-session checks in production.
- Native email confirmation/recovery links with dedicated accounts and dashboard allowlisting.
- Device installation, memory/frame profiling and iOS release signing.
- Durable cloud quota/replay state and operational monitoring.
- Review the public manual browser-auth diagnostic harness before broader distribution.

Do not put credentials or private document contents in public issues. No dedicated vulnerability-reporting address or security SLA is established here.
