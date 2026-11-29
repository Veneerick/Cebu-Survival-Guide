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
and shows route lines, stops, a **GPS** button (your position + 5 nearest stops) and a map on each route page.

```bash
python manage.py migrate                                  # adds map fields (transportation 0002)
python manage.py seed_data                                # gives the sample routes coordinates
python manage.py import_osm_routes --dry-run              # see what OpenStreetMap returns
python manage.py import_osm_routes --replace-sample       # import real routes, drop the sample ones
```

If the live query is blocked or rate-limited, run `python manage.py import_osm_routes --print-query`,
paste the query into https://overpass-turbo.eu, export **raw OSM data (JSON)**, then run
`python manage.py import_osm_routes --file export.json --replace-sample`. Other options: `--network LTFRB`, `--bbox s,w,n,e`.

Notes: OpenStreetMap coverage of Cebu routes is incomplete (some routes lack stops or geometry). Routes that share a `ref`
(usually two directions) are merged into one. Once real routes exist, `seed_data` no longer re-creates the sample routes.
Map data (c) OpenStreetMap contributors (ODbL); the credit is shown under the map.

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
