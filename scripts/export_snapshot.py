"""Export one day of batch results as a small JSON snapshot for the static dashboard mockup.

Run: .venv/bin/python scripts/export_snapshot.py data/radar.duckdb 2026-12-05 out.json
"""
import html
import json
import sys

import duckdb

db, day, out = sys.argv[1:4]
c = duckdb.connect(db, read_only=True)
q = lambda sql: [dict(zip([d[0] for d in r.description], row)) for r in [c.execute(sql)] for row in r.fetchall()]  # noqa: E731

grid = q(f"""SELECT lat, lon, n, round(z, 2) AS z FROM z_grid
             WHERE day = DATE '{day}' AND z IS NOT NULL ORDER BY z DESC""")
countries = q(f"""SELECT iso3, n_country AS n, round(share * 100, 3) AS pct, round(z, 2) AS z, round(dz, 2) AS dz
                  FROM z_country WHERE day = DATE '{day}' AND z IS NOT NULL ORDER BY z DESC, n_country DESC""")
top = [r["iso3"] for r in countries[:12]]
inl = ",".join(f"'{i}'" for i in top)
topics = q(f"""SELECT iso3, topic, n, round(z, 2) AS z FROM z_country_topic
               WHERE day = DATE '{day}' AND iso3 IN ({inl}) AND topic <> 'ALL' AND n > 0
               ORDER BY iso3, z DESC NULLS LAST, n DESC""")
series = q(f"""SELECT iso3, strftime(day, '%Y-%m-%d') AS day, n_country AS n, round(z, 2) AS z FROM z_country
               WHERE iso3 IN ({inl}) AND day > DATE '{day}' - INTERVAL 30 DAY AND day <= DATE '{day}'
               ORDER BY iso3, day""")
ta = f"""(SELECT * FROM top_articles WHERE day = DATE '{day}' AND iso3 IN ({inl}))"""
arts = q(f"""SELECT iso3, title, source, url, n_copies_t AS n_copies, rank FROM """ + '''(SELECT * EXCLUDE (tkey, k, copies_same_title, rank),
                      n_copies + copies_same_title - 1 AS n_copies_t,
                      row_number() OVER (PARTITION BY iso3, day ORDER BY rank) AS rank
               FROM (SELECT *, regexp_replace(lower(title), '[^a-z0-9]+', '', 'g') AS tkey,
                            row_number() OVER (PARTITION BY iso3, day, regexp_replace(lower(title), '[^a-z0-9]+', '', 'g')
                                               ORDER BY rank) AS k,
                            count(*) OVER (PARTITION BY iso3, day, regexp_replace(lower(title), '[^a-z0-9]+', '', 'g'))
                                AS copies_same_title
                     FROM XTAX WHERE title IS NOT NULL)
               WHERE k = 1)'''.replace("XTAX", ta) + """ WHERE rank <= 5 ORDER BY iso3, rank""")
for a in arts:
    a["title"] = html.unescape(a["title"])
snap = {"day": day, "grid": grid, "countries": countries, "detail": {}}
for i in top:
    snap["detail"][i] = {"topics": [t for t in topics if t["iso3"] == i][:8],
                         "series": [s for s in series if s["iso3"] == i],
                         "articles": [a for a in arts if a["iso3"] == i]}
json.dump(snap, open(out, "w"), default=str)
print(f"{len(grid)} grid cells, {len(countries)} countries, detail for {top}")
