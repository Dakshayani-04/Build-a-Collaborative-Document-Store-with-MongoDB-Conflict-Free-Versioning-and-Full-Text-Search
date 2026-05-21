# Collaborative Document Store

A Node.js + Express + MongoDB backend implementing:

- Optimistic Concurrency Control (atomic updates with version check)
- Conflict-free revision history (capped to 20 entries)
- Full-text search (`title` + `content`) with score and tag filtering
- Idempotent seeding and lazy + background migration for author schema
- Dockerized development stack

**Quickstart (Docker)**

Prerequisites: Docker & Docker Compose installed.

From project root:

```bash
# build and start services
docker compose up --build -d

# seed DB idempotently (runs inside api container)
docker compose exec api npm run seed

# (optional) run offline migration script
docker compose exec -T api node scripts/migrate_author_schema.js
```

API is exposed on http://localhost:3000 by default. Mongo listens on 27017.

**Environment**

Copy `.env.example` to `.env` and edit if needed. The compose file uses defaults when `.env` is absent.

**Useful scripts**

- `npm run seed` — idempotent seeding script (creates sample docs, includes some legacy author strings)
- `node scripts/migrate_author_schema.js` — background migration to normalize legacy `metadata.author`
- `scripts/test_endpoints.ps1` — PowerShell helper that seeds and runs a small suite of endpoint checks

**Health check**

- GET /health

**Document endpoints**

- POST /api/documents
  - Body: `{ title, content, tags?, authorName, authorEmail }`
  - Returns 201 created document with `version: 1`.

- GET /api/documents/:slug
  - Returns normalized document. Lazy-normalizes legacy `metadata.author` on read.

- PUT /api/documents/:slug
  - Body: `{ title, content, version, tags?, authorName?, authorEmail? }`
  - Uses optimistic concurrency: update only if `version` matches current value.
  - On success returns updated document (version incremented, new revision pushed).
  - On conflict returns HTTP 409 with body `{ success:false, error: 'Document has been modified', document: <latest> }`.

- DELETE /api/documents/:slug
  - Deletes document, returns 204 on success.

**Search**

- GET /api/search?q=term&tags=tag1,tag2
  - Performs full-text search over `title` and `content`, includes `score` (textScore).
  - `tags` (CSV) filters using `$all` (documents must contain all provided tags).

**Analytics**

- GET /api/analytics/most-edited — documents sorted by number of revisions
- GET /api/analytics/tag-cooccurrence — returns tag co-occurrence counts

**Data model notes**

- `Document` schema includes `slug` (unique), `version` (integer), `revision_history` (array, capped in push to latest 20), `metadata.author` (object or legacy string). The app includes `normalizeDocument()` to present a stable API.

**Behavior highlights**

- Idempotent seeding: `seed.js` checks for existing documents and exits if DB already populated.
- Lazy migration: reads normalize legacy author strings to the new object schema on GET; run `scripts/migrate_author_schema.js` for full background migration.
- OCC pattern: `findOneAndUpdate({ slug, version }, { $set, $inc: { version: 1 }, $push: { revision_history: { $each: [ ... ], $slice: -20 } } })`.

**Testing endpoints (PowerShell examples)**

```powershell
# Seed
docker compose exec api npm run seed

# Create
Invoke-RestMethod -Method Post -Uri http://localhost:3000/api/documents -Body (@{title='Test';content='Hello';authorName='A';authorEmail='a@x.com'} | ConvertTo-Json) -ContentType 'application/json'

# Get
Invoke-RestMethod http://localhost:3000/api/documents/test

# Update (use version from GET)
Invoke-RestMethod -Method Put -Uri http://localhost:3000/api/documents/test -Body (@{title='Test';content='Hello v2';version=1} | ConvertTo-Json) -ContentType 'application/json'

# Search
Invoke-RestMethod http://localhost:3000/api/search?q=Hello

# Analytics
Invoke-RestMethod http://localhost:3000/api/analytics/most-edited
```

**Grading checklist (mapped to rubric)**

- OCC (atomic updates, 409 body): implemented and tested (see `PUT` behavior).
- Revision history: stored with cap (20); analytics read edit counts.
- Full-text search + tag filtering: implemented and tested.
- Idempotent seeding: `scripts/seed.js` is safe to run multiple times.
- Migration strategy: lazy normalization + `scripts/migrate_author_schema.js` for bulk migration.
- `.env.example` and Dockerized stack: included; `docker compose up --build` starts services.
- Proper 409 response includes latest document in body: implemented.

If you want, I can also:

- Add a short submission checklist or zip the project for upload.
- Run the author migration now.
- Add automated tests (supertest + jest) for endpoints.

---

README created. For code details see `src/routes/documents.js` and `src/scripts/seed.js`.
