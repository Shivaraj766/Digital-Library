> Historical record: the projects were subsequently consolidated into one repository. See [MONOREPO.md](MONOREPO.md) for the current layout and push command.

# Digital Library — Local Git Commit Report

Date: 2026-12-08 (Asia/Kolkata).

Created **98 non-empty local Conventional Commits**: 35 website, 25 AI backend, 38 Flutter. No pushes, deployments, pull requests, history rewrites, branch renames, author configuration changes, or empty commits. The 98 boundaries follow actual features, migrations, tests and documentation; no extra changes were manufactured to reach 100.

## Repository audit and result

The parent workspace is not a Git repository. The website retained its existing `main` branch and history through `f62459c`. Chitti-AI already had an unborn `main` branch; its first commits were created there. The mobile directory had no repository, so only that directory was initialized on `main`. No submodules or pre-existing staged changes were found.

| Repository | Branch | New commits | Final HEAD | Remote |
|---|---|---:|---|---|
| Digital-Library | main | 35 | `58cbc0d7a8f51677f3c44f94d2062792f60956f5` | origin: https://github.com/Shivaraj766/Digital-Library.git |
| Chitti-AI | main | 25 | `b211a64dd76ff8ee8b7b830643476dea2a60a30d` | None configured |
| Digital-Library-Mobile | main | 38 | `e98548853cf1000a29e82514afab896f0a31140f` | None configured |

## Validation executed for this commit task

| Project | Command | Actual result |
|---|---|---|
| Website | `node --experimental-vm-modules --test tests/chitti-auth.test.mjs` | 33 passed, 0 failed |
| Website | `npm run lint` | Passed |
| Website | `npm run build` | Passed; 23 routes generated |
| AI | `uv run --offline pytest` | 159 passed; 3 opt-in live tests deselected; 5 PyMuPDF/SWIG deprecation warnings |
| AI | `uv run --offline ruff check .` | Passed |
| AI | `uv run --offline ruff format --check .` | Passed; 55 files already formatted |
| Flutter | `flutter analyze` | No issues found |
| Flutter | `flutter test` | 33 passed; 1 opt-in live test skipped |
| Git | Per-commit staged-path, blob/hash, credential-pattern and `git diff --cached --check` checks | Passed for all 98 commits |
| Git | Final `git show --format= --check` on every new commit | Passed for all 98 commits |

The first gateway-test invocation omitted `--experimental-vm-modules` and failed because `SourceTextModule` was unavailable. It passed with the documented flag; no code change or test suppression was used. Website lint, build and gateway tests were repeated after the whitespace cleanup and passed. Python/Flutter tests exercised the same source content that was committed; commits changed only Git state.

The shell used Node.js v24.14.0 while package.json requests 26.x. Production validation under the declared Node version remains advisable. Live Ollama tests, real Supabase-account journeys and physical-device tests were not rerun during this Git organization task. The existing HANDOFF.md records earlier live results; those are not claimed as new executions.

Existing Android debug APK (201,461,243 bytes) and iOS Runner.app directories were verified present. Android/iOS builds were not rerun for this source-preserving commit task. No release AAB was found; release signing and store readiness are not verified.

## Preservation and security review

- Recorded initial branches, remotes, statuses, patches and SHA-256 hashes before staging. All 328 baseline files still exist; no unexpected content changes were found.
- Removed `.env.development` and `.env.production` from the website index while preserving both local files. Their current contents are comments; previous tracked values were public Vite URL/environment settings. Existing history was preserved.
- Added `/config.json` to the mobile ignore rules. Local deployment settings remain on disk and untracked; safe example configs are committed.
- Removed trailing whitespace from 18 migrated website JSX/CSS files to satisfy diff checks. Original bytes were retained in the private temporary audit backup; verification confirmed whitespace-only differences. No feature behavior was intentionally changed.
- Corrected Git index path casing for the `Components` to `components` migration on the case-insensitive macOS filesystem.
- Scanned proposed and final tracked text plus existing website history for common private-key, GitHub-token, Supabase-secret, AWS-access-key and JWT patterns. No matching credentials were found. This is a pattern-based review, not proof that arbitrary secrets cannot exist.
- No real environment files, local user-document storage, model weights, local databases, keystores, build output or caches were added. Synthetic document fixtures are explicitly test data.
- No credentials requiring rotation were identified by these checks. Do not infer that previously published credentials would be safe solely from a clean pattern scan.
- The existing `public/chitti-auth-check.html` browser test harness remains committed alongside its test copy. It uses real authenticated endpoints and creates a synthetic document when manually run; decide whether to remove or restrict this publicly served diagnostic before deployment.
- The university icon retains Noun Project/Buildhouse10 attribution, but redistribution permission remains unverified as documented in ASSET_PROVENANCE.md.

The initial migrations span multiple dependency-related commits; intermediate snapshots are not all independently buildable. Final assembled trees passed the checks above. No artificial intermediate source versions were invented to suggest past development history.

## Final status and intentionally ignored files

All three `git status --porcelain=v1` outputs are empty: no staged changes, unstaged changes or untracked non-ignored source remains. The following is actual final status evidence:

