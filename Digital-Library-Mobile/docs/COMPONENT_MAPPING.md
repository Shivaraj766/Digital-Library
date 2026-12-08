# Component mapping

Paths below cover all exported component files under `src/components`; page-owned components follow. All destinations relative to mobile `lib/src/`. All status: planned, not implemented.

| Source in Digital-Library/src/components | Flutter destination | Dependencies | States | Tests | Status |
|---|---|---|---|---|---|
| Navbar.jsx | shared/widgets/library_navigation.dart | session; signOut | mobile menu; logged in/out | tap targets; logout clears private state | Planned |
| Card.jsx | design_system/widgets/library_card.dart | none | default/selected/unavailable/pressed | semantics; 360/390/430 goldens | Planned |
| DecorativeBackground.jsx | design_system/widgets/library_background.dart | none | animated/reduced motion | lifecycle pause; raster cost | Planned |
| LibraryPageHeader.jsx | shared/widgets/library_header.dart | router | back/home | safe areas; deep-link fallback | Planned |
| SharedErrorBoundary.jsx | shared/widgets/error_panel.dart | retry callback | page/widget failure | safe errors; retry/back | Planned |
| icons/UniversityIcon.jsx | design_system/widgets/university_icon.dart | SVG provenance | unused by current route imports | asset fidelity; mark unused | Planned |
| assistant/LazyChittiRobo.jsx | features/chitti/presentation/chitti_launcher.dart | lazy chat state | unloaded/open | no startup AI requests | Planned |
| assistant/ChittiRobo.jsx | features/chitti/presentation/chitti_launcher.dart | Chitti.glb | loading/error/rotate/zoom/double-tap | profile 3D; native touch equivalent | Planned |
| assistant/ChatBot.jsx | features/chitti/presentation/chitti_screen.dart | health/chat/documents | three modes; offline; minimized; streaming | stream integrity; cancellation; auth | Planned |

## Page-owned components

| Source in Digital-Library/src/app | Native destination | Dependencies/states/tests | Status |
|---|---|---|---|
| layout.jsx | app/app.dart | theme, router, accessibility, bootstrap errors | Planned |
| page.jsx + UniversitySelector.jsx | features/home/presentation/home_screen.dart | regulation/university validation; selection goldens | Planned |
| branches/BranchPage.jsx | features/branches/presentation/branches_screen.dart | query navigation/back | Planned |
| years/YearPage.jsx | features/years/presentation/years_screen.dart | four years/back | Planned |
| semesters/SemesterPage.jsx | features/years/presentation/semesters_screen.dart | scoped fetch; retry; PDF missing/open | Planned |
| subjects/SubjectPage.jsx | features/subjects/presentation/subjects_screen.dart | loading/list/empty/error; encoded names | Planned |
| units/UnitPage.jsx | features/subjects/presentation/units_screen.dart | units, syllabus and modal actions | Planned |
| subjects/ViewAllSubjects.jsx | features/search/presentation/subject_search_sheet.dart | catalog route, search, close, folder | Planned |
| subject-pdfs/SubjectPDFs.jsx | features/resources/presentation/materials_screen.dart | guard, real folder, unavailable listing; exclude samples | Planned |
| auth/AuthForm.jsx | features/auth/presentation/auth_screen.dart | four form modes, validation, pending, success, failure | Planned |
| route-loading.jsx | design_system/widgets/loading_panel.dart | accessible progress; route transition | Planned |
| not-found.jsx | shared/widgets/not_found_screen.dart | light 404; return action | Planned |
| all page.jsx wrappers | app/router/app_router.dart | query parsing, auth guard, loading, safe returns | Planned |

## Chitti internal widget equivalents

| Existing ChatBot.jsx region | Destination under features/chitti/presentation/widgets/ | Dependencies / states / tests | Status |
|---|---|---|---|
| Header, mode tabs, floating button | chat_header.dart | health; anonymous/auth; mode selection; close/minimize | Planned |
| Messages/avatar/timestamp/typing | message_bubble.dart | token updates; native Markdown/code enhancement; error/stopped | Planned |
| Input/send/stop/attachment | chat_composer.dart | 4000-char server limit; cancel token; keyboard safe area | Planned |
| Document drawer and selection chips | document_panel.dart | list/status; max selection; ready/processing/failed | Planned |
| Upload rows | upload_progress.dart | multipart progress, 10 MiB, format/network errors | Planned |
| Delete confirm | document_delete_dialog.dart | cancel/delete/error; owner isolation | Planned |
| Citation pill/detail | citation_tile.dart | filename, page/slide/section, excerpt; expand/collapse | Planned |
| Error/auth banners | chat_notice.dart | dismiss/login/retry; no sensitive internals | Planned |

## Non-widget logic
`src/lib/api.js` → features/syllabus/data/syllabus_repository.dart (scoped requests, five-minute cache, in-flight deduplication).
`src/lib/navigation.js` → app/router/app_router.dart. React hooks become Riverpod providers/controllers.
`src/lib/auth/redirect.js` → core/authentication/safe_return_path.dart. Server actions map to Supabase SDK methods, not a duplicated auth service.
`src/lib/syllabus-store.js` stays on Next.js. The separate all-subject JSON should gain a shared read-only endpoint; no copied production academic dataset in the app.


## Current implementation consolidation

The earlier destination table is the target decomposition. Implemented code currently consolidates page headers/background/loading/errors into `shared/widgets/library_scaffold.dart`, academic screens into `features/subjects/presentation/catalog_screen.dart`, navigation into the home screen and router, and Chitti internal widgets into `features/chitti/presentation/chitti_screen.dart`. Its data and application state are separate in `chitti/data/` and `chitti/application/`. Auth is implemented in its mapped screen/repository. Cards/theme are implemented. The robot GLB, decorative animations, exact Lucide vectors, timestamp parity and dedicated component goldens are NOT implemented. Do not interpret target filenames or planned rows as existing code.
