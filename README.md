# BODH — University Result Reliability & Incident Response

A GitHub Pages-ready browser edition of BODH.

## Deploy on GitHub Pages
1. Create a new GitHub repository named `BODH` (or any name).
2. Upload `index.html` and this `README.md` to the repository root.
3. Open **Settings → Pages**.
4. Under **Build and deployment**, choose **Deploy from a branch**.
5. Select branch `main` and folder `/ (root)`, then Save.
6. Wait for GitHub Pages to publish the site. Your URL will appear in Settings → Pages.

## Included
- Overview dashboard and simulated service metrics
- CSVTU-style sample result portal (fictional data only)
- Lab traffic generator and fault injection
- Rule-based incident investigation with evidence
- Bounded simulated recovery actions and verification
- Browser localStorage incident memory (persists on same browser/device)
- Incident history export
- Basic external website browser check with explicit CORS limitations
- Local assistant for status, incident and memory queries

## Important limitations
This is a self-contained frontend/browser edition. It does **not** yet connect to:
- Groq LLM API
- Hindsight hosted memory
- Prometheus / Grafana
- A real backend monitoring probe
- Real server-side autonomous recovery

Do not place API keys in this public repository or frontend JavaScript. A secure backend is required for those integrations. Real Mode is read-only; the lab's fault injection and recovery are simulations and do not affect any real university system.

The sample result portal is not an official CSVTU service and uses generated fictional marks.