### Digital-Library

```text
## main...origin/main [ahead 35]
```

Intentionally ignored paths reported by Git:

```text
.DS_Store
.env.development
.env.local
.env.production
.next/
node_modules/
```

### Chitti-AI

```text
## main
```

Intentionally ignored paths reported by Git:

```text
.env
.pytest_cache/
.ruff_cache/
.venv/
data/user_documents/
src/chitti_ai/__pycache__/
src/chitti_ai/api/__pycache__/
src/chitti_ai/core/__pycache__/
src/chitti_ai/datasets/__pycache__/
src/chitti_ai/documents/__pycache__/
src/chitti_ai/integrations/__pycache__/
src/chitti_ai/schemas/__pycache__/
src/chitti_ai/services/__pycache__/
tests/__pycache__/
tests/integration/__pycache__/
tests/unit/__pycache__/
```

### Digital-Library-Mobile

```text
## main
```

Intentionally ignored paths reported by Git:

```text
.DS_Store
.dart_tool/
.flutter-plugins-dependencies
.idea/
android/.gradle/
android/app/src/main/java/
android/app/src/main/java/io/
android/app/src/main/java/io/flutter/
android/app/src/main/java/io/flutter/plugins/
android/app/src/main/java/io/flutter/plugins/GeneratedPluginRegistrant.java
android/digital_library_android.iml
android/gradle/wrapper/gradle-wrapper.jar
android/gradlew
android/gradlew.bat
android/local.properties
build/
config.json
config/development.local.json
digital_library.iml
docs/references/
ios/Flutter/Generated.xcconfig
ios/Flutter/ephemeral/
ios/Flutter/flutter_export_environment.sh
ios/Runner/GeneratedPluginRegistrant.h
ios/Runner/GeneratedPluginRegistrant.m
```

The parent is intentionally not a repository. `GIT_COMMIT_PLAN.md` and this `GIT_COMMIT_REPORT.md` are workspace-level delivery artifacts outside the three repositories. Private audit patches and manifests remain under `/tmp/digital-library-commit-audit`; they were not committed.

## Deployment readiness

Local history organization is complete. Production release is not certified: real two-user Supabase and RLS checks, email/deep-link verification, physical-device integration/profiling, release AAB validation, Android/iOS signing, HTTPS production settings and asset-license confirmation remain. Existing build artifacts and deterministic tests do not establish complete functional or visual parity.

## Push commands — provided only, not executed

The website remote exists:

```sh
git -C "/Users/shivarajsingh/DigitalLibraryProject/Digital-Library" push origin main
```

The AI and mobile repositories have no remote URLs configured, so a runnable destination-specific push command cannot be supplied without inventing a remote. After choosing or creating the correct remote repositories, replace the placeholders and run:

```sh
git -C "/Users/shivarajsingh/DigitalLibraryProject/Chitti-AI" remote add origin <CHITTI_AI_REMOTE_URL>
git -C "/Users/shivarajsingh/DigitalLibraryProject/Chitti-AI" push -u origin main
git -C "/Users/shivarajsingh/DigitalLibraryProject/Digital-Library-Mobile" remote add origin <DIGITAL_LIBRARY_MOBILE_REMOTE_URL>
git -C "/Users/shivarajsingh/DigitalLibraryProject/Digital-Library-Mobile" push -u origin main
```

Remote state was not fetched or changed. Do not force-push if a remote rejects the push; reconcile its history first.

## Complete commit ledger

Hashes and subjects below were cross-checked against actual `git log`. File statuses come from `git diff-tree --root --no-renames`; relocations therefore appear as explicit delete/add pairs. `A` = added, `M` = modified, `D` = deleted from Git (the environment files remain on disk).

### Digital-Library

#### 1. security(config): stop tracking local environment files

Commit: `99fbc52590d0977925e795834eef24493ee830a2`

- `D` `.env.development`
- `A` `.env.example`
- `D` `.env.production`
- `M` `.gitignore`

#### 2. build(next): replace Vite tooling with Next.js

Commit: `87d9f87034bda3425012ee03c6e5d8ed9468b53e`

- `A` `.nvmrc`
- `A` `AGENTS.md`
- `M` `eslint.config.js`
- `D` `index.html`
- `A` `jsconfig.json`
- `M` `package-lock.json`
- `M` `package.json`
- `D` `public/vite.svg`
- `D` `src/assets/react.svg`
- `D` `vercel.json`
- `D` `vite.config.js`

#### 3. refactor(navigation): adapt route helpers to Next.js

Commit: `1e21ba10d105a904c1a045531330538c57132200`

- `A` `src/lib/navigation.js`

#### 4. refactor(ui): migrate shared library cards

Commit: `f9aa9fe66056b41bde6310269c9e0e1aeb6c2df5`

- `D` `src/Components/Card/index.css`
- `D` `src/Components/Card/index.jsx`
- `A` `src/components/Card.css`
- `A` `src/components/Card.jsx`

#### 5. refactor(ui): relocate the shared error boundary

Commit: `919ce888f51d92c25678cb4034e29381b3f302d0`

