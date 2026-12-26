# Acceptance and release checklist
## Automated
- Auth required; invalid or expired Telegram initialization rejected.
- Repeated feedback event cannot update preference twice; guest users isolated.
- One-time link code consumed atomically; both devices see same profile, deletion revokes both.
- Exclusion rules take precedence over ranking; pantry aliases match canonical ingredients.
- Time/effort/budget constrain cooking; delivery wait is only a preference.
- Valid recipe references, checksums for every catalog photo, all declared images have authors/licenses.
- Free-text interpretation, deterministic no-key operation.
## Manual / UI
- Desktop and phone: start, choose photos, skip, back, pantry multi-select, finish early, choose, like/dislike, read recipe/image credit, history, profile edit, reconnect and deletion.
- Verify keyboard focus, mobile viewport and safe-area navigation.
- Telegram BotFather: open Mini App from chat at HTTPS public domain; verify same account in bot.
- Windows installation, Android APK/device, iOS simulator/device and signing (owner's environments).
- Test PostgreSQL in Docker, HTTPS reverse proxy, rate limiting, backup/restore, secret rotation, and OpenRouter with real API credentials.
