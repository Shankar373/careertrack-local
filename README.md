# CareerTrack Local
A single-user job tracking portfolio MVP, built with AI assistance. The problem: applications are difficult to organize when scattered among emails and portals. This application tracks opportunities without relying on external services or pretending to submit applications.

## Start (free local workflow)
Requires Python 3.12 and Node.js 22+.
```bash
python -m venv .venv
# Activate .venv (Windows: .venv\Scripts\activate; Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
cd frontend
npm ci
npm run build
cd ..
uvicorn app:create_app --factory --host 127.0.0.1
```
Open http://127.0.0.1:8000. API docs: http://127.0.0.1:8000/docs.
For development use `npm run dev` inside frontend and run the backend separately.

## Architecture
React controls forms, search and status filters using state. Browser fetch sends JSON to FastAPI. Pydantic validates inputs. SQLite is a relational database storing rows in a persistent local file. SQL parameter binding keeps input separate from SQL instructions. A unique constraint prevents duplicates. API summary uses GROUP BY.
- POST /api/applications creates (201).
- GET /api/applications reads, optionally filters by status and query.
- PUT /api/applications/{id} replaces a record (200).
- DELETE /api/applications/{id} removes (204).
- 404 missing record, 409 duplicate, 422 invalid input.
- GET /api/summary and GET /api/health.

## QA
```bash
python -m unittest discover -s tests -v
```
Tests isolate each case in a temporary database. They cover lifecycle, errors, duplicates, validation, persistence and literal filtering. CI workflow builds the UI and runs backend checks on pushes/PRs.
Docker configuration is included: `docker build -t careertrack-local .`; `docker run --rm -p 127.0.0.1:8000:8000 -v careertrack-data:/data careertrack-local`. Docker and CI are not claimed to have run unless separately verified.

## 3-minute demo script
1. Explain why tracking many opportunities manually is hard.
2. Add fictional Example Labs / Junior Developer. Show the saved count.
3. Edit status to Interview and filter/search; reload to demonstrate persistence.
4. Try adding the same company/role; point out server validation. Show API docs and one automated test.
5. Explain a limitation honestly: this is local-only, single user, not an employer portal. No authentication, scraping, live data, cloud deployment, or AI model. SQLite was selected for a free standalone workflow; PostgreSQL is a sensible future multi-user migration.

Practice these steps personally and explain what you actually did/tested, rather than claiming every line was independently authored.

Optional local browser smoke test, with Python Playwright and installed Chromium: `python tests/browser_smoke.py` (build the UI first; set `CHROMIUM_PATH` to the local browser executable if needed). This test launches a temporary database, performs CRUD through the UI, checks filtering/persistence and duplicate feedback, then cleans up.

## Hosted synthetic portfolio demo (separate branch)

The hosted version retains the original local SQLite application in `app.py` and uses a separate PostgreSQL implementation in `main.py`. The demo starts an anonymous browser session, uses an opaque hashed server-side session token with an HttpOnly SameSite cookie, and limits records to predefined fictional company/role/notes choices. Real applicant details and personal data are not required or accepted. Sessions last up to 24 hours and ending a session removes its records; a free-tier cap limits concurrent active sessions. The hosted deployment is a learning demo, not a real job-application service.

Use a dedicated PostgreSQL database, never shared with another project. `DEMO_MODE=true` and `DATABASE_URL` are required. Run `python build_demo.py`, then `uvicorn main:app`. For temporary loopback-only tests, set `DEMO_LOCAL_TEST=true` (never use it in a hosted environment). Test the hosted API with `python tests/check_hosted_demo.py` against a fresh isolated PostgreSQL database. The original local command and tests remain supported.