- `D` `src/Components/ErrorBoundary.jsx`
- `A` `src/components/SharedErrorBoundary.jsx`

#### 6. refactor(branding): consolidate university icon components

Commit: `d0bf6c441c4b99c483a212d97a24f50173c40032`

- `D` `src/Components/GraduationCapIcon.jsx`
- `D` `src/Components/UniversityIcon.jsx`
- `A` `src/components/icons/UniversityIcon.jsx`

#### 7. feat(ui): add shared library headers and backgrounds

Commit: `40f7604e46d5256fac2f8afa9e30a5e4fcf694a5`

- `A` `src/components/DecorativeBackground.jsx`
- `A` `src/components/LibraryPageHeader.jsx`

#### 8. feat(syllabus): cache and enrich academic source data

Commit: `2fee42bfe1aad5f599bdb0c4e191518f8ef8674e`

- `A` `src/lib/syllabus-store.js`
- `D` `src/utils/syllabus.js`

#### 9. refactor(api): use same-origin academic data requests

Commit: `df92dc8108889eba35b9bb849ef41ec0dae3377f`

- `D` `src/config/api.js`
- `A` `src/lib/api.js`

#### 10. feat(api): expose syllabus and service health routes

Commit: `41203f3c6cbe9f3946cbdf104e675c6da3699901`

- `A` `src/app/api/health/route.js`
- `A` `src/app/api/syllabus/route.js`

#### 11. feat(auth): configure Supabase server sessions and refresh

Commit: `9f975836e1003bf36ce1293fefd8d1310da1a5c2`

- `A` `src/lib/supabase/config.js`
- `A` `src/lib/supabase/server.js`
- `A` `src/proxy.js`

#### 12. security(auth): constrain authentication redirect targets

Commit: `a6dac0ff954064dbefe19855e198c3f354591e7d`

- `A` `src/lib/auth/redirect.js`

#### 13. feat(auth): implement validated account form actions

Commit: `96ebca58161590a68e146de8904e0b7643cc150a`

- `A` `src/app/auth/AuthForm.jsx`
- `A` `src/app/auth/actions.js`
- `A` `src/app/auth/auth.css`

#### 14. feat(auth): add login signup and email confirmation routes

Commit: `7458762a458e610c4443d07d3d6fdc4f42d101a2`

- `A` `src/app/auth/confirm/route.js`
- `A` `src/app/login/page.jsx`
- `A` `src/app/signup/page.jsx`

#### 15. feat(auth): add password recovery and reset pages

Commit: `014f9915e7ebfe28ec477ad0262770de1d6b8f59`

- `A` `src/app/forgot-password/page.jsx`
- `A` `src/app/reset-password/page.jsx`

#### 16. feat(navigation): connect account actions to the library header

Commit: `d7c4a1dba2976b4524079b7e86f1798f947f36d5`

- `D` `src/Components/Navbar/index.css`
- `D` `src/Components/Navbar/index.jsx`
- `A` `src/app/auth/signout/actions.js`
- `A` `src/components/Navbar.css`
- `A` `src/components/Navbar.jsx`

#### 17. refactor(home): migrate university selection to the App Router

Commit: `2c55221d054f255afe494335a29068e1fe4d9235`

- `D` `src/Pages/HomePage/index.css`
- `D` `src/Pages/HomePage/index.jsx`
- `A` `src/app/UniversitySelector.jsx`
- `A` `src/app/home.css`
- `A` `src/app/page.jsx`

#### 18. refactor(branches): migrate branch selection

Commit: `b21564c6efd9303e189bc51c45dfa3e00777cc62`

- `D` `src/Pages/BranchPage/index.css`
- `D` `src/Pages/BranchPage/index.jsx`
- `A` `src/app/branches/BranchPage.jsx`
- `A` `src/app/branches/branches.css`
- `A` `src/app/branches/page.jsx`

#### 19. refactor(years): migrate academic year navigation

Commit: `0b396eac48e70aee91fd0eccb35557916020dd2e`

- `D` `src/Pages/YearPage/index.css`
- `D` `src/Pages/YearPage/index.jsx`
- `A` `src/app/years/YearPage.jsx`
- `A` `src/app/years/page.jsx`
- `A` `src/app/years/years.css`

#### 20. refactor(semesters): migrate semester selection

Commit: `d3bdbd460234a0925380eec48382f03bf5137de2`

- `D` `src/Pages/SemesterPage/index.css`
- `D` `src/Pages/SemesterPage/index.jsx`
- `A` `src/app/semesters/SemesterPage.jsx`
- `A` `src/app/semesters/page.jsx`
- `A` `src/app/semesters/semesters.css`

#### 21. refactor(subjects): migrate subject browsing

Commit: `eb81b3616715a0663144726d1dc3dcffd7ffccaf`

- `D` `src/Pages/SubjectPage/index.css`
- `D` `src/Pages/SubjectPage/index.jsx`
- `A` `src/app/subjects/SubjectPage.jsx`
- `A` `src/app/subjects/page.jsx`
- `A` `src/app/subjects/subjects.css`

#### 22. refactor(units): migrate unit topics and resource links

