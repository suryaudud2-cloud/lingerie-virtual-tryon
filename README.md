# Lingerie Virtual Try-On

Android native app using Kotlin and Jetpack Compose. The source is stored directly in this repository; open the repository root in Android Studio with JDK 17 and Android SDK 35.

## Features
- Choose an adult model photo and a clothing product photo.
- Send both images to a backend using multipart `POST /try-on`.
- Display the returned `result_url`.
- Submit a revision instruction to `POST /revise`.

## Backend contract
- `POST /try-on`: multipart fields `model` and `product`; JSON response `{"result_url":"https://..."}`.
- `POST /revise`: JSON `{"image_url":"https://...","prompt":"..." }`; same JSON response shape.

The Android app is a client only. Image generation requires an inference backend. Gemini API can be used by the backend with a Google AI Studio API key; Vertex AI uses Google Cloud authentication. Keep credentials on the server, never in the Android app. Use HTTPS in production.

## Build
Open the repository root in Android Studio or run `gradle assembleDebug` with JDK 17. GitHub Actions builds the debug APK on every push to `main` and uploads it as an artifact.

Use only consented adult photos and non-explicit fashion catalog outputs.
