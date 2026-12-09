# Development setup

[Portfolio](../README.md) · [Architecture](ARCHITECTURE.md) · [API](API.md) · [Deployment](DEPLOYMENT.md)

This repository houses three tracked applications—[Digital-Library](../Digital-Library), [Digital-Library-Mobile](../Digital-Library-Mobile), and [Chitti-AI](../Chitti-AI)—inside one Git root. An optional sibling clone `Chitti-AI-Cloud/` is ignored locally and tracked separately on [Hugging Face](https://huggingface.co/spaces/shivaraj07/chitti-ai/tree/main).

## Prerequisites

- **Node.js 26.x** (`.nvmrc` in `Digital-Library/`) and `npm`
- **Python 3.11+** and [`uv`](https://docs.astral.sh/uv/) (tested with `uv` + locked `Chitti-AI/uv.lock`)
- **Flutter SDK & Android/Xcode toolchains** (`Digital-Library-Mobile/` reports `3.47.2` / Dart `3.13.2`; Android SDK `36`; Xcode on macOS for iOS builds)
- **Ollama** (only required for local AI inference and local document embeddings; not needed if targeting the Vercel deployment or running offline tests)

Never store real secrets in tracked files. Keep `.env`, `.env.local`, `*.local.json`, `android/key.properties`, and `*.jks` out of Git.

---

## 1. Clone the repository

```sh
git clone https://github.com/Shivaraj766/Digital-Library.git DigitalLibraryProject
cd DigitalLibraryProject
```

---

## 2. Next.js website and shared gateway (`Digital-Library`)

```sh
cd Digital-Library
npm ci
cp .env.example .env.local
```

Set the public Supabase values in `.env.local`:

```env
NEXT_PUBLIC_SUPABASE_URL=https://your-project-ref.supabase.co
NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY=sb_publishable_your_public_key

# Local AI mode (default):
CHITTI_PROVIDER=local
CHITTI_BACKEND_URL=http://127.0.0.1:8000
# Optional shared secret matching Chitti-AI/.env:
# CHITTI_BACKEND_SHARED_SECRET=replace-with-local-shared-secret
```

Start and verify:

```sh
npm run dev
# Checks:
npm run lint
node --experimental-vm-modules --test tests/chitti-auth.test.mjs tests/chitti-cloud.test.mjs
npm run build
```

Academic discovery routes work immediately from `public/syllabus_final.json` and `public/syllabus.json` without any AI server running. See [Digital-Library/README.md](../Digital-Library/README.md) for Supabase email templates and `/auth/confirm**` setup.

---

## 3. Local Chitti AI service (`Chitti-AI`)

Install dependencies cleanly without modifying lockfiles:

```sh
cd ../Chitti-AI
uv sync
test -f .env || cp .env.example .env
```

Optional Ollama model setup (local AI & document RAG only):

```sh
# Pull base weights and create the custom chitti:v0.1 model defined by Chitti-AI/Modelfile
ollama pull qwen3:1.7b
ollama create chitti:v0.1 -f Modelfile

# Pull the 22M embedding model for document RAG
ollama pull all-minilm:22m
```

Verify installed models and run the single-worker FastAPI server on loopback:

```sh
curl --fail http://127.0.0.1:11434/api/tags
uv run chitti-ai serve
```

> Keep `MAX_CONCURRENT_REQUESTS=1` and `--workers 1`. Inference gates and local quota locks are process-local and sized for 8 GB unified-memory laptops.

Run checks:

```sh
uv run ruff check .
uv run ruff format --check .
uv run pytest

# Opt-in live inference against Ollama:
uv run pytest -m live tests/integration/test_live.py -v -s
```

By default (`STORAGE_BACKEND=auto` without `SUPABASE_SERVICE_ROLE_KEY`), documents and packed embeddings live locally in `Chitti-AI/data/user_documents/`. To test the PostgreSQL + `pgvector` schema locally or on staging, review [`20261206_document_rag.sql`](../Chitti-AI/supabase/migrations/20261206_document_rag.sql) first and configure `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` in ignored `Chitti-AI/.env`.

---

## 4. Flutter mobile client (`Digital-Library-Mobile`)

### Environment configuration

Flutter reads four compile-time defines via `String.fromEnvironment`:

| Variable | Local development value | Production value |
|---|---|---|
| `APP_ENV` | `"development"` | `"production"` |
| `API_BASE_URL` | `"http://127.0.0.1:3000"` | `"https://digital-library-x8wa.vercel.app"` |
| `SUPABASE_URL` | `https://<project>.supabase.co` | `https://<project>.supabase.co` |
| `SUPABASE_PUBLISHABLE_KEY` | Public `sb_publishable_...` / `anon` key | Public `sb_publishable_...` / `anon` key |

Prepare a local development config or production config from the tracked templates:

```sh
cd ../Digital-Library-Mobile
flutter pub get

cp config/development.example.json config/development.local.json
# Or for production API builds:
cp config/production.example.json config/production.local.json
```

Fill in only your public `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` values inside the ignored `*.local.json` file.

### Run on a physical Android device

To reach a local Next.js server running on your computer over USB debugging:

```sh
adb reverse tcp:3000 tcp:3000
flutter run --dart-define-from-file=config/development.local.json
```

To run against the deployed Vercel backend instead:

```sh
flutter run --dart-define-from-file=config/production.local.json
```

### Offline & live Flutter checks

```sh
flutter analyze --no-pub
flutter test --concurrency=1 test/unit test/widget test/golden

# Opt-in live stream + cancellation check against production or development API:
flutter test --dart-define=RUN_LIVE=true --dart-define-from-file=config/production.local.json test/live/live_chitti_test.dart
```

### Android release APK build

For release signing, configure ignored `Digital-Library-Mobile/android/key.properties` and a local keystore (`*.jks`), then run the verified helper script:

```sh
./tool/build_android_release.sh
# Alternatives:
BUILD_MODE=split-apk ./tool/build_android_release.sh
BUILD_MODE=aab ./tool/build_android_release.sh
```

See [Deployment guide](DEPLOYMENT.md) for the exact certificate inspection commands and cloud service constraints.
