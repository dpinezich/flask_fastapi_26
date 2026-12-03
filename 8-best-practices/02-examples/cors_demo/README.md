# CORS Demo

Shows how CORS works between an SPA (:5731) and an API (:5730).

Run every command in the course folder `flask-fastapi-en-<version>/` with the course venv active:

```bash
cd 8-best-practices/02-examples/cors_demo
```

## Setup

Terminal 1, API:

```bash
uvicorn app:app --port 5730
```

Terminal 2, SPA (same folder):

```bash
python -m http.server 5731
```

Browser: http://localhost:5731 → click the button.

To check without a browser which headers the API sets for the SPA origin:

```bash
curl -si -H "Origin: http://localhost:5731" 127.0.0.1:5730/hello | grep -i access-control
```

## Failure patterns to show

1. Remove `http://localhost:5731` from `allow_origins` → the browser
   throws a `CORS error` in the console.
2. Set `allow_origins=["*"]` + `allow_credentials=True` → **security hole,
   never use it**: Starlette then does not answer with `*`; it mirrors the
   request's origin and sets `Access-Control-Allow-Credentials: true`, both for
   the preflight and for simple requests that carry a cookie. **Any** website can
   then send requests on behalf of logged-in users and read the responses.
   To check (after switching):
   `curl -si -H "Origin: https://evil.example" -H "Cookie: session=x" 127.0.0.1:5730/hello | grep -i access-control`
3. Preflight: add a custom header (`X-Custom`) to the fetch: the browser
   first sends `OPTIONS`, then `GET`.
