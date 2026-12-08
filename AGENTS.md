# Native Digital Library engineering

- Read docs/WEBSITE_AUDIT.md, PAGE_MAPPING.md and PARITY_TRACKER.md before changing scope.
- Preserve existing website and Chitti changes. No duplicate backend, WebView wrapper, production mock data or bundled secrets.
- Use native Flutter, Riverpod, GoRouter, Dio and existing Supabase identity. Keep data access outside widgets.
- Run flutter analyze and relevant flutter test checks after code changes. Record actual results, never assumed parity.
- Keep screenshots development-only and free of account identifiers, private documents, tokens and credentials.
- Do not mark a route complete until behavior, API integration and visual comparison are verified.