Commit: `75bb79e09621530538ef7060bfe3d1b33f059c84`

- `D` `src/Pages/UnitPage/index.css`
- `D` `src/Pages/UnitPage/index.jsx`
- `D` `src/Pages/UnitPage/index_clean.css`
- `A` `src/app/units/UnitPage.jsx`
- `A` `src/app/units/page.jsx`
- `A` `src/app/units/units.css`

#### 23. feat(search): migrate the all-subject catalogue view

Commit: `76fac588e07bb0f95ec2c9ddb4ca3c6cdded143d`

- `D` `src/Pages/ViewAllSubjects/all_subjects_data.json`
- `D` `src/Pages/ViewAllSubjects/index.css`
- `D` `src/Pages/ViewAllSubjects/index.jsx`
- `A` `src/app/subjects/ViewAllSubjects.jsx`
- `A` `src/app/subjects/all_subjects_data.json`
- `A` `src/app/subjects/view-all-subjects.css`

#### 24. feat(api): expose filtered subject catalogue queries

Commit: `1a5df01a33304f4bc10507dcbbbfc9c643cd4abe`

- `A` `src/app/api/subjects/route.js`

#### 25. feat(materials): protect the study materials route

Commit: `6398a6b68fef2a73d40725bb6edfe08922d75641`

- `D` `src/Pages/SubjectPDFs/index.css`
- `D` `src/Pages/SubjectPDFs/index.jsx`
- `A` `src/app/subject-pdfs/SubjectPDFs.jsx`
- `A` `src/app/subject-pdfs/materials.css`
- `A` `src/app/subject-pdfs/page.jsx`

#### 26. refactor(app): compose Next.js layouts loading and not-found states

Commit: `599c6ff0fa25299294f687aae8e705d2499bd69f`

- `D` `src/App.css`
- `D` `src/App.jsx`
- `D` `src/Pages/NotFound/index.css`
- `D` `src/Pages/NotFound/index.jsx`
- `A` `src/app/base.css`
- `A` `src/app/globals.css`
- `A` `src/app/layout.jsx`
- `A` `src/app/not-found.css`
- `A` `src/app/not-found.jsx`
- `A` `src/app/route-loading.jsx`
- `D` `src/index.css`
- `D` `src/main.jsx`

#### 27. security(chitti): verify cookie and bearer gateway identities

Commit: `3f8bde67aef0f0915931704258b2ae7fd5318eba`

- `A` `src/lib/chitti/server.js`

#### 28. feat(chitti): proxy chat and cancellable streaming responses

Commit: `19c077576e7179a2d74048a123f25100c7093a29`

- `A` `src/app/api/chitti/chat/route.js`
- `A` `src/app/api/chitti/chat/stream/route.js`

#### 29. feat(documents): proxy authenticated document operations

Commit: `f09b8c376458afa71afbd486a40afdc820019ace`

- `A` `src/app/api/chitti/documents/[id]/route.js`
- `A` `src/app/api/chitti/documents/route.js`
- `A` `src/app/api/chitti/documents/search/route.js`
- `A` `src/app/api/chitti/documents/upload/route.js`

#### 30. feat(chitti): expose upstream model health

Commit: `6e7339a111f118f31364dbfee65301c97d097876`

- `A` `src/app/api/chitti/health/route.js`

#### 31. feat(chitti): add document-aware streaming chat interface

Commit: `06d45c0e186f6cc653573eaaa99ded9155b47da6`

- `D` `src/ChittiRobo/chatbot.css`
- `D` `src/ChittiRobo/chatbot.jsx`
- `A` `src/components/assistant/ChatBot.css`
- `A` `src/components/assistant/ChatBot.jsx`

#### 32. perf(chitti): load the animated assistant on demand

Commit: `e94e749f600400b2b62153cc8abac50d9d1860ca`

- `D` `src/ChittiRobo/index.css`
- `D` `src/ChittiRobo/index.jsx`
- `A` `src/components/assistant/ChittiRobo.css`
- `A` `src/components/assistant/ChittiRobo.jsx`
- `A` `src/components/assistant/LazyChittiRobo.jsx`

#### 33. test(gateway): cover verified identities and document authorization

Commit: `62adae812f78a6ade88c85ec89ba3a294a9859bd`

- `A` `tests/chitti-auth.test.mjs`

#### 34. test(chitti): add an interactive authenticated browser harness

Commit: `3a3095c5c5cd48421b3fef96aee0f18b86121722`

- `A` `public/chitti-auth-check.html`
- `A` `tests/chitti-browser-auth.html`

#### 35. docs(web): document Next.js setup and access boundaries

Commit: `58cbc0d7a8f51677f3c44f94d2062792f60956f5`

- `M` `README.md`

### Chitti-AI

#### 36. chore(repo): define Python workspace and private artifact exclusions

Commit: `1214b0f64c9d38200e53e9c65d56a0881ba331cf`

- `A` `.env.example`
- `A` `.gitignore`
- `A` `.python-version`
- `A` `AGENTS.md`
- `A` `data/manifests/.gitkeep`
- `A` `data/processed/.gitkeep`
- `A` `data/raw/pdfs/.gitkeep`
- `A` `data/raw/syllabus/.gitkeep`

