# Cebu Survival Guide

A Django project using **vertical slicing architecture**: each screen is a
fully self-contained Django app (its own views, urls, forms, and templates),
rather than grouping code by technical layer.

## Vertical slices (apps)

```
home/                      Home Screen slice
    views.py                 home() view
    urls.py                  app_name = 'home'
    templates/home/
        home.html             "HOME SCREEN" marker + landing content

login/                     Login slice (also owns logout, same auth-session concern)
    views.py                  CebuLoginView, CebuLogoutView
    urls.py                   app_name = 'login'
    templates/login/
        login.html

register/                  Register slice
    forms.py                  RegisterForm (extends UserCreationForm)
    views.py                  register() view
    urls.py                   app_name = 'register'
    templates/register/
        register.html
```

Each app is independent and only depends on Django itself plus the shared,
cross-cutting shell below — it does not import from the other two apps.

## Shared / cross-cutting (not a slice)

```
templates/base.html         Layout + top navigation bar, used by all screens
static/css/style.css        Shared color palette, buttons, forms
cebu_survival_guide/         Project settings + root urls.py (mounts each slice)
```

## Navigation flow

```
Home ("/")
 ├─ Login button (top right)    -> /login/
 │                                   -> "Register here" link -> /register/
 │                                   -> on success -> redirect to Home (logged in)
 └─ Register button (top right) -> /register/
                                     -> "Log in here" link -> /login/
                                     -> on success -> auto-login -> redirect to Home

Home (logged in)
 └─ Logout button (top right)   -> /login/logout/ -> redirect to Home (logged out)
```

URL names, for use in templates/redirects:
- `home:home` -> `/`
- `login:login` -> `/login/`
- `login:logout` -> `/login/logout/`
- `register:register` -> `/register/`

## Setup (Supabase PostgreSQL)

```bash
pip install -r requirements.txt
python manage.py migrate        # creates the tables in Supabase
python manage.py seed_data      # loads routes, tips, shopping, safety, services (safe to re-run)
python manage.py createsuperuser   # your admin / moderator account
python manage.py runserver
```

`.env` must define `SUPABASE_DB_HOST`, `SUPABASE_DB_PORT`, `SUPABASE_DB_NAME`,
`SUPABASE_DB_USER`, `SUPABASE_DB_PASSWORD`. For offline work only, add
`USE_SQLITE=True` to `.env` to use a local `db.sqlite3` instead.

## Real route map (OpenStreetMap)

The Transportation page uses a Leaflet map (bundled in `static/vendor/leaflet/`, tiles from OpenStreetMap)
with route lines, stops, a **GPS** button (your position + 5 nearest stops) and a map on each route page.

### Load every route, following the roads
```bash
python manage.py migrate                                       # map fields (transportation 0002, 0003)
python manage.py import_osm_routes --dry-run                   # preview: counts and examples, saves nothing
python manage.py import_osm_routes --replace-sample --snap     # import ALL routes, drop the samples, fix missing lines
python manage.py import_osm_routes --area island --replace-sample --snap    # all of Cebu island, not just Metro Cebu
```
- Jeepneys are tagged `route=bus` in OpenStreetMap; the query also takes share_taxi, minibus and trolleybus. No `network` filter by default, so nothing is excluded.
- **Every route is kept**, even if OpenStreetMap has no drawn line or stops for it yet. The import prints how many routes it found and which ones can't be mapped.
- Lines drawn by OpenStreetMap mappers follow the roads. For routes that only have stops, `--snap` routes a path along the roads through those stops (OSRM). You can also run it any time:
  `python manage.py snap_routes_to_roads` (only straight/missing lines; `--all` redoes everything; `--route 04L` one route).
- Line types on the map: solid = from OpenStreetMap or snapped to roads, **dashed = approximate straight lines** (sample data).
- Each import is a snapshot of its area: previously imported routes missing from the new data are removed (`--keep-old` to keep them).
- The two directions of a route are merged. Different routes sharing a code get `-2`, `-3` suffixes.
- The import tries several public Overpass servers in turn. If they time out, split the area into smaller queries with `--tiles 3`; finished parts are saved in `overpass_cache/`, so rerunning the same command continues where it stopped. Check what is saved with `python manage.py route_report --ping`.
- If the live query is blocked or rate-limited: `import_osm_routes --print-query`, paste it into https://overpass-turbo.eu, export **raw OSM data (JSON)**, then `import_osm_routes --file export.json --replace-sample --snap`.
- The public OSRM server is for light use: `--snap` waits 1 second between routes. A route that needs a long detour (one-way streets) is flagged.

Map data (c) OpenStreetMap contributors (ODbL); the credit is shown under the map. Coverage of Cebu routes in OpenStreetMap is incomplete: routes missing there cannot be imported.

## More features

