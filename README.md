# Lingerie Virtual Try-On

Android Kotlin + Jetpack Compose client and a FastAPI image-processing backend.

## Architecture

- `app/`: Android application.
- `backend/`: FastAPI backend that accepts model/product photos and calls Google Gemini Image API.
- `render.yaml`: Render deployment blueprint.
- `.github/workflows/android.yml`: builds the Android debug APK.
- `.github/workflows/backend.yml`: validates the Python backend.

## Backend deployment (Render)

1. Create a Google AI Studio API key at https://aistudio.google.com/apikey.
2. In Render, choose **New → Blueprint**, connect this repository, and deploy the `render.yaml` blueprint.
3. When Render asks for `GEMINI_API_KEY`, enter the key in the Render secret/environment field. Never commit it to GitHub or put it in the Android app.
4. After deployment, open `https://YOUR-SERVICE.onrender.com/health`. It should return `"status":"ok"` and `"api_key_configured":true`.
5. Copy the service base URL into the Android app's API Base URL field. Use HTTPS and do not add a trailing slash.

The default image model is `gemini-2.5-flash-image`. Override it with the `GEMINI_IMAGE_MODEL` environment variable if needed.

## API contract

- `GET /health`: backend status.
- `POST /try-on`: multipart form fields `model` and `product`; response `{"result_url":"https://.../outputs/<id>.png"}`.
- `POST /revise`: JSON `{"image_url":"https://.../outputs/<id>.png","prompt":"..." }`; response uses the same `result_url` shape.
- Images must be JPEG, PNG, or WEBP, maximum 10 MB each and at least 256×256 pixels.

The backend uses Gemini to create a non-explicit adult fashion catalog result. It instructs the model to preserve opaque, complete intimate coverage. Generated files on the free Render filesystem are ephemeral and may disappear when the service restarts or redeploys; use persistent object storage for production.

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
