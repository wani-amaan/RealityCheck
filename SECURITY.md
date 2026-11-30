# Security & Data-Handling Policy

## Reporting a Vulnerability

If you discover a security vulnerability, authorization issue, exposed secret, or citation/URL-validation bypass in RealityCheck, please **do not** open a public GitHub issue with exploit details.

Instead, report it privately via GitHub's **Private Vulnerability Reporting** (**Security** tab -> **Advisories** -> **Report a vulnerability**) on this repository, including:
- Affected file path or endpoint
- Steps to reproduce or proof of concept
- Potential impact

---

## Security & Privacy Architecture Summary

### Authentication & Access Control
- **Password Storage:** Passwords are salted and hashed using `bcrypt` before persistence and are never returned by any API endpoint.
- **Session Handling:** Signed `HS256` JWTs are kept in React memory (`AuthContext`) rather than `localStorage`/`sessionStorage`. Refreshing the browser clears the active session.
- **Ownership Isolation (IDOR Protection):** All `/api/dashboard` and `/api/investigations*` endpoints scope queries and enforce `Investigation.user_id == current_user.id`.
- **Rate Limiting:** In-memory sliding-window throttling (`429 Too Many Requests` + `Retry-After`) protects `/api/auth/register`, `/api/auth/login`, `/api/auth/me` (`DELETE`), `/api/search`, and `/api/investigations`.

### External API & Prompt Security
- **Server-Side Secret Isolation:** `SEARCH_API_KEY`, `GEMINI_API_KEY`, `AI_API_KEY`, and `SECRET_KEY` reside strictly in backend environment variables and are never exposed to the frontend bundle.
- **SSRF & Link Safety:** Retrieved URLs are validated against `http`/`https` schemes and blocked for loopback, link-local, or private hostnames.
- **Citation Verification:** `validate_ai_response_and_citations()` rejects malformed AI JSON, invalid assessment enums, or any URL absent from the retrieved search results before database persistence.
- **Indirect Prompt-Injection Guard:** Retrieved titles and snippets are enclosed in `<untrusted_source>` delimiters with escaped closing tags and explicit system instructions to ignore embedded commands.

### User Data Collection, External Transmission & Deletion
- **Stored Personal Data:** RealityCheck stores only your `name`, `email`, `bcrypt` `password_hash`, and investigation dossiers/evidence you explicitly create. No third-party analytics SDKs are used.
- **External Processing:** Submitted claims and search queries are transmitted to the configured search provider (Tavily, Brave, Gemini Search Grounding, or public Wikipedia) and AI provider (Gemini or OpenAI-compatible API) to perform retrieval and synthesis. Do not submit confidential secrets or regulated sensitive personal data.
- **Permanent Deletion:** Users can delete individual investigations (`DELETE /api/investigations/{id}`) or permanently delete their entire account (`DELETE /api/auth/me` or via the workspace sidebar **Delete account** action), which cascades in SQLite (`PRAGMA foreign_keys=ON`) to remove all associated investigations and evidence records.