#### 37. build(python): pin FastAPI and document processing dependencies

Commit: `3cbd5869a6c362902518c1e438fbc7e33777ade8`

- `A` `pyproject.toml`
- `A` `uv.lock`

#### 38. feat(core): validate service settings and safe API errors

Commit: `5da2ec4652c64e603b128b5610d800bba089bdd2`

- `A` `src/chitti_ai/core/__init__.py`
- `A` `src/chitti_ai/core/config.py`
- `A` `src/chitti_ai/core/errors.py`
- `A` `src/chitti_ai/schemas/__init__.py`
- `A` `src/chitti_ai/schemas/errors.py`

#### 39. feat(chat): define bounded chat request and response schemas

Commit: `3bddbdfc5d54d16566c6f8502d26b8ce2cae64d0`

- `A` `src/chitti_ai/schemas/chat.py`

#### 40. feat(documents): define document metadata and search contracts

Commit: `65aeb57e45ffbeda7711a8fd83a51ea191c50532`

- `A` `src/chitti_ai/documents/__init__.py`
- `A` `src/chitti_ai/documents/models.py`
- `A` `src/chitti_ai/schemas/documents.py`

#### 41. feat(auth): verify Supabase and internal service credentials

Commit: `85cf4dfc91a6a074b769a02b67d4e7552f2f300a`

- `A` `src/chitti_ai/core/auth.py`
- `A` `tests/unit/test_auth.py`

#### 42. feat(ollama): implement streaming generation and embeddings

Commit: `6232434632fe4a1ee79adf1515e149a95d873e87`

- `A` `src/chitti_ai/integrations/__init__.py`
- `A` `src/chitti_ai/integrations/ollama.py`
- `A` `tests/unit/test_ollama.py`

#### 43. feat(streaming): propagate disconnect cancellation to chat work

Commit: `e9edec0079740691176e08c272bc3d5ea47a1030`

- `A` `src/chitti_ai/api/__init__.py`
- `A` `src/chitti_ai/api/transport.py`

#### 44. feat(documents): validate extract and chunk supported uploads

Commit: `70f43e70089f8f01b15d30334c5710b6c004c1ff`

- `A` `src/chitti_ai/documents/chunker.py`
- `A` `src/chitti_ai/documents/extractor.py`
- `A` `src/chitti_ai/documents/validation.py`

#### 45. feat(storage): persist owner-scoped documents and vectors

Commit: `85cad7e728b7f77d1106da79fda275a710b51fa6`

- `A` `src/chitti_ai/documents/store.py`
- `A` `supabase/migrations/20261206_document_rag.sql`

#### 46. feat(rag): retrieve grounded context and source citations

Commit: `5b8b6bd1f1d3de9566ffd3d23ea1af5aa55a3ffd`

- `A` `src/chitti_ai/services/__init__.py`
- `A` `src/chitti_ai/services/rag.py`
- `A` `tests/unit/test_embeddings_and_rag.py`

#### 47. feat(documents): orchestrate indexing and document lifecycle

Commit: `c4f99a2b912d16f71be8938e6f8726bb750c48f4`

- `A` `src/chitti_ai/services/documents.py`
- `A` `tests/unit/test_documents_pipeline.py`

#### 48. feat(chat): coordinate generation admission and cancellation

Commit: `783fb57cafe36a92e94eabc4a57aa8f617a4a7c0`

- `A` `src/chitti_ai/services/chat.py`
- `A` `tests/unit/test_chat_service.py`

#### 49. feat(api): expose chat health and document endpoints

Commit: `feee9280904ae3ac84dba4790dc19659b0a230d0`

- `A` `src/chitti_ai/api/routes.py`

#### 50. feat(server): wire service lifecycle and command entry points

Commit: `44051ebfe010e5fd7c44d2c28e0373a932090862`

- `A` `src/chitti_ai/__init__.py`
- `A` `src/chitti_ai/__main__.py`
- `A` `src/chitti_ai/app.py`
- `A` `src/chitti_ai/cli.py`

#### 51. feat(datasets): preserve source provenance and normalize extracted text

Commit: `77584b96cb155cf535aac1574b53b9b8601d70e2`

- `A` `src/chitti_ai/datasets/__init__.py`
- `A` `src/chitti_ai/datasets/models.py`
- `A` `src/chitti_ai/datasets/text.py`

#### 52. feat(datasets): process academic PDFs into audited datasets

Commit: `50079fc6ef95f89a9ad1f2226c3ded1db1f78464`

- `A` `src/chitti_ai/datasets/cli.py`
- `A` `src/chitti_ai/datasets/pipeline.py`
- `A` `tests/integration/test_dataset_cli.py`
- `A` `tests/unit/test_datasets.py`

#### 53. test(core): add deterministic fixtures and configuration coverage

Commit: `7a1e34eba96a2b2eb28de0f28a29f8b573f5c6e1`

- `A` `tests/__init__.py`
- `A` `tests/conftest.py`
- `A` `tests/helpers.py`
- `A` `tests/unit/test_config_and_schemas.py`

