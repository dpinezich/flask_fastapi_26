# Pagination — offset vs. keyset

Two endpoints over the same table:

> Course venv active; every `cd` starts from the course folder `flask-fastapi-en-<version>/`.

| Endpoint | Approach | Response |
|---|---|---|
| `GET /offset/todos?limit=&offset=` | `LIMIT … OFFSET …` | Envelope with `meta.total` |
| `GET /cursor/todos?limit=&cursor=` | Keyset on `(created_at, id)` | Envelope with `meta.next_cursor` + `Link` header |

```bash
cd 4-practical-development-REST/02-examples/pagination
uvicorn app:app --reload --port 5310      # 200 rows, in-memory SQLite
python -m pytest
python measure.py                          # 1 million rows, offset vs. keyset by depth
```

```bash
curl 'http://127.0.0.1:5310/offset/todos?limit=3&offset=6'
curl -i 'http://127.0.0.1:5310/cursor/todos?limit=3'        # meta.next_cursor + Link header
```

## What to watch out for

- **Make the sort order unique:** several todos share a `created_at`. Without `id` as a second
  key, rows get lost or show up twice while paging.
- **Index on exactly these columns** (`created_at, id`), otherwise keyset is slow too.
- **The cursor is opaque:** base64 JSON. The client just passes it along. Broken cursor → 400, not 500.
- **Fetch `limit + 1`:** that way you know whether there's a next page without a second query.
- `test_insert_shifts_offset_but_not_cursor` shows why feeds need keyset: with offset, a new entry
  shifts all pages and an entry appears twice.

## Measurement (1 million rows, 20 per page)

```
    Depth | Offset ms | Keyset ms
        0 |       1.7 |       0.9
  100,000 |       3.8 |       0.9
  500,000 |      14.4 |       1.1
  900,000 |      23.7 |       0.9
```

The offset value also includes the `COUNT(*)` for `meta.total`, which counts the whole table
on every page; keyset needs none. So the comparison is "offset page with total" against
"keyset page", which is how the two endpoints usually look in practice.

In-memory SQLite is fast. On PostgreSQL with real I/O the difference gets much bigger.
