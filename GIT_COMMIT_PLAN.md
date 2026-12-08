> Historical record: the projects were subsequently consolidated into one repository. See [MONOREPO.md](MONOREPO.md) for the current layout and push command.

# Local atomic commit plan

Prepared 2026-12-08. Existing work only; no push or history rewrite.

98 planned commits: website 35, AI 25, mobile 38. Each list contains explicit staged paths. Initial migrations are assembled across commits; intermediate snapshots are not all standalone build targets. Final trees are validated together.

## 1. Digital-Library — security(config): stop tracking local environment files

- `.env.development`
- `.env.example`
- `.env.production`
- `.gitignore`

## 2. Digital-Library — build(next): replace Vite tooling with Next.js

- `.nvmrc`
- `AGENTS.md`
- `eslint.config.js`
- `index.html`
- `jsconfig.json`
- `package-lock.json`
- `package.json`
- `public/vite.svg`
- `src/assets/react.svg`
- `vercel.json`
- `vite.config.js`

## 3. Digital-Library — refactor(navigation): adapt route helpers to Next.js

- `src/lib/navigation.js`

## 4. Digital-Library — refactor(ui): migrate shared library cards

- `src/Components/Card/index.css`
- `src/Components/Card/index.jsx`
- `src/components/Card.css`
- `src/components/Card.jsx`

## 5. Digital-Library — refactor(ui): relocate the shared error boundary

- `src/Components/ErrorBoundary.jsx`
- `src/components/SharedErrorBoundary.jsx`

## 6. Digital-Library — refactor(branding): consolidate university icon components

- `src/Components/GraduationCapIcon.jsx`
- `src/Components/UniversityIcon.jsx`
- `src/components/icons/UniversityIcon.jsx`

## 7. Digital-Library — feat(ui): add shared library headers and backgrounds

- `src/components/DecorativeBackground.jsx`
- `src/components/LibraryPageHeader.jsx`

## 8. Digital-Library — feat(syllabus): cache and enrich academic source data

- `src/lib/syllabus-store.js`
- `src/utils/syllabus.js`

## 9. Digital-Library — refactor(api): use same-origin academic data requests

- `src/config/api.js`
- `src/lib/api.js`

## 10. Digital-Library — feat(api): expose syllabus and service health routes

- `src/app/api/health/route.js`
- `src/app/api/syllabus/route.js`

## 11. Digital-Library — feat(auth): configure Supabase server sessions and refresh

- `src/lib/supabase/config.js`
- `src/lib/supabase/server.js`
- `src/proxy.js`

## 12. Digital-Library — security(auth): constrain authentication redirect targets

- `src/lib/auth/redirect.js`

## 13. Digital-Library — feat(auth): implement validated account form actions

- `src/app/auth/AuthForm.jsx`
- `src/app/auth/actions.js`
- `src/app/auth/auth.css`

## 14. Digital-Library — feat(auth): add login signup and email confirmation routes

- `src/app/auth/confirm/route.js`
- `src/app/login/page.jsx`
- `src/app/signup/page.jsx`

## 15. Digital-Library — feat(auth): add password recovery and reset pages

- `src/app/forgot-password/page.jsx`
- `src/app/reset-password/page.jsx`

## 16. Digital-Library — feat(navigation): connect account actions to the library header

- `src/Components/Navbar/index.css`
- `src/Components/Navbar/index.jsx`
- `src/app/auth/signout/actions.js`
- `src/components/Navbar.css`
- `src/components/Navbar.jsx`

## 17. Digital-Library — refactor(home): migrate university selection to the App Router

- `src/Pages/HomePage/index.css`
- `src/Pages/HomePage/index.jsx`
- `src/app/UniversitySelector.jsx`
- `src/app/home.css`
- `src/app/page.jsx`

## 18. Digital-Library — refactor(branches): migrate branch selection

- `src/Pages/BranchPage/index.css`
- `src/Pages/BranchPage/index.jsx`
- `src/app/branches/BranchPage.jsx`
- `src/app/branches/branches.css`
- `src/app/branches/page.jsx`

## 19. Digital-Library — refactor(years): migrate academic year navigation

- `src/Pages/YearPage/index.css`
- `src/Pages/YearPage/index.jsx`
- `src/app/years/YearPage.jsx`
- `src/app/years/page.jsx`
- `src/app/years/years.css`

## 20. Digital-Library — refactor(semesters): migrate semester selection

- `src/Pages/SemesterPage/index.css`
- `src/Pages/SemesterPage/index.jsx`
- `src/app/semesters/SemesterPage.jsx`
- `src/app/semesters/page.jsx`
- `src/app/semesters/semesters.css`

## 21. Digital-Library — refactor(subjects): migrate subject browsing

- `src/Pages/SubjectPage/index.css`
- `src/Pages/SubjectPage/index.jsx`
- `src/app/subjects/SubjectPage.jsx`
- `src/app/subjects/page.jsx`
- `src/app/subjects/subjects.css`

## 22. Digital-Library — refactor(units): migrate unit topics and resource links

- `src/Pages/UnitPage/index.css`
- `src/Pages/UnitPage/index.jsx`
- `src/Pages/UnitPage/index_clean.css`
- `src/app/units/UnitPage.jsx`
- `src/app/units/page.jsx`
- `src/app/units/units.css`

## 23. Digital-Library — feat(search): migrate the all-subject catalogue view

- `src/Pages/ViewAllSubjects/all_subjects_data.json`
- `src/Pages/ViewAllSubjects/index.css`
- `src/Pages/ViewAllSubjects/index.jsx`
- `src/app/subjects/ViewAllSubjects.jsx`
- `src/app/subjects/all_subjects_data.json`
- `src/app/subjects/view-all-subjects.css`

## 24. Digital-Library — feat(api): expose filtered subject catalogue queries

- `src/app/api/subjects/route.js`

## 25. Digital-Library — feat(materials): protect the study materials route

- `src/Pages/SubjectPDFs/index.css`
- `src/Pages/SubjectPDFs/index.jsx`
- `src/app/subject-pdfs/SubjectPDFs.jsx`
- `src/app/subject-pdfs/materials.css`
- `src/app/subject-pdfs/page.jsx`

## 26. Digital-Library — refactor(app): compose Next.js layouts loading and not-found states

- `src/App.css`
- `src/App.jsx`
- `src/Pages/NotFound/index.css`
- `src/Pages/NotFound/index.jsx`
- `src/app/base.css`
- `src/app/globals.css`
- `src/app/layout.jsx`
- `src/app/not-found.css`
- `src/app/not-found.jsx`
- `src/app/route-loading.jsx`
- `src/index.css`
- `src/main.jsx`

## 27. Digital-Library — security(chitti): verify cookie and bearer gateway identities

- `src/lib/chitti/server.js`

## 28. Digital-Library — feat(chitti): proxy chat and cancellable streaming responses

- `src/app/api/chitti/chat/route.js`
- `src/app/api/chitti/chat/stream/route.js`

## 29. Digital-Library — feat(documents): proxy authenticated document operations

- `src/app/api/chitti/documents/[id]/route.js`
- `src/app/api/chitti/documents/route.js`
- `src/app/api/chitti/documents/search/route.js`
- `src/app/api/chitti/documents/upload/route.js`

## 30. Digital-Library — feat(chitti): expose upstream model health

- `src/app/api/chitti/health/route.js`

## 31. Digital-Library — feat(chitti): add document-aware streaming chat interface

- `src/ChittiRobo/chatbot.css`
- `src/ChittiRobo/chatbot.jsx`
- `src/components/assistant/ChatBot.css`
- `src/components/assistant/ChatBot.jsx`

## 32. Digital-Library — perf(chitti): load the animated assistant on demand

- `src/ChittiRobo/index.css`
- `src/ChittiRobo/index.jsx`
- `src/components/assistant/ChittiRobo.css`
- `src/components/assistant/ChittiRobo.jsx`
- `src/components/assistant/LazyChittiRobo.jsx`

## 33. Digital-Library — test(gateway): cover verified identities and document authorization

- `tests/chitti-auth.test.mjs`

## 34. Digital-Library — test(chitti): add an interactive authenticated browser harness

- `public/chitti-auth-check.html`
- `tests/chitti-browser-auth.html`

## 35. Digital-Library — docs(web): document Next.js setup and access boundaries

- `README.md`

## 36. Chitti-AI — chore(repo): define Python workspace and private artifact exclusions

- `.env.example`
- `.gitignore`
- `.python-version`
- `AGENTS.md`
- `data/manifests/.gitkeep`
- `data/processed/.gitkeep`
- `data/raw/pdfs/.gitkeep`
- `data/raw/syllabus/.gitkeep`

## 37. Chitti-AI — build(python): pin FastAPI and document processing dependencies

- `pyproject.toml`
- `uv.lock`

## 38. Chitti-AI — feat(core): validate service settings and safe API errors

- `src/chitti_ai/core/__init__.py`
- `src/chitti_ai/core/config.py`
- `src/chitti_ai/core/errors.py`
- `src/chitti_ai/schemas/__init__.py`
- `src/chitti_ai/schemas/errors.py`

## 39. Chitti-AI — feat(chat): define bounded chat request and response schemas

- `src/chitti_ai/schemas/chat.py`

## 40. Chitti-AI — feat(documents): define document metadata and search contracts

- `src/chitti_ai/documents/__init__.py`
- `src/chitti_ai/documents/models.py`
- `src/chitti_ai/schemas/documents.py`

## 41. Chitti-AI — feat(auth): verify Supabase and internal service credentials

- `src/chitti_ai/core/auth.py`
- `tests/unit/test_auth.py`

## 42. Chitti-AI — feat(ollama): implement streaming generation and embeddings

- `src/chitti_ai/integrations/__init__.py`
- `src/chitti_ai/integrations/ollama.py`
- `tests/unit/test_ollama.py`

## 43. Chitti-AI — feat(streaming): propagate disconnect cancellation to chat work

- `src/chitti_ai/api/__init__.py`
- `src/chitti_ai/api/transport.py`

## 44. Chitti-AI — feat(documents): validate extract and chunk supported uploads

- `src/chitti_ai/documents/chunker.py`
- `src/chitti_ai/documents/extractor.py`
- `src/chitti_ai/documents/validation.py`

## 45. Chitti-AI — feat(storage): persist owner-scoped documents and vectors

- `src/chitti_ai/documents/store.py`
- `supabase/migrations/20261206_document_rag.sql`

## 46. Chitti-AI — feat(rag): retrieve grounded context and source citations

- `src/chitti_ai/services/__init__.py`
- `src/chitti_ai/services/rag.py`
- `tests/unit/test_embeddings_and_rag.py`

## 47. Chitti-AI — feat(documents): orchestrate indexing and document lifecycle

- `src/chitti_ai/services/documents.py`
- `tests/unit/test_documents_pipeline.py`

## 48. Chitti-AI — feat(chat): coordinate generation admission and cancellation

- `src/chitti_ai/services/chat.py`
- `tests/unit/test_chat_service.py`

## 49. Chitti-AI — feat(api): expose chat health and document endpoints

- `src/chitti_ai/api/routes.py`

## 50. Chitti-AI — feat(server): wire service lifecycle and command entry points

- `src/chitti_ai/__init__.py`
- `src/chitti_ai/__main__.py`
- `src/chitti_ai/app.py`
- `src/chitti_ai/cli.py`

## 51. Chitti-AI — feat(datasets): preserve source provenance and normalize extracted text

- `src/chitti_ai/datasets/__init__.py`
- `src/chitti_ai/datasets/models.py`
- `src/chitti_ai/datasets/text.py`

## 52. Chitti-AI — feat(datasets): process academic PDFs into audited datasets

- `src/chitti_ai/datasets/cli.py`
- `src/chitti_ai/datasets/pipeline.py`
- `tests/integration/test_dataset_cli.py`
- `tests/unit/test_datasets.py`

## 53. Chitti-AI — test(core): add deterministic fixtures and configuration coverage

- `tests/__init__.py`
- `tests/conftest.py`
- `tests/helpers.py`
- `tests/unit/test_config_and_schemas.py`

## 54. Chitti-AI — test(api): verify chat transport and document access boundaries

- `tests/integration/test_api.py`
- `tests/integration/test_documents_api.py`

## 55. Chitti-AI — test(live): exercise installed models and authenticated document formats

- `tests/fixtures/auth-e2e.txt`
- `tests/integration/test_live.py`
- `tests/integration/test_live_auth.py`

## 56. Chitti-AI — build(model): define the local educational assistant prompt

- `Modelfile`

## 57. Chitti-AI — docs(api): describe service contracts and runtime architecture

- `docs/API.md`
- `docs/ARCHITECTURE.md`

## 58. Chitti-AI — docs(datasets): document provenance and processing commands

- `docs/DATASETS.md`

## 59. Chitti-AI — docs(validation): record RAG checks and development roadmap

- `docs/PHASE1_VALIDATION.md`
- `docs/PHASE2_RAG.md`
- `docs/ROADMAP.md`

## 60. Chitti-AI — docs(setup): explain local inference and authenticated RAG setup

- `README.md`

## 61. Digital-Library-Mobile — chore(flutter): define repository metadata and analysis rules

- `.gitignore`
- `.metadata`
- `AGENTS.md`
- `analysis_options.yaml`

## 62. Digital-Library-Mobile — build(flutter): lock native application dependencies

- `pubspec.lock`
- `pubspec.yaml`

## 63. Digital-Library-Mobile — build(android): configure native activity permissions and Gradle

- `android/.gitignore`
- `android/app/build.gradle.kts`
- `android/app/src/debug/AndroidManifest.xml`
- `android/app/src/main/AndroidManifest.xml`
- `android/app/src/main/kotlin/com/digitallibrary/digital_library/MainActivity.kt`
- `android/app/src/main/res/drawable-v21/launch_background.xml`
- `android/app/src/main/res/drawable/launch_background.xml`
- `android/app/src/main/res/mipmap-hdpi/ic_launcher.png`
- `android/app/src/main/res/mipmap-mdpi/ic_launcher.png`
- `android/app/src/main/res/mipmap-xhdpi/ic_launcher.png`
- `android/app/src/main/res/mipmap-xxhdpi/ic_launcher.png`
- `android/app/src/main/res/mipmap-xxxhdpi/ic_launcher.png`
- `android/app/src/main/res/values-night/styles.xml`
- `android/app/src/main/res/values/styles.xml`
- `android/app/src/profile/AndroidManifest.xml`
- `android/build.gradle.kts`
- `android/gradle.properties`
- `android/gradle/wrapper/gradle-wrapper.properties`
- `android/settings.gradle.kts`

## 64. Digital-Library-Mobile — build(ios): configure native runner deep links and launch assets

- `ios/.gitignore`
- `ios/Flutter/AppFrameworkInfo.plist`
- `ios/Flutter/Debug.xcconfig`
- `ios/Flutter/Release.xcconfig`
- `ios/Runner.xcodeproj/project.pbxproj`
- `ios/Runner.xcodeproj/project.xcworkspace/contents.xcworkspacedata`
- `ios/Runner.xcodeproj/project.xcworkspace/xcshareddata/IDEWorkspaceChecks.plist`
- `ios/Runner.xcodeproj/project.xcworkspace/xcshareddata/WorkspaceSettings.xcsettings`
- `ios/Runner.xcodeproj/xcshareddata/xcschemes/Runner.xcscheme`
- `ios/Runner.xcworkspace/contents.xcworkspacedata`
- `ios/Runner.xcworkspace/xcshareddata/IDEWorkspaceChecks.plist`
- `ios/Runner.xcworkspace/xcshareddata/WorkspaceSettings.xcsettings`
- `ios/Runner/AppDelegate.swift`
- `ios/Runner/Assets.xcassets/AppIcon.appiconset/Contents.json`
- `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-1024x1024@1x.png`
- `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-20x20@1x.png`
- `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-20x20@2x.png`
- `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-20x20@3x.png`
- `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-29x29@1x.png`
- `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-29x29@2x.png`
- `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-29x29@3x.png`
- `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-40x40@1x.png`
- `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-40x40@2x.png`
- `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-40x40@3x.png`
- `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-60x60@2x.png`
- `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-60x60@3x.png`
- `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-76x76@1x.png`
- `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-76x76@2x.png`
- `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-83.5x83.5@2x.png`
- `ios/Runner/Assets.xcassets/LaunchImage.imageset/Contents.json`
- `ios/Runner/Assets.xcassets/LaunchImage.imageset/LaunchImage.png`
- `ios/Runner/Assets.xcassets/LaunchImage.imageset/LaunchImage@2x.png`
- `ios/Runner/Assets.xcassets/LaunchImage.imageset/LaunchImage@3x.png`
- `ios/Runner/Assets.xcassets/LaunchImage.imageset/README.md`
- `ios/Runner/Base.lproj/LaunchScreen.storyboard`
- `ios/Runner/Base.lproj/Main.storyboard`
- `ios/Runner/Info.plist`
- `ios/Runner/Runner-Bridging-Header.h`
- `ios/Runner/SceneDelegate.swift`
- `ios/RunnerTests/RunnerTests.swift`

## 65. Digital-Library-Mobile — feat(config): validate public development and production settings

- `config/development.example.json`
- `config/production.example.json`
- `lib/src/core/config/app_config.dart`

## 66. Digital-Library-Mobile — security(session): persist Supabase sessions in secure storage

- `lib/src/core/storage/secure_session_storage.dart`

## 67. Digital-Library-Mobile — feat(network): authenticate same-origin requests and normalize errors

- `lib/src/core/network/api_client.dart`

## 68. Digital-Library-Mobile — feat(streaming): decode fragmented UTF-8 server-sent events

- `lib/src/core/network/sse.dart`
- `test/unit/sse_test.dart`

## 69. Digital-Library-Mobile — feat(auth): validate account inputs and reject privileged config

- `lib/src/core/authentication/validation.dart`
- `test/unit/auth_config_test.dart`

## 70. Digital-Library-Mobile — feat(theme): reproduce library typography colors and surfaces

- `lib/src/design_system/theme/library_theme.dart`

## 71. Digital-Library-Mobile — feat(ui): add native library selection cards

- `lib/src/design_system/widgets/library_card.dart`

## 72. Digital-Library-Mobile — feat(branding): reuse library logos with reproducible icon generation

- `assets/logos/app-icon.png`
- `assets/logos/universityIcon.svg`
- `docs/ASSET_PROVENANCE.md`
- `docs/LUCIDE_LICENSE`
- `lib/src/design_system/widgets/library_logo.dart`
- `tool/generate_branding.cjs`

## 73. Digital-Library-Mobile — feat(syllabus): query and map the shared academic catalogue

- `lib/src/features/syllabus/data/syllabus_repository.dart`

## 74. Digital-Library-Mobile — feat(auth): manage native Supabase account operations

- `lib/src/features/auth/data/auth_repository.dart`

## 75. Digital-Library-Mobile — feat(chitti): connect streaming chat and document repository

- `lib/src/features/chitti/data/chitti_repository.dart`

## 76. Digital-Library-Mobile — feat(providers): share configured services through Riverpod

- `lib/src/shared/providers/services.dart`

## 77. Digital-Library-Mobile — feat(shell): add responsive native library navigation

- `lib/src/shared/widgets/library_scaffold.dart`

## 78. Digital-Library-Mobile — feat(documents): view share and clean up downloaded resources

