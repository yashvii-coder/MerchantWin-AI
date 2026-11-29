# MerchantWin AI

MerchantWin AI is a Streamlit merchant portal and sales workspace backed by
Gemini, an ElevenLabs conversational agent, SQLite, and an authenticated
FastAPI service.

## Local development

1. Use Python 3.13 (the current development runtime) and install dependencies:

   ```powershell
   py -3.13 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   Copy-Item .env.example .env
   ```

2. Set `GEMINI_API_KEY` in `.env`. The example has the existing agent ID and
   a placeholder backend key; replace the key with a long random value.
3. Run the website:

   ```powershell
   streamlit run app.py
   ```

4. To run the FastAPI tool service locally, use a second terminal and the same
   `.env`:

   ```powershell
   uvicorn api:app --host 127.0.0.1 --port 8000
   ```

   If `BACKEND_API_URL` and `BACKEND_API_KEY` are set, the Streamlit app uses
   FastAPI for its data operations. Without a backend URL, local mode uses the
   local SQLite database. A fresh database imports the included synthetic
   merchant records and creates demo slots without overwriting existing rows.

## Streamlit Community Cloud

Deploy `app.py` from the repository root. In the app's **Advanced settings →
Python version**, select Python 3.13 to match the verified development
runtime. Dependencies are declared in the root `requirements.txt`; no
Windows-only dependency is required.

The Cloud app must use a separately hosted FastAPI service for shared CRM,
analysis, meeting, follow-up, escalation, activity, and conversation data.
Streamlit Community Cloud and a separately hosted API do not share filesystems,
so SQLite files on those services are separate unless the UI calls the API.
Set these values in the Streamlit app's **Settings → Secrets**:

```toml
APP_ENV = "cloud"
BACKEND_API_URL = "https://<your-public-api-host>"
BACKEND_API_KEY = "<same-long-random-secret-configured-on-the-api>"

ELEVENLABS_AGENT_ID = "agent_4101m8k0g6r4ezy8c0s6xc0dmssv"
```

Cloud mode deliberately refuses to use an isolated local SQLite database when
the shared backend configuration is missing or invalid. Do not set
`BACKEND_API_URL` to `localhost` or `127.0.0.1` in Cloud Secrets.
Gemini analysis runs on the FastAPI service, so keep `GEMINI_API_KEY` and
`GEMINI_MODEL` on that service rather than duplicating the Gemini key in
Streamlit Secrets.

### Host the FastAPI data service

The API is a separate service and must be deployed to a public HTTPS endpoint.
Configure its environment with the same `BACKEND_API_KEY` and Gemini settings,
including `GEMINI_API_KEY` and `GEMINI_MODEL=gemini-3.5-flash-lite`, and set
`MERCHANTWIN_DB_PATH` to a writable SQLite file on a **persistent volume**, for
example `/var/lib/merchantwin/merchantwin.db`. Keep the service to one active
instance when using SQLite. The API initializes schema and synthetic demo data
on an empty database; existing merchant rows are preserved.

The Streamlit app and the existing ElevenLabs tools should call this same API
service. Configure the nine existing ElevenLabs webhook tools with the public
HTTPS API URLs and an `X-API-Key` header stored in the ElevenLabs tool
configuration. Do not put either API key into browser code or agent prompts.
The app's own FastAPI calls send the key server-side.

For multi-instance or higher-availability production, replace the API's
persistent SQLite file with a managed database; this project currently
implements SQLite and does not provide a database migration for PostgreSQL.

## Voice agent

The existing ElevenLabs agent is embedded using the official widget and a
direct conversation link is provided as a fallback. The agent must allow the
`merchantai.streamlit.app` domain and permit the intended public conversation
access in ElevenLabs. Browsers require HTTPS and microphone permission for live
audio. These account-side settings and a live microphone conversation must be
verified in the ElevenLabs dashboard/browser.

## Verification

Run offline tests with:

```powershell
python -m pytest -q
```

The live Gemini checks are manual diagnostics and are not run during test
collection. No Google or ElevenLabs API key is needed for the offline test
suite.

The application displays a hackathon-prototype disclaimer. Use synthetic
merchant information only; this project is not an official Paytm service.