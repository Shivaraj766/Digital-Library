# Page mapping

Source prefix: `Digital-Library/`. Destination prefix: `lib/src/features/` except core/shared. Status is implementation status, not audit status.

| Website route | Website source | Flutter destination | Dependencies | Required states | Acceptance tests | Status |
|---|---|---|---|---|---|---|
| / | src/app/page.jsx + UniversitySelector.jsx | home/presentation/home_screen.dart | none; Supabase session | regulation unset/selected/incompatible; menu; signed in/out | all university/regulation pairs; menu; launch chat | Implemented; verification pending |
| /branches | src/app/branches/page.jsx + BranchPage.jsx | subjects/presentation/catalog_screen.dart | none | query context; five choices | preserve regulation/university; back/home | Implemented; verification pending |
| /years | src/app/years/page.jsx + YearPage.jsx | subjects/presentation/catalog_screen.dart | none | query context; four choices | years 1–4; back/home | Implemented; verification pending |
| /semesters | src/app/semesters/page.jsx + SemesterPage.jsx | subjects/presentation/catalog_screen.dart | GET /api/syllabus (year) | loading/error/retry; missing PDF | scoped query; both semesters; syllabus link | Implemented; verification pending |
| /subjects | src/app/subjects/page.jsx + SubjectPage.jsx | subjects/presentation/catalog_screen.dart | GET /api/syllabus (semester) | loading/list/empty/network failure | unit counts; encoded subject navigation | Implemented; verification pending |
| /units | src/app/units/page.jsx + UnitPage.jsx | subjects/presentation/catalog_screen.dart | GET /api/syllabus (subject) | loading/list/empty; unavailable links; search dialog | real unit/subject URLs; search open/close | Implemented; verification pending |
| /subject-pdfs | src/app/subject-pdfs/page.jsx + SubjectPDFs.jsx | resources/presentation/materials_screen.dart | Supabase auth; no real listing API | unauthorized redirect; real folder; unavailable listing | guard + return path; no sample entries | Implemented; verification pending |
| /login | src/app/login/page.jsx + auth/AuthForm.jsx | auth/presentation/auth_screen.dart | Supabase signInWithPassword | pending/error/invalid-link | validation; success return; failure; refresh | Implemented; verification pending |
| /signup | src/app/signup/page.jsx + auth/AuthForm.jsx | auth/presentation/auth_screen.dart | Supabase signUp | pending/error/confirmation sent | UTF-8 limit; mismatch; confirmation deep link | Implemented; verification pending |
| /forgot-password | src/app/forgot-password/page.jsx + auth/AuthForm.jsx | auth/presentation/auth_screen.dart | Supabase resetPasswordForEmail | pending/generic success/invalid-link | non-enumerating result; recovery deep link | Implemented; verification pending |
| /reset-password | src/app/reset-password/page.jsx + auth/AuthForm.jsx | auth/presentation/auth_screen.dart | Supabase verifyOtp/updateUser | missing/expired/reused recovery; pending/success/error | ordinary session cannot substitute recovery proof | Implemented; verification pending |
| 404 | src/app/not-found.jsx | app/router/app_router.dart | none | unknown route | return home | Implemented; verification pending |
| /auth/confirm (handler) | src/app/auth/confirm/route.js | app/router/app_router.dart + app/bootstrap.dart | Supabase verifyOtp | email/recovery/invalid/expired | allowlisted links; safe return; one-use proof | Implemented; verification pending |
| Chitti overlay | src/components/assistant/ChatBot.jsx | chitti/presentation/chitti_screen.dart | all /api/chitti endpoints | see COMPONENT_MAPPING | all modes; upload; stop; isolation | Implemented; verification pending |
| All Subjects dialog | src/app/subjects/ViewAllSubjects.jsx | search/presentation/subject_search_sheet.dart | new shared catalog route needed | search/results/empty/close | university scope; case-insensitive search; folder link | Implemented; verification pending |

Native callback handling uses Supabase PKCE callbacks. Website token-hash confirmation compatibility remains unverified; do not treat the callback mapping as complete. No row is parity-complete.
