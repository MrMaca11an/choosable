# Choosable
A visual decision companion. First vertical: dinner.
## Architecture
Responsive PWA shared with Telegram Mini App; future Capacitor mobile and Tauri desktop shells. Python FastAPI modular monolith, PostgreSQL in production, SQLite for local prototype. Telegram bot adapter uses the same decision service. No LLM required for core ranking; optional structured intent extraction via OpenRouter later.
## UX
One adaptive question, 2–4 visual options, skip/back, free text, no forced onboarding. Separate temporary cravings from durable tastes. Ask preparation mode, time, taste, pantry only when useful. Show up to three results, ingredients, missing items and recipe. No invented delivery availability.
## Learning
Hard exclusions and allergies always override ranking. Explicit preferences editable; inferred weights bounded and decayed; a rejected dish is not necessarily a disliked ingredient. Select next question by expected information gain minus interaction cost. Stop when confident or user requests results. Log impressions, answers, choices and post-meal feedback separately. Never infer allergies. 
## Production requirements
Account linking with verified Telegram initData and expiring sessions; never trust client user IDs. PostgreSQL transactions, idempotency, rate limits, deletion/export, consent, encrypted transport. Media catalog must record source, author, license, attribution and checksum; import only permitted images. Use Wikimedia Commons per-file licenses and Open Food Facts for packaged products (ODbL/CC BY-SA). Do not scrape arbitrary recipe photos.
## References
- https://www.nngroup.com/articles/ten-usability-heuristics/
- https://core.telegram.org/bots/webapps
- https://capacitorjs.com/docs
- https://commons.wikimedia.org/wiki/Commons:Licensing
## Local prototype
Run `python app.py` and open http://localhost:8000. Prototype uses local browser preferences; not production authentication or cross-device sync.
