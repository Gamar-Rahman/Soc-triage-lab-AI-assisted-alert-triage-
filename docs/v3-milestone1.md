# EvidenceGraph v3.0 — Milestone 1 (development preview)

This package extends the original v2 archive, not a fresh clone of the remote repository. Keep main and tag v2.0.0 intact. Use a new develop-v3 branch; merge only the changed files listed below. Do not replace your newer README or screenshots. No deployment is performed.

## Windows PowerShell local setup
From the repository root:
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
$env:EVIDENCEGRAPH_API_TOKEN = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
.\.venv\Scripts\python.exe -m uvicorn server.app:app --host 127.0.0.1 --port 8080
```
In a second terminal, set EVIDENCEGRAPH_API_TOKEN to the same generated value (keep it private), then:
```powershell
Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8080/api/v3/investigations/SOC-1001/analyze' -Headers @{Authorization="Bearer $env:EVIDENCEGRAPH_API_TOKEN"} | ConvertTo-Json -Depth 10
```
Expected mode: fallback. For live inference, stop the server and set OPENAI_API_KEY privately in the server environment, then restart. Optionally set OPENAI_MODEL to a compatible structured-output model. Never commit credentials. Provider charges may apply. The .env file is not loaded automatically. Live mode is not tested by this package; confirm mode=llm and manually review every claim. The old dashboard remains v2 and does not call the new endpoint.

## Security boundary
Synthetic case IDs only; no uploaded logs, tools or remediation. Claim-level citation membership is checked, not factual entailment. Human approval is mandatory as a policy; no v3 approval persistence or execution endpoint exists. Token is a local shared secret, not user identity or RBAC. Rate limit is process-local (10 calls/minute, two concurrent); use one worker. Legacy paid endpoint is disabled when v3 token is configured. Do not expose publicly; TLS, identity, distributed rate limits, audit, privacy review and provider evaluation are still needed. store=false does not guarantee zero provider retention. Prompt injection cannot be ruled out. No real telemetry.

## Branch update
In GitHub Desktop fetch and pull main, then Branch > New branch > develop-v3. Copy only server/app.py, server/v3/, tests/test_v3.py, docs/v3-milestone1.md and .github/workflows/ci.yml from this package; compare any local changes before replacing. Commit and publish the branch. CI runs on pull requests to main or manually on the branch (workflow dispatch). Do not merge until review. Existing Pages workflow remains unchanged. 

## Checks
`python -m pytest -q tests`, `npm test`, `python scripts/build_site.py`. The package was locally tested: 20 Python tests and 7 Node tests passed; static build succeeded. Provider success/failure tests use mocks, not a live key. 
