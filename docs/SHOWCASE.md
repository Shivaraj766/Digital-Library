# Product showcase & asset provenance

[Portfolio](../README.md) · [Architecture](ARCHITECTURE.md) · [Verification](VERIFICATION.md)

## Live website gallery

All website screenshots below were captured anonymously on **9 December 2026** (`1440×1000`, `docs/tools/capture-showcase.cjs`) against `https://digital-library-x8wa.vercel.app`, with zero account data and without consuming AI inference quota (`docs/assets/capture-manifest.json`).

### Academic discovery & search

| Screen | Screenshot |
|---|---|
| **Homepage** (`/`): Regulation & university selection + Chitti AI entry | ![Digital Library homepage](assets/web-home.jpg) |
| **Branches** (`/branches`): Scoped branch discovery | ![Branch navigation](assets/web-branches.jpg) |
| **Semesters** (`/semesters`): Academic year and semester syllabus access | ![Semester navigation](assets/web-semesters.jpg) |
| **Subjects** (`/subjects`): Curriculum subjects per semester | ![Subject listing](assets/web-subjects.jpg) |
| **Units** (`/units`): Detailed unit syllabus view and resource links | ![Unit syllabus details](assets/web-units.jpg) |
| **Search** (`All Subjects` dialog, query `"math"`): Fast subject-folder search | ![Subject folder search](assets/web-search.jpg) |

### Chitti AI assistant

| Mode | Screenshot |
|---|---|
| **General mode** (`/` -> Chitti AI dialog): Educational Q&A interface (initial state) | ![Chitti General mode](assets/web-chitti-general.jpg) |
| **Digital Library mode** (`/` -> Digital Library tab): Syllabus-grounded chat mode (initial state) | ![Chitti Digital Library mode](assets/web-chitti-library.jpg) |

---

## Native Flutter UI renders (Golden tests)

> **Important distinction:** These are **automated Flutter golden-test renders** produced at logical phone widths (`360`, `390`, `430` px) using test font fixtures (`Roboto-Regular.ttf`, `MaterialIcons-Regular.otf`), **not physical-device screenshots**. Physical phone testing was blocked because no Android or iOS device was attached (`adb devices -l` returned empty).

<table>
<tr><th>Home (360 px)</th><th>Home (390 px)</th><th>Branches (390 px)</th></tr>
<tr>
<td align="center"><img src="../Digital-Library-Mobile/test/golden/baselines/home-360.png" alt="Flutter golden render of Home screen at 360 logical pixels" width="220"/></td>
<td align="center"><img src="../Digital-Library-Mobile/test/golden/baselines/home-390.png" alt="Flutter golden render of Home screen at 390 logical pixels" width="220"/></td>
<td align="center"><img src="../Digital-Library-Mobile/test/golden/baselines/branches-390.png" alt="Flutter golden render of Branches screen at 390 logical pixels" width="220"/></td>
</tr>
<tr><th>Login (390 px)</th><th>Chitti AI (390 px)</th><th>Home (430 px)</th></tr>
<tr>
<td align="center"><img src="../Digital-Library-Mobile/test/golden/baselines/login-390.png" alt="Flutter golden render of Login screen at 390 logical pixels" width="220"/></td>
<td align="center"><img src="../Digital-Library-Mobile/test/golden/baselines/chitti-390.png" alt="Flutter golden render of Chitti screen at 390 logical pixels" width="220"/></td>
<td align="center"><img src="../Digital-Library-Mobile/test/golden/baselines/home-430.png" alt="Flutter golden render of Home screen at 430 logical pixels" width="220"/></td>
</tr>
</table>

---

## Asset provenance

- **[`docs/assets/banner.svg`](assets/banner.svg):** Custom lightweight SVG hero banner created for this repository using the cyan/navy palette and project wordmark (`Digital Library — academic discovery, native mobile, intelligent assistance`).
- **[`docs/assets/web-*.jpg`](assets/capture-manifest.json):** Real browser screenshots captured from `https://digital-library-x8wa.vercel.app` via `docs/tools/capture-showcase.cjs`.
- **`Digital-Library/public/universityIcon.svg` / `Digital-Library-Mobile/assets/logos/universityIcon.svg`:** Carries embedded `"Created by Buildhouse10"` / `"from Noun Project"` attribution. No separate redistribution license file exists in the repo; retain attribution and confirm redistribution terms prior to public store publishing (see [ASSET_PROVENANCE.md](../Digital-Library-Mobile/docs/ASSET_PROVENANCE.md)).
- **`Digital-Library-Mobile/test/fonts/`:** SDK `Roboto-Regular.ttf` and `MaterialIcons-Regular.otf` test-only assets shipped beside their original license files (`Roboto_LICENSE.txt`, `MaterialIcons_LICENSE.txt`).
- **Website BookOpen / Lucide icons:** `lucide-react` (MIT) and native Flutter vector rendering (`LibraryLogo`).
