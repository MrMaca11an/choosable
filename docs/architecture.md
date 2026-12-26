# Architecture and design decisions
## Product
A low-pressure choice companion, not a clinical psychologist. Dinner is a vertical; other types of decisions can implement their own candidate model, dimensions, questions and hard constraints.
## Interface decisions
Nielsen Norman Group's progressive disclosure pattern supports one question at a time and optional advanced controls. Large food imagery allows recognition before recall. Warm parchment, sage green, editorial serif headings and photographic cards create a calm original identity. Interactive targets have a minimum 44px height, keyboard focus and reduced-motion support. The layout switches to bottom navigation on mobile. No required onboarding: explicit preferences can be entered at any time.
## Runtime
```mermaid
flowchart TD
    Web[Web / installed PWA] --> API[FastAPI]
    Native[Desktop Electron / Mobile Capacitor] --> API
    Mini[Telegram Mini App] --> API
    Bot[Telegram bot polling] --> Service[Shared decision engine]
    API --> Service
    API --> Auth[Guest bearer / Telegram HMAC / one-time link]
    Service --> Catalog[Curated JSON + local media]
    Service --> Storage[SQLite or PostgreSQL]
    API --> Storage
    Bot --> Storage
    API -. optional text parsing .-> OpenRouter
```
A modular monolith avoids extra queues, vector stores and interservice costs at this stage. Catalog is immutable version-controlled data; DB holds per-user mutable preference and journey state. Full-text input gets structured fields only; model cannot directly select or mutate a profile.
## Decision service
1. Remove excluded ingredients and known groups, unavailable cooking time, effort and budget; never auto-relax a hard constraint.
2. Score mood, protein, texture, related learned weights, preferred/disliked ingredients and pantry share. Penalize missing products and slight repetition. Sort stable by score and identifier.
3. Ask mood and acquisition mode. Cooking asks time and effort; ready/delivery asks wait preference (not provider ETA). Select an unresolved sensory dimension by score-weighted Shannon entropy; ask pantry near the end only for cook mode. Skip and immediate results are always available.
4. Return up to three suggestions and transparent reasons. Reject a suggested set only within current journey, without inferring permanent dislike.
5. Explicit feedback updates bounded category weights; weak selection signal is distinct from stronger liked/disliked feedback. Store contextual events idempotently, and prefer explicit user-edited exclusions over inference.
## Identity and privacy
Random 256-bit guest tokens hashed at rest, expiration 30 days. Telegram HMAC data-check-string with auth_date maximum age 5 minutes and timing-safe comparison; never trust a raw Telegram user ID from the web client. Bot obtains sender ID from authenticated Telegram update. Single-use short-lived random link code; database transaction prevents replay. Linking replaces the active account association, not a silent merge. Export and delete cascade. Authentication request limiter is single-process; production edge rate-limit is needed. One instance or shared distributed rate limiter. Keep secrets in env, run container non-root. Logs should not contain credentials.
## Scaling plan
Use PostgreSQL from first hosted release and retain SQLite for self-contained development. Treat catalog IDs as stable, use an admin-reviewed import pipeline, and move media to CDN/object storage when it grows. No need for embeddings at current cardinality. Evaluate decision completion, repeat satisfaction, question count and hard-constraint violations before introducing a learned ranking model. A larger catalog requires taxonomy, recipe verification, allergen subtype coverage and image review. Product analytics should be opt-in in future; current journey and feedback only.
## Research references
- [NN/g Progressive Disclosure](https://www.nngroup.com/articles/progressive-disclosure/)
- [Telegram Mini Apps](https://core.telegram.org/bots/webapps)
- [MDN Installable PWAs](https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Tutorials/js13kGames/Installable_PWAs)
- [Capacitor Getting Started](https://capacitorjs.com/docs/getting-started)
- [Electron Security](https://www.electronjs.org/docs/latest/tutorial/security)
- [Commons machine-readable metadata](https://commons.wikimedia.org/wiki/Commons:Machine-readable_data)
