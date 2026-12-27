# Local validation
- Eight backend regression tests: passed.
- npm install and production UI build: passed.
- Production static HTML and both hashed assets served from FastAPI; create/read/delete API smoke: passed.
- Browser smoke: passed with embedded headless Chromium and Playwright. Create (201), edit status (200), filter, reload/persistence, duplicate error (409), delete (204). Initial smoke exposed inaccessible status/filter selectors; explicitly labeled both controls, rebuilt, and reran successfully.
- Docker: configuration only, Docker executable unavailable.
- GitHub Actions: workflow configuration only, not run.
- No paid services, external AI APIs, or live applicant data used.
