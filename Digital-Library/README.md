# Digital Library

Digital Library is a Next.js App Router application for browsing JNTU syllabus and study materials.

## Requirements

- Node.js 26 LTS (`.nvmrc`)
- npm

## Local development

```bash
npm install
npm run dev
```

Open <http://localhost:3000>.

## Environment variables

Copy `.env.example` to `.env.local` and set `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` to your Supabase project's URL and publishable key. Configure the same values in your deployment platform. Do not commit `.env.local` or put a secret or service-role key in a `NEXT_PUBLIC_` variable.

The `/api/syllabus` route serves data from `public/syllabus_final.json` with in-memory caching and unit-topic enrichment from `public/syllabus.json`. Optionally set `SYLLABUS_DATA_PATH` or `SYLLABUS_API_URL` to use a different source.

## Supabase authentication setup

1. In Supabase **Authentication → Sign In / Providers**, enable Email and email confirmation. Create a project for development if you do not already have one.
2. In **Authentication → URL Configuration**, set Site URL to your production origin, such as `https://library.example.com`. Add `http://localhost:3000/auth/confirm**` and `https://library.example.com/auth/confirm**` to Redirect URLs, replacing the production domain. The wildcard permits the encoded `next` query parameter; keep the host and callback path specific. Add another matching entry if you use a different local port or preview host.
3. In **Authentication → Email Templates**, replace the Confirm signup template with:

   ```html
   <h2>Confirm your Digital Library account</h2>
   <p><a href="{{ .RedirectTo }}&amp;token_hash={{ .TokenHash }}&amp;type=email">Confirm email</a></p>
   ```

   Replace the Reset password template with:

   ```html
   <h2>Reset your Digital Library password</h2>
   <p><a href="{{ .RedirectTo }}&amp;token_hash={{ .TokenHash }}&amp;type=recovery">Reset password</a></p>
   ```

   The application supplies `/auth/confirm?next=…` as `RedirectTo`; these templates append the one-time token hash. Signup confirmation exchanges the token at `/auth/confirm`. For recovery, that route stores the hash in a short-lived HTTP-only cookie; the reset action verifies it immediately before changing the password. An expired or used link must be requested again. Configure both templates before testing.
4. Configure and verify a custom SMTP provider and sender domain in **Authentication → SMTP Settings** for production delivery. Disable email link tracking if it rewrites authentication links. Supabase's default email service is restricted and is not intended for production delivery.

For an end-to-end check, start the app with the project's public values and the settings above, register an email address you control, follow the confirmation email, log in, open a `/subject-pdfs` URL, log out, and repeat with a recovery email. Use a development project for testing.

## Materials access & shared Chitti gateway

Login protects the `/subject-pdfs` page, not the underlying files. The normal units screen opens unit and syllabus links supplied by the public `/api/syllabus` response. Links and paths are also present in publicly served `public/syllabus_final.json` and `public/syllabus.json`; the bundled `src/app/subjects/all_subjects_data.json` includes Google Drive folder links. Google Drive access depends on each folder or file's sharing settings.

This application also serves as the shared same-origin gateway for both the web UI and the native Flutter app (`src/app/api/chitti/*`, `/api/subjects`, `/api/syllabus`, `/api/health`). Academic endpoints are public, while private document endpoints (`/api/chitti/documents/*`) enforce verified Supabase session cookies or mobile `Authorization: Bearer` tokens (`src/lib/chitti/server.js`). General/Library chat supports either local FastAPI/Ollama (`CHITTI_PROVIDER=local`) or signed Hugging Face ZeroGPU (`CHITTI_PROVIDER=huggingface`). See [root architecture](../docs/ARCHITECTURE.md) and [API docs](../docs/API.md).

## Scripts

- `npm run dev` starts the Next.js development server.
- `npm run build` creates a production build.
- `npm run start` serves the production build.
- `npm run lint` runs ESLint with the Next.js Core Web Vitals rules.

## Application structure

```text
src/
├── app/
│   ├── page.jsx, UniversitySelector.jsx, home.css  # home screen
│   ├── branches/                  # route, interactive screen, and styles
│   ├── years/
│   ├── semesters/
│   ├── subjects/                  # includes the all-subjects view and data
│   ├── units/
│   ├── subject-pdfs/              # authenticated materials page
│   ├── login/, signup/, forgot-password/, reset-password/
│   ├── auth/                      # forms, confirmation, and logout
│   ├── api/                       # same-origin server route handlers
│   ├── not-found.jsx, not-found.css
│   ├── route-loading.jsx          # explicit Suspense fallback for route screens
│   ├── base.css, globals.css      # reset and ordered stylesheet imports
│   └── layout.jsx                 # root layout and metadata
├── components/                    # shared components and their styles
│   ├── assistant/                  # Chitti 3D assistant, loaded on demand
│   └── icons/
├── lib/                           # shared API, navigation, syllabus, and Supabase clients
└── proxy.js                       # refreshes auth cookies
public/                            # static assets and local syllabus data
```

Keep each screen and its styles beside its route entry point. Put components used across routes in `src/components` and shared data or navigation helpers in `src/lib`. The `@/` alias resolves to `src/`. Prefer Server Components for static page content; add `'use client'` only to the smallest component that needs state, browser APIs, or event handlers. Large interactive modules should load on demand. The global stylesheet imports the colocated CSS in a fixed order because some selectors are shared across screens.