#### 54. test(api): verify chat transport and document access boundaries

Commit: `8a8fb2f9bebee4d159e9e654c0b55390854f3168`

- `A` `tests/integration/test_api.py`
- `A` `tests/integration/test_documents_api.py`

#### 55. test(live): exercise installed models and authenticated document formats

Commit: `4392eb455139e56936d21461225a3d4a3fdd95c0`

- `A` `tests/fixtures/auth-e2e.txt`
- `A` `tests/integration/test_live.py`
- `A` `tests/integration/test_live_auth.py`

#### 56. build(model): define the local educational assistant prompt

Commit: `d896482b48b090a8dcab890945cf2e50532c1e8b`

- `A` `Modelfile`

#### 57. docs(api): describe service contracts and runtime architecture

Commit: `6818aa371e81b34d8e0a29b7d40a27ae0e949dbc`

- `A` `docs/API.md`
- `A` `docs/ARCHITECTURE.md`

#### 58. docs(datasets): document provenance and processing commands

Commit: `b781c3bb2cd2ac63d704230c4dd0ec90d0466ddb`

- `A` `docs/DATASETS.md`

#### 59. docs(validation): record RAG checks and development roadmap

Commit: `22977af57b0bea0631859893ea4244b75e2c026e`

- `A` `docs/PHASE1_VALIDATION.md`
- `A` `docs/PHASE2_RAG.md`
- `A` `docs/ROADMAP.md`

#### 60. docs(setup): explain local inference and authenticated RAG setup

Commit: `b211a64dd76ff8ee8b7b830643476dea2a60a30d`

- `A` `README.md`

### Digital-Library-Mobile

#### 61. chore(flutter): define repository metadata and analysis rules

Commit: `3ea48caeb8c4d6f42427390fac58041f07e54111`

- `A` `.gitignore`
- `A` `.metadata`
- `A` `AGENTS.md`
- `A` `analysis_options.yaml`

#### 62. build(flutter): lock native application dependencies

Commit: `7a60ce65737d379c495d305cf08fb59e750d02f5`

- `A` `pubspec.lock`
- `A` `pubspec.yaml`

#### 63. build(android): configure native activity permissions and Gradle

Commit: `9665a7d81a1d1626f7e034447f7d690ea8239e61`

- `A` `android/.gitignore`
- `A` `android/app/build.gradle.kts`
- `A` `android/app/src/debug/AndroidManifest.xml`
- `A` `android/app/src/main/AndroidManifest.xml`
- `A` `android/app/src/main/kotlin/com/digitallibrary/digital_library/MainActivity.kt`
- `A` `android/app/src/main/res/drawable-v21/launch_background.xml`
- `A` `android/app/src/main/res/drawable/launch_background.xml`
- `A` `android/app/src/main/res/mipmap-hdpi/ic_launcher.png`
- `A` `android/app/src/main/res/mipmap-mdpi/ic_launcher.png`
- `A` `android/app/src/main/res/mipmap-xhdpi/ic_launcher.png`
- `A` `android/app/src/main/res/mipmap-xxhdpi/ic_launcher.png`
- `A` `android/app/src/main/res/mipmap-xxxhdpi/ic_launcher.png`
- `A` `android/app/src/main/res/values-night/styles.xml`
- `A` `android/app/src/main/res/values/styles.xml`
- `A` `android/app/src/profile/AndroidManifest.xml`
- `A` `android/build.gradle.kts`
- `A` `android/gradle.properties`
- `A` `android/gradle/wrapper/gradle-wrapper.properties`
- `A` `android/settings.gradle.kts`

#### 64. build(ios): configure native runner deep links and launch assets

Commit: `7ee2926473478062f2aeb6caa9319beea5a947a6`

