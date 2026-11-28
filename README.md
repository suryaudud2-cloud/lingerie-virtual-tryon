# Lingerie Virtual Try-On

Android client built with Kotlin and Jetpack Compose. The complete Android Studio source bundle is `android-app.zip`; extract it to open the project.

## Build

Open the extracted folder in Android Studio with JDK 17 and Android SDK 35, then run `:app:assembleDebug`.

The Android app is a client only. Image generation requires a compatible inference backend implementing `POST /try-on` and `POST /revise`. See the README inside the bundle for the API contract and setup details.

Use only consented adult model photos and non-explicit fashion catalog outputs. Keep API credentials on the backend and use HTTPS in production.