- **Shopping Guide** (`/shopping/`): places to shop (malls, markets, souvenirs, thrift), search + type filter + "haggling OK" filter, what to buy with typical prices and where, and tips on bargaining, payment, scams, quality and logistics.
- **Travel Safety** (`/safety/`): advice by time of day (morning, daytime, evening, late night), defaulting to the current time in Cebu. Includes an area-by-area risk table and common scams. This is general guidance, not official crime data.
- **Community** (`/community/`): forum posts with visible likes and comment counts, search, category filter, newest/most-liked sort and pagination. Only logged-in users can post, like, comment, rate or report.
  - **Community notes:** any reader (not the post's author) can add a note with a source link. Readers rate notes helpful / not helpful. A note appears on the post once it has 3+ ratings and 60%+ say helpful (`NOTE_MIN_RATINGS`, `NOTE_HELPFUL_RATIO` in `apps/community/models.py`).
  - **Moderation:** superusers, staff, and members of the `Moderators` group (created by `seed_data`; add users in `/admin/`) can remove any post, comment or note. A reason is required and every removal is saved in the moderation log. `/community/moderation/` shows reported posts and the log. Authors can delete their own content.
  - **Reports:** users can report a post (false, spam, abuse, unsafe advice).
- **Profile** now shows post/comment/like counts and recent posts.
- Optional demo content for testing/video: `python manage.py seed_community_demo`.
- Run the tests: `python manage.py test`.

## Essential services, hospitals and route connectivity

* `/services/` – verified emergency hotlines (each with a source link, "official" or "confirm before relying" label and the date it was checked) plus tiles that open place lists.
* `/services/places/` – hospitals, police, fire, government, tourist and rescue places with search, category filter, map and a "Nearest" button.
* `/services/places/<slug>/` – contact numbers, address, hours, Directions link, a map, and **jeepney routes that stop within about 400 m** (computed from stop coordinates, plus any routes added by hand in the admin).
* The link goes both ways: a route page lists "Places near this route", and searching the route finder for a place name (e.g. "Chong Hua") finds the routes that serve it.

```
python manage.py migrate
python manage.py seed_data                      # hotlines + curated places
python manage.py import_osm_routes              # real routes first (see above)
python manage.py import_osm_facilities --dry-run
python manage.py import_osm_facilities          # adds map pins + more places from OpenStreetMap
```

Without internet access use `--file overpass.json`; `--print-query` shows the Overpass query. The importer only adds coordinates and address to curated entries; it never overwrites their phone numbers, and it skips names matching several curated entries.

**Data honesty:** phone numbers can change. Seeded numbers cite a source and a checked date; outdated ones were left out. Confirm by calling before relying on them. Places without a map pin get one from the OSM import or by entering coordinates in the admin.

## Language phrasebook

`/language/` is a small Cebuano (Bisaya) dictionary of about 120 common words and phrases. Each entry has the English and Korean translation (with pronunciation in Latin letters), what it means and, for many, an example. Search works in Cebuano, English or Korean; category chips cover greetings, directions, transport & tickets, shopping, food, emergencies, numbers and time. A "Listen" button reads the Korean aloud using the browser's built-in voice. Add or edit words in the admin (Language > Words) or in `apps/language/seed.py`. It is a learner's list, not a full dictionary.

## Tickets & terminals

Essential Services includes a **Tickets & Terminals** category (`/services/places/?category=tickets`): Cebu Piers 1, 3 and 4, the South and North bus terminals and Mactan-Cebu International Airport, each with what is sold, which operators use it, a source link and a checked date. Like hospitals they show nearby jeepney routes once they have a map pin, and `import_osm_facilities` also pulls ferry terminals and bus stations from OpenStreetMap. Ticket prices and schedules change often, so none are stored: confirm with the operator.

## JOIN and SUBQUERY activity

Transport routes/stops, tips/categories and services now live in the database
(previously hard-coded lists). Both operations are part of real site features.
With `DEBUG = True`, the generated SQL is printed in the `runserver` terminal
whenever those pages load (Step 17 of the activity).

| Main table | Related table | Primary key | Foreign key | Relationship |
|---|---|---|---|---|
| `tips_tipcategory` | `tips_tip` | `tipcategory.id` | `tip.category_id` | One-to-Many |
| `transportation_route` | `transportation_stop` | `route.id` | `stop.route_id` | One-to-Many |

**JOIN** - Tips page (`/tips/`) (`apps/tips/views.py::tips_with_category`):
`Tip.objects.select_related('category')` -> `... FROM tips_tip INNER JOIN tips_tipcategory ON tip.category_id = category.id`.

**SUBQUERY** - Transportation route search (`/transportation/?q=Colon`) (`apps/transportation/views.py::search_routes`):
searching a stop name (e.g. "Colon") returns every route serving that stop.
Inner: `Stop.objects.filter(name__icontains=q).values('route_id')`;
outer: `Route.objects.filter(id__in=Subquery(inner))` ->
`... WHERE route.id IN (SELECT route_id FROM transportation_stop WHERE name LIKE ...)`.
The Tips filter chips use a second subquery (categories that have at least one tip;
the seeded "Money" category has none, so it is hidden).

Print the SQL yourself: `print(Tip.objects.select_related('category').query)`.

## Notes

- The Home Screen (`/`) is the first page visitors see.
- The logo in the top left is a placeholder ("Logo Here") — swap
  `.logo-placeholder` in `templates/base.html` for a real image later.
- To add a fourth screen as its own vertical slice, run
  `python manage.py startapp <name>`, add it to `INSTALLED_APPS`, give it its
  own `templates/<name>/` folder, and mount its `urls.py` in the project's
  root `urls.py` — no changes needed to the other slices.