- `A` `ios/.gitignore`
- `A` `ios/Flutter/AppFrameworkInfo.plist`
- `A` `ios/Flutter/Debug.xcconfig`
- `A` `ios/Flutter/Release.xcconfig`
- `A` `ios/Runner.xcodeproj/project.pbxproj`
- `A` `ios/Runner.xcodeproj/project.xcworkspace/contents.xcworkspacedata`
- `A` `ios/Runner.xcodeproj/project.xcworkspace/xcshareddata/IDEWorkspaceChecks.plist`
- `A` `ios/Runner.xcodeproj/project.xcworkspace/xcshareddata/WorkspaceSettings.xcsettings`
- `A` `ios/Runner.xcodeproj/xcshareddata/xcschemes/Runner.xcscheme`
- `A` `ios/Runner.xcworkspace/contents.xcworkspacedata`
- `A` `ios/Runner.xcworkspace/xcshareddata/IDEWorkspaceChecks.plist`
- `A` `ios/Runner.xcworkspace/xcshareddata/WorkspaceSettings.xcsettings`
- `A` `ios/Runner/AppDelegate.swift`
- `A` `ios/Runner/Assets.xcassets/AppIcon.appiconset/Contents.json`
- `A` `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-1024x1024@1x.png`
- `A` `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-20x20@1x.png`
- `A` `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-20x20@2x.png`
- `A` `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-20x20@3x.png`
- `A` `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-29x29@1x.png`
- `A` `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-29x29@2x.png`
- `A` `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-29x29@3x.png`
- `A` `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-40x40@1x.png`
- `A` `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-40x40@2x.png`
- `A` `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-40x40@3x.png`
- `A` `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-60x60@2x.png`
- `A` `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-60x60@3x.png`
- `A` `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-76x76@1x.png`
- `A` `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-76x76@2x.png`
- `A` `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-83.5x83.5@2x.png`
- `A` `ios/Runner/Assets.xcassets/LaunchImage.imageset/Contents.json`
- `A` `ios/Runner/Assets.xcassets/LaunchImage.imageset/LaunchImage.png`
- `A` `ios/Runner/Assets.xcassets/LaunchImage.imageset/LaunchImage@2x.png`
- `A` `ios/Runner/Assets.xcassets/LaunchImage.imageset/LaunchImage@3x.png`
- `A` `ios/Runner/Assets.xcassets/LaunchImage.imageset/README.md`
- `A` `ios/Runner/Base.lproj/LaunchScreen.storyboard`
- `A` `ios/Runner/Base.lproj/Main.storyboard`
- `A` `ios/Runner/Info.plist`
- `A` `ios/Runner/Runner-Bridging-Header.h`
- `A` `ios/Runner/SceneDelegate.swift`
- `A` `ios/RunnerTests/RunnerTests.swift`

#### 65. feat(config): validate public development and production settings

Commit: `d0afbc78aa6e5717d1d65b7ac86bcd6cac7b9f3a`

- `A` `config/development.example.json`
- `A` `config/production.example.json`
- `A` `lib/src/core/config/app_config.dart`

#### 66. security(session): persist Supabase sessions in secure storage

Commit: `3cc73f4a62beab2b60b127acf8fa7ffb1c5d05c4`

- `A` `lib/src/core/storage/secure_session_storage.dart`

#### 67. feat(network): authenticate same-origin requests and normalize errors

Commit: `5347481e65f66a00d67c0c18adba6c27c51abfce`

- `A` `lib/src/core/network/api_client.dart`

#### 68. feat(streaming): decode fragmented UTF-8 server-sent events

Commit: `f46f3f122ebabb202c2c63d473ff1478af4d44e6`

- `A` `lib/src/core/network/sse.dart`
- `A` `test/unit/sse_test.dart`

#### 69. feat(auth): validate account inputs and reject privileged config

Commit: `1b275d2932ae1f7f5d5f01e58754970e64900801`

- `A` `lib/src/core/authentication/validation.dart`
- `A` `test/unit/auth_config_test.dart`

#### 70. feat(theme): reproduce library typography colors and surfaces

Commit: `e6e2f800f4b5346de4a73271029d206509c44d27`

- `A` `lib/src/design_system/theme/library_theme.dart`

#### 71. feat(ui): add native library selection cards

Commit: `18cd652e409a6e68bc6dceb4cbd311a5f63603d7`

- `A` `lib/src/design_system/widgets/library_card.dart`

#### 72. feat(branding): reuse library logos with reproducible icon generation

Commit: `4488616998be76c4f448f0c36ff14b98714b6390`

- `A` `assets/logos/app-icon.png`
- `A` `assets/logos/universityIcon.svg`
- `A` `docs/ASSET_PROVENANCE.md`
- `A` `docs/LUCIDE_LICENSE`
- `A` `lib/src/design_system/widgets/library_logo.dart`
- `A` `tool/generate_branding.cjs`

#### 73. feat(syllabus): query and map the shared academic catalogue

Commit: `43a245b226cb470bed092e955ffcf3d7b43de3d3`

- `A` `lib/src/features/syllabus/data/syllabus_repository.dart`

#### 74. feat(auth): manage native Supabase account operations

Commit: `0965e78c0b8ed00cbf54abbe24e221fedf260c1d`

- `A` `lib/src/features/auth/data/auth_repository.dart`

#### 75. feat(chitti): connect streaming chat and document repository

Commit: `ee1770bc613e3ae805960a07a63970d1087dfddd`

- `A` `lib/src/features/chitti/data/chitti_repository.dart`

#### 76. feat(providers): share configured services through Riverpod

Commit: `7db9e731fd6eb5e2d14da9a775acf4e6ed0b958d`

- `A` `lib/src/shared/providers/services.dart`

#### 77. feat(shell): add responsive native library navigation

Commit: `0e11e6d653bc529a96c5e339d52adf914691ba6b`

- `A` `lib/src/shared/widgets/library_scaffold.dart`

#### 78. feat(documents): view share and clean up downloaded resources

Commit: `c45dd1fbedd0d80b87455f2eb79291cf55a3b725`

- `A` `lib/src/features/documents/presentation/document_screen.dart`
- `A` `lib/src/features/documents/presentation/open_resource.dart`

#### 79. feat(home): render university selection with native interactions

Commit: `3f9332929f46821893a53b77b48df600b489ce94`

- `A` `lib/src/features/home/presentation/home_screen.dart`

