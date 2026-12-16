# Android AI Video Generator

This workspace contains an Android text-to-video app and a small FastAPI cloud backend.
The backend keeps the Replicate API token off the Android device and returns an async job
that the app polls until a video is ready.

## Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export REPLICATE_API_TOKEN="r8_your_token"
export OPENAI_API_KEY="sk-your-openai-api-key"
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

The app's chat screen uses OpenAI's `gpt-4o-mini` model by default. Keep both API
keys on the backend; do not put them in the Android app or commit them to source control.
You can select another OpenAI chat model by setting `OPENAI_MODEL` on the backend.

For Android Emulator, the app uses `http://10.0.2.2:8000/` by default. For a physical
device, set `BACKEND_BASE_URL` to your backend's reachable URL when building:

```bash
./gradlew assembleDebug -PBACKEND_BASE_URL="https://video.example.com/"
```

## Android app

Open this repository in Android Studio, select the `app` module, and run it on Android 8.0+
or a later device.

Video generation requires a running backend and a valid `REPLICATE_API_TOKEN`. The chat
screen additionally requires `OPENAI_API_KEY`. Never place either API key in the Android
app or commit them to source control.