# Design system extraction

Source values, not verified computed-style measurements. See CSS_INVENTORY.json for per-file tokens/media/animation declarations. Global CSS order is significant; later rules override shared classes. No Tailwind theme or CSS variable token layer exists.

| Role | Source value | Source |
|---|---|---|
| Primary cyan | #22d3ee; secondary #06b6d4; pale #67e8f9/#a5f3fc | home.css; academic page CSS |
| Text | white; #d1d5db; muted #9ca3af | home.css |
| Academic canvas | linear-gradient(135deg,#000,#111827 60%,#000) | branches/years/semesters/subjects/units CSS |
| Home canvas | radial-gradient(ellipse at center,#001122 0%,#000611 50%,#000 100%) | home.css |
| Cards | black 60%; border 1px #374151 | academic page CSS |
| Base card | radius 12px; padding 24px; white 5%; blur 10px | components/Card.css (overridden by page cards) |
| Academic cards | radius 8px; padding 32px 16px; min-height 120px content-box | academic page CSS |
| Academic title | 35.2px bold; center; below gap 8px | academic page CSS |
| Academic main | 48px 16px padding, max-width 900 or 1100px | academic page CSS |
| Academic grid | gap 24px; one column <=600; two <=900 | academic page CSS |
| Auth canvas/card | radial #001b2b/#000611/#000; rgba(4,18,34,.94); radius16; border cyan35% | auth/auth.css |
| Auth input/button | radius8; input #071826, border #527387; button #22d3ee | auth/auth.css |
| Search sheet | #0f172a→#1e293b at95%; radius16; border #38bdf8 at30% | view-all-subjects.css |
| Chitti canvas | #0a0f1c→#1a1a2e→#16213e | ChatBot.css |
| Chitti accent | #00bcd4→#00e5ff | ChatBot.css |
| 404 canvas | #f3f4f6, title #0ea5e9, text #64748b | not-found.css |

Font: home Segoe UI/Inter/Apple system/Arial/sans; academic Segoe UI/Arial/sans; auth Segoe UI/Inter/sans. No font files bundled. Do not claim exact font equivalence on Android/iOS. Home title gradient white→#a5f3fc→#22d3ee, weight700, line-height1.1, letter-spacing -.02em. Body home 18px/1.7 desktop; mobile overrides apply. Main navbar 64px. Source global box sizing is content-box, so padding adds to minimum dimensions.

Breakpoints include 320,480,600,768,900,1024,1200px and Chitti height600/500. Capture 360/390/430 at device scale1 for comparison. Main menu collapses <=768. Unit heading at <=480 is25.6px; subject materials heading27.2px. Search dialog <=480 width98%, margin8px; native sheet should avoid corresponding source overflow.

Motion: card transition200–400ms; generic cubic-bezier(.4,0,.2,1); chat fade300ms/slide400ms; typing1.4s; floating button3s; pulse2s; home entrance800ms; home shapes8–14s; grid20s; particles25s. Native animation must respect reduced motion, pause offscreen/background, avoid continuous heavyweight blur/3D redraws. Document any simplified effects as deviations.

Assets: public/universityIcon.svg; Chitti.glb referenced by robot. Other GLBs present but unused: Reading_Bot_0731113625_texture.glb, Reading_chitti2_.glb, ChittiUpgraded.glb, Upgraded2.O.glb. Lucide React BookOpen and other vector icons need matching native vector paths or compatible licensed icons. Do not ship default Flutter launcher branding as final.

Native adaptations authorized by the requested mobile experience: safe-area insets, >=48dp touch targets, keyboard-safe composer/forms, accessible labels, larger-text wrapping, platform back gestures, native file picker/view/share, clear unavailable/error feedback. Preserve content and color identity. No new product sections or generic Material restyling. Visual parity remains unmeasured until real captures and Flutter renders are compared.