#### 80. feat(catalog): browse branches years semesters subjects and units

Commit: `f56ab58e94a5ccf809c175692f9db2cdab20fcb3`

- `A` `lib/src/features/subjects/presentation/catalog_screen.dart`

#### 81. feat(search): filter academic subjects in a native sheet

Commit: `d0d8990a5776d1c0d5c7569d185f3ffa66496d25`

- `A` `lib/src/features/search/presentation/subject_search_sheet.dart`

#### 82. feat(materials): display authenticated study resource cards

Commit: `b8eccf9e14f533270deed628af67326bfcf0f6aa`

- `A` `lib/src/features/resources/presentation/materials_screen.dart`

#### 83. feat(auth): implement login registration and password recovery screens

Commit: `30fa03078bf601da4b70d7e864b431be877e8755`

- `A` `lib/src/features/auth/presentation/auth_screen.dart`

#### 84. feat(chitti): coordinate chat cancellation and account state cleanup

Commit: `51d2ddd1eadfd01150ead40e14151be88600ca6d`

- `A` `lib/src/features/chitti/application/chat_controller.dart`
- `A` `test/unit/chat_controller_test.dart`

#### 85. feat(chitti): render native chat modes documents and citations

Commit: `bc3157c723c6a983dabb86ae37723b668ecb5887`

- `A` `lib/src/features/chitti/presentation/chitti_screen.dart`

#### 86. feat(app): bootstrap services and guarded deep-link navigation

Commit: `652ac34bee97e7558f110b2e06094b9b386ed96e`

- `A` `lib/main.dart`
- `A` `lib/src/app/app.dart`
- `A` `lib/src/app/bootstrap.dart`
- `A` `lib/src/app/router/app_router.dart`

#### 87. test(repositories): cover catalogue requests and streaming failures

Commit: `1ecde1cacfb0752020b5e60ddccefb634c012a14`

- `A` `test/unit/repository_test.dart`

#### 88. test(navigation): cover protected routes and catalogue interactions

Commit: `9352b9f6bc637472609cd879ab8f0b1eca7fed00`

- `A` `test/widget/navigation_test.dart`

#### 89. test(golden): capture responsive screen baselines with licensed fonts

Commit: `aa6a185d082e8f61c100b9aab3548a48f47a574c`

- `A` `test/fonts/MaterialIcons-Regular.otf`
- `A` `test/fonts/MaterialIcons_LICENSE.txt`
- `A` `test/fonts/Roboto-Regular.ttf`
- `A` `test/fonts/Roboto_LICENSE.txt`
- `A` `test/golden/baselines/branches-390.png`
- `A` `test/golden/baselines/chitti-390.png`
- `A` `test/golden/baselines/home-360.png`
- `A` `test/golden/baselines/home-390.png`
- `A` `test/golden/baselines/home-430.png`
- `A` `test/golden/baselines/login-390.png`
- `A` `test/golden/home_golden_test.dart`
- `A` `test/golden/screens_golden_test.dart`

#### 90. test(integration): exercise the native catalogue journey

Commit: `c13f6612e889c5c138709dfd130ce7a1d5bf5e7e`

- `A` `integration_test/catalog_journey_test.dart`

#### 91. test(live): verify native chat and the shared gateway

Commit: `2798ce2459c9781b66c349ed27499589a14fee2a`

- `A` `test/live/live_chitti_test.dart`
- `A` `tool/verify_live_gateway.cjs`

#### 92. test(visual): automate website mobile reference capture

Commit: `9e972cd87813c01ff888b724560c2a6f89e7a34f`

- `A` `tool/capture_website.cjs`

#### 93. docs(audit): inventory website routes and implementation sources

Commit: `13e7d7ea48a4b0a18b24b0b695b67d79a19177d0`

- `A` `docs/SOURCE_INVENTORY.json`
- `A` `docs/WEBSITE_AUDIT.md`

#### 94. docs(design): record extracted website tokens and CSS inventory

Commit: `c1cd0600b19350f98eb75cce65e320ecc41f160c`

- `A` `docs/CSS_INVENTORY.json`
- `A` `docs/DESIGN_SYSTEM.md`

#### 95. docs(parity): map native screens and record visual differences

Commit: `96dd5d4db6461d92422cabdf256a042218b314b3`

- `A` `docs/COMPONENT_MAPPING.md`
- `A` `docs/PAGE_MAPPING.md`
- `A` `docs/PARITY_TRACKER.md`
- `A` `docs/VISUAL_COMPARISON.json`

#### 96. docs(api): document shared authentication and streaming contracts

Commit: `3860b8d1e0aad9847bfb76f90561919846646737`

- `A` `docs/API_CONTRACTS.md`

#### 97. docs(delivery): record implementation stages and handoff evidence

Commit: `a70dd577ec1e2a32fbf82049643c6b51af9d742b`

- `A` `docs/HANDOFF.md`
- `A` `docs/IMPLEMENTATION_PLAN.md`

#### 98. docs(mobile): explain native setup testing and release builds

Commit: `e98548853cf1000a29e82514afab896f0a31140f`

- `A` `README.md`