- `lib/src/features/documents/presentation/document_screen.dart`
- `lib/src/features/documents/presentation/open_resource.dart`

## 79. Digital-Library-Mobile — feat(home): render university selection with native interactions

- `lib/src/features/home/presentation/home_screen.dart`

## 80. Digital-Library-Mobile — feat(catalog): browse branches years semesters subjects and units

- `lib/src/features/subjects/presentation/catalog_screen.dart`

## 81. Digital-Library-Mobile — feat(search): filter academic subjects in a native sheet

- `lib/src/features/search/presentation/subject_search_sheet.dart`

## 82. Digital-Library-Mobile — feat(materials): display authenticated study resource cards

- `lib/src/features/resources/presentation/materials_screen.dart`

## 83. Digital-Library-Mobile — feat(auth): implement login registration and password recovery screens

- `lib/src/features/auth/presentation/auth_screen.dart`

## 84. Digital-Library-Mobile — feat(chitti): coordinate chat cancellation and account state cleanup

- `lib/src/features/chitti/application/chat_controller.dart`
- `test/unit/chat_controller_test.dart`

## 85. Digital-Library-Mobile — feat(chitti): render native chat modes documents and citations

- `lib/src/features/chitti/presentation/chitti_screen.dart`

## 86. Digital-Library-Mobile — feat(app): bootstrap services and guarded deep-link navigation

- `lib/main.dart`
- `lib/src/app/app.dart`
- `lib/src/app/bootstrap.dart`
- `lib/src/app/router/app_router.dart`

## 87. Digital-Library-Mobile — test(repositories): cover catalogue requests and streaming failures

- `test/unit/repository_test.dart`

## 88. Digital-Library-Mobile — test(navigation): cover protected routes and catalogue interactions

- `test/widget/navigation_test.dart`

## 89. Digital-Library-Mobile — test(golden): capture responsive screen baselines with licensed fonts

- `test/fonts/MaterialIcons-Regular.otf`
- `test/fonts/MaterialIcons_LICENSE.txt`
- `test/fonts/Roboto-Regular.ttf`
- `test/fonts/Roboto_LICENSE.txt`
- `test/golden/baselines/branches-390.png`
- `test/golden/baselines/chitti-390.png`
- `test/golden/baselines/home-360.png`
- `test/golden/baselines/home-390.png`
- `test/golden/baselines/home-430.png`
- `test/golden/baselines/login-390.png`
- `test/golden/home_golden_test.dart`
- `test/golden/screens_golden_test.dart`

## 90. Digital-Library-Mobile — test(integration): exercise the native catalogue journey

- `integration_test/catalog_journey_test.dart`

## 91. Digital-Library-Mobile — test(live): verify native chat and the shared gateway

- `test/live/live_chitti_test.dart`
- `tool/verify_live_gateway.cjs`

## 92. Digital-Library-Mobile — test(visual): automate website mobile reference capture

- `tool/capture_website.cjs`

## 93. Digital-Library-Mobile — docs(audit): inventory website routes and implementation sources

- `docs/SOURCE_INVENTORY.json`
- `docs/WEBSITE_AUDIT.md`

## 94. Digital-Library-Mobile — docs(design): record extracted website tokens and CSS inventory

- `docs/CSS_INVENTORY.json`
- `docs/DESIGN_SYSTEM.md`

## 95. Digital-Library-Mobile — docs(parity): map native screens and record visual differences

- `docs/COMPONENT_MAPPING.md`
- `docs/PAGE_MAPPING.md`
- `docs/PARITY_TRACKER.md`
- `docs/VISUAL_COMPARISON.json`

## 96. Digital-Library-Mobile — docs(api): document shared authentication and streaming contracts

- `docs/API_CONTRACTS.md`

## 97. Digital-Library-Mobile — docs(delivery): record implementation stages and handoff evidence

- `docs/HANDOFF.md`
- `docs/IMPLEMENTATION_PLAN.md`

## 98. Digital-Library-Mobile — docs(mobile): explain native setup testing and release builds

- `README.md`
