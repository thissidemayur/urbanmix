# Urban Mixed-Use Building Portal

A Django web portal for the **Urban Mixed-Use Design Challenge**: the floors, spaces, parking bays and
EV chargers of a B+G+9 building, with role-based access, a building-section dashboard and a Revit CSV import.

Built by **Hunny Mehra** and **Mayur Pal**, B.Tech CSE, Lovely Professional University.

## Run it (about 3 minutes)

You need **Python 3.12 or newer** (Django 6) - or Python 3.10+ with Django 5.x.

**Windows (PowerShell or Command Prompt)**
```powershell
cd urbanmix_portal
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo_data
python manage.py createsuperuser
python manage.py runserver
```
**macOS / Linux**
```bash
cd urbanmix_portal
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo_data
python manage.py createsuperuser
python manage.py runserver
```
Open <http://127.0.0.1:8000/>. A superuser is a **manager**. Anyone who signs up on `/accounts/signup/` is a
read-only **viewer**; promote them in `/admin/` by ticking "Staff status".

## Pages

| URL | Who | What |
|-----|-----|------|
| `/` | everyone | Home page with the building section |
| `/accounts/login/`, `/accounts/signup/` | everyone | Log in, create a viewer account |
| `/dashboard/` | logged in | Totals, interactive section, charts, floor table |
| `/floors/`, `/floors/<code>/` | logged in | Floors, spaces, type filter |
| `/parking/` | logged in | Bay map; managers can change charger status |
| `/spaces/add/`, `/spaces/<id>/edit/` | managers | Validated add / edit form |
| `/api/summary/` | logged in | JSON totals |
| `/admin/` | managers | Django admin |

## Commands

```bash
python manage.py seed_demo_data                      # 11 floors, 588 spaces, 25 bays, 4 chargers (safe to repeat)
python manage.py import_revit_schedule sample_data/sample_revit_schedule.csv
python manage.py test                                 # 27 tests
python generate_layout.py                             # rebuild building/data/layout.json from the design rules
```
After importing the sample CSV the dashboard shows 590 spaces instead of 588 - that is expected.

## Settings

Copy `.env.example` to `.env` to change the secret key, hosts, supervisor name or to switch sign-up off.
With `DJANGO_DEBUG=0`, Django no longer serves static files by itself: run `python manage.py collectstatic`
and serve `staticfiles/` with your web server. (To try `DJANGO_DEBUG=0` on plain http locally, also set
`DJANGO_SECURE_COOKIES=0`.)

## Project layout

```
urbanmix_portal/
  manage.py  requirements.txt  generate_layout.py  .env.example
  sample_data/                  sample Revit CSV
  urbanmix/                     settings, root URLs
  building/
    models.py forms.py views.py urls.py admin.py tests.py
    layout.py elevation.py utils.py   pure-Python helpers (no Django needed)
    data/layout.json            the design as data
    management/commands/        seed_demo_data, import_revit_schedule
    templatetags/portal_tags.py icon tag, level and num filters
    templates/                  base, pages, partials, registration, 403/404/500
    static/building/            css/portal.css, js/portal.js, js/charts.js, fonts, vendor/chart.min.js
```

See `CHANGES.md` for everything that was fixed in this version.
