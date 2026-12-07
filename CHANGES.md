# What was fixed and changed

## Bugs fixed

**Broken on every page**
1. **No icon ever displayed.** 95 `<use>` references pointed at `{% static 'building/partials/_icons.html' %}`, a file that lives in `templates/`, not `static/` (404). The stat-card partial also used the wrong symbol ids. Icons now come from an inline SVG sprite included once in `base.html`, used through `{% icon 'name' %}`.
2. **8 of 9 font files were not fonts.** They were saved GitHub 404 pages named `.woff2`/`.ttf` (about 1.8 MB), so the browser always fell back to a system font. Replaced with real, subsetted **Inter / Inter Display** (170 KB).
3. **Dark-mode button did nothing.** It only rotated an icon; no code ever set `data-theme`. Theme now works, is remembered, and follows the OS setting on first visit (no flash on load). Charts re-colour with the theme.
4. **Mobile menu and user dropdown only worked on two pages**, because their code lived in `motion.js`, which only the dashboard and home page loaded. All behaviour is now in `portal.js`, loaded everywhere.

**Wrong data on screen**
5. **Dashboard building elevation was off-screen.** The y-position was computed in the template (`counter0|add:80|add:counter0|mul:48`), giving values like 3,840 in a 600-unit drawing; level labels used `add:'+'`, which returns an empty string. The drawing is now computed in Python (`building/elevation.py`) to real scale from each floor's height.
6. **Floors page showed mm² under an "m²" label** (e.g. 1044000000.0 m²). Now converted to m².
7. **Floor-type legend was always empty** (it looped over `Space.Kind.choices`, which was not in the template context).
8. **Previous / next floor links never appeared** (`get_previous_by_level_mm` exists only for date fields; Django templates fail silently).
9. **Bar chart colours were invalid** (`'residential'` is not a colour) and the chart font used `var(--font-body)`, which canvas cannot resolve.
10. **Charger status and bay colours did not match the CSS** (`status-AVAILABLE` vs `.status-available`; `std`/`acc` vs `.standard`/`.accessible`).
11. **"Add space" on a floor ignored `?floor=`**; the floor is now pre-selected.
12. **Viewers were shown Edit links that returned 403.** Edit controls are now shown to managers only.

**Windows / portability**
13. **`seed_demo_data` failed on Windows.** It built the path with `__file__.replace('management/commands/...')` (forward slashes). Now uses `pathlib`; files are read as UTF-8.
14. **`generate_layout.py` wrote to `/home/thissidemayur/...`**, which exists only on one machine. Now relative to the script.
15. **`.env` was shipped inside the zip** and only `DJANGO_DEBUG=1` (not `true`/`True`) was understood. `.env.example` added; booleans parse properly; `STATIC_ROOT` added so `collectstatic` works; secure cookies can be switched off for local `DEBUG=0` testing.

**Security and robustness**
16. **Toast XSS:** messages (which can contain a space name) were inserted with `innerHTML`. Messages are now rendered by Django (auto-escaped) and shown with `textContent` only.
17. **Sign-up showed every password error twice** (extra `clean_password1` on top of Django's own check). Removed.
18. **CSV import used `csv.Sniffer`**, which can guess a wrong delimiter. It now reads the delimiter from the header (comma, semicolon or tab), accepts a UTF-8 BOM and values like `5000.0`, and reports short rows clearly instead of crashing.
19. **Duplicate space showed "Constraint … is violated"**; the form now says what is wrong, next to the name field. Apartment letters are limited to A-F, as the report says.
20. **500 page extended the base layout**, which can itself fail while an error is being handled. It is now standalone.
21. Unclosed `<div>` in the space form; duplicate `id="messages-container"`; GSAP's paid `drawSVG` plugin referenced but not included; two scripts animating the same counters; login page showed the sign-up username hint; supervisor placeholder text shown in the footer.
22. **Re-running the seed reset every EV charger's status.** Chargers are now created once and kept.

## Interface

New design system ("architect's drawing set"): level datums, dimension chain, building section drawn to scale on the home page and dashboard (hover or Tab to a floor, Enter to open it). KPI strip, floor stack, plan blocks sized by area, real bay map (rows R1-R4 from report Table 11), live area preview on the space form, password show/hide and strength meter, working dark mode, responsive down to phone width, keyboard focus styles, reduced-motion support, and a no-JavaScript fallback. Dashboard JS libraries GSAP, ScrollTrigger and Lenis (about 130 KB) were removed; nothing is loaded from the internet.

## Structure

Logic moved out of templates into `views.py` / pure helpers (`elevation.py`, `layout.py`, `utils.py`); one template-tag library (`portal_tags.py`); one stylesheet (`portal.css`) as the report describes. Signup can be disabled with `PORTAL_ALLOW_SIGNUP=0`. Admin lists use `list_select_related`.

## Unchanged on purpose

Models and the migration (your database stays valid), URL names, the 27 tests (same IDs), `layout.json` (regenerates byte-identical), and all business rules.

## Report notes (the report was not edited)

- Section 6.6 / Appendix show the dashboard at `path('', views.dashboard ...)`. Now `/` is the public home page and the dashboard is at `/dashboard/` (URL **names** are unchanged).
- `[University Name]`, supervisor and similar placeholders are still in the report; the portal uses "Lovely Professional University".
- The report says the work was done individually, while the portal credits two authors.
- Appendix code listings (seed, import, forms) differ from this version and should be refreshed from the files.
