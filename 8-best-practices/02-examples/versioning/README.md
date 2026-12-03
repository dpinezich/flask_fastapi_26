# API Versioning

URL versioning (v1/v2) with a Deprecation header on v1.

Run every command in the course folder `flask-fastapi-en-<version>/` with the course venv active:

```bash
cd 8-best-practices/02-examples/versioning
uvicorn app:app --port 5740
```

In a second terminal:

```bash
curl -i 127.0.0.1:5740/v1/notes   # shows Deprecation/Sunset/Link headers
curl    127.0.0.1:5740/v2/notes   # new structure
```

Header formats:

- `Deprecation: @1798761600`: Unix timestamp as a Structured Field Date
  (**RFC 9745**, March 2025), here: 1 January 2027
- `Sunset: Thu, 01 Jul 2027 00:00:00 GMT`: classic HTTP date (**RFC 8594**)

Swagger UI (http://127.0.0.1:5740/docs) shows v1 and v2 in separate tag
groups, which makes things clear for client developers.
