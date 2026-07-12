# ITR Computation Android App

Native Kotlin/Jetpack Compose client for the ITR Computation API.

## Prerequisites

- Android Studio with Android SDK 37 installed
- JDK 17
- A deployed HTTPS backend, or the local backend for emulator testing

## Open and build

1. Open the `app/android` directory in Android Studio.
2. Allow Gradle sync to download Gradle 9.4.1, AGP 9.2.0 and dependencies.
3. Install Android SDK 37 when prompted.
4. Run on an emulator or device with Android 6.0/API 23 or newer.

Command-line build after the SDK is configured:

```powershell
cd app\android
.\gradlew.bat assembleDebug
```

The debug APK will be written to `app/android/app/build/outputs/apk/debug/app-debug.apk`.

## Backend URL

The production default API URL is:

```text
https://itr-computation.onrender.com
```

The URL remains editable on the app screen. For a backend running on the development computer:

```text
http://10.0.2.2:8080
```

That HTTP exception is permitted only for the Android emulator. Production endpoints must use HTTPS. The production default can be changed in `app/build.gradle.kts` through `DEFAULT_API_BASE_URL`.

## Google Play release

The generated release bundle is unsigned until an owner-controlled upload key is supplied. In Android Studio, use **Build > Generate Signed Bundle / APK**, select **Android App Bundle**, create or select the long-lived upload keystore, and generate the release bundle. Never commit the keystore or its passwords.

Store artwork is under `play-store-assets`. Before submission, host a complete privacy policy at a public URL, add the same policy inside the app, complete the Data safety form, and test the signed bundle on an internal testing track.

## App behavior

- Selects JSON through Android's Storage Access Framework; broad storage permission is not requested.
- Inspects and detects ITR-1, ITR-2, ITR-3 or ITR-4 through the backend.
- Shows assessment year, masked PAN and schema issues before generation.
- Limits selected JSON to 10 MB.
- Stores only the API URL in preferences.
- Keeps one generated PDF in the app cache, replacing the previous file.
- Supports opening, Save As and sharing through Android content URIs.
- Disables Android application backup.

The app is an independent computation aid and is not affiliated with or endorsed
by the Income Tax Department, Government of India. This notice is displayed in
the app and must remain in Play Store disclosures.
