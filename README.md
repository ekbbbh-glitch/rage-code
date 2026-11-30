# RAGE CODE
Online IDE: Monaco Editor, Python (Pyodide), HTML/CSS/JavaScript preview, multi-file workspace, browser autosave, user accounts, cloud project storage, and optional RAGE AI.

## Render
The Blueprint in render.yaml deploys a Python web service.
Build: pip install -r requirements.txt
Start: gunicorn app:app
A persistent disk stores accounts and projects under /var/data.

## Enable RAGE AI
In Render service Environment, add OPENAI_API_KEY. Optionally set OPENAI_MODEL (default gpt-4o-mini) and OPENAI_BASE_URL (default https://api.openai.com/v1). Keep the key secret. AI API usage may incur charges.

Python runs in the browser via Pyodide. HTML/CSS/JS preview is sandboxed. Cloud accounts require the Render web service to be deployed; local browser saves work independently. Publishing to a public URL is not yet connected to a hosting provider; use the downloadable HTML export or connect a deployment provider.
