# Lingerie Virtual Try-On

Android Kotlin + Jetpack Compose client and a FastAPI image-processing backend.

## Architecture

- `app/`: Android application.
- `backend/`: FastAPI backend that accepts model/product photos and calls Google Gemini Image API.
- `backend/Dockerfile`: container build for local use or a cloud container service.
- `render.yaml`: optional Render deployment blueprint; deployment is not automatic.
- `.github/workflows/android.yml`: builds the Android debug APK.
- `.github/workflows/backend.yml`: validates the Python backend.

## Important: strict Rp0 hosting

**Google Cloud Run cannot be guaranteed to cost exactly Rp0 with no billing risk.** Cloud Run requires a Google Cloud billing account. Its free tier is a usage allowance, not a hard spending cap; usage beyond the allowance can be charged. Budget alerts notify you but do not reliably stop workloads before charges occur.

There is a second cost boundary: the Gemini image-generation API used by this backend may charge per generated image. Hosting the API for free does not make image generation free.

For a strict no-billing requirement:
1. Do not deploy this backend to Cloud Run.
2. Do not attach a billing account or enter payment details for this project.
3. Run the backend locally on a computer you control, using the instructions below. The Gemini API key still needs an account and its own applicable quota/pricing; do not assume image generation is free.
4. Keep the Android app pointed at a reachable backend only while testing on a trusted network. Do not expose the local development server publicly.

Cloud Run deployment is intentionally not configured or triggered by this repository while the strict Rp0 requirement is in force.

## Optional backend deployment (Render)

The existing `render.yaml` is an optional deployment blueprint, not a zero-cost guarantee. Check the provider's current plan, sleeping/usage rules, and billing terms before deploying.

1. Create a Google AI Studio API key at https://aistudio.google.com/apikey.
2. In Render, choose **New → Blueprint**, connect this repository, and deploy the `render.yaml` blueprint.
3. When Render asks for `GEMINI_API_KEY`, enter the key in the provider's secret/environment field. Never commit it to GitHub or put it in the Android app.
4. After deployment, open `https://YOUR-SERVICE.onrender.com/health`. It should return `"status":"ok"` and `"api_key_configured":true`.
5. Copy the service base URL into the Android app's API Base URL field. Use HTTPS and do not add a trailing slash.

The default image model is `gemini-2.5-flash-image`. Override it with the `GEMINI_IMAGE_MODEL` environment variable if needed. Verify the currently supported model and pricing before use.

## API contract

- `GET /health`: backend status.
- `POST /try-on`: multipart form fields `model` and `product`; response `{"result_url":"https://.../outputs/<id>.png"}`.
- `POST /revise`: JSON `{"image_url":"https://.../outputs/<id>.png","prompt":"..."}`; response uses the same `result_url` shape.
- Images must be JPEG, PNG, or WEBP, maximum 10 MB each and at least 256×256 pixels.

The backend requests a non-explicit adult fashion catalog result with opaque, complete intimate coverage. Generated files are stored on the backend filesystem; ephemeral hosting files may disappear when the service restarts or redeploys. Use persistent object storage for production.

## Local backend development

Requires Python 3.11+ and a Gemini API key.

```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
# Windows PowerShell: $env:GEMINI_API_KEY="YOUR_KEY"
# macOS/Linux: export GEMINI_API_KEY="YOUR_KEY"
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## Android build

Open the repository root in Android Studio with JDK 17 and Android SDK 35, or run the Android CI workflow. GitHub Actions uploads the debug APK as an artifact.

Use only consented adult photos. Do not upload images of minors or images without the subject's permission. The backend does not bypass Gemini safety controls.
