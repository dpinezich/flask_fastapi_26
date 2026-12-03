# JWT Auth Demo

Run every command in the course folder `flask-fastapi-en-<version>/` with the course venv
active (the packages are already installed):

```bash
cd 8-best-practices/02-examples/auth_jwt
```

## Running it

```bash
uvicorn app:app --port 5720
```

Browser: http://127.0.0.1:5720/docs → Authorize button in the top right.

## Manually with curl

In a second terminal:

```bash
# Get a token
TOKEN=$(curl -s -X POST 127.0.0.1:5720/token \
  -d 'username=alice&password=wonderland' | jq -r .access_token)

# Protected endpoint
curl -H "Authorization: Bearer $TOKEN" 127.0.0.1:5720/me
```

Without `jq`: extract the token with
`python3 -c "import sys, json; print(json.load(sys.stdin)['access_token'])"`.

## Flows to show in the course

- Token expired (set a short TTL, wait): `401 token expired`
- Invalid token: `401 invalid token`
- Swagger UI "Authorize" with `username=alice password=wonderland`

## Production notes

- **Never** commit `SECRET`; load it from an environment variable or a secret store
- For production: RS256 with key rotation instead of HS256
- Add a refresh token flow (separate endpoint, longer TTL)
- Denylist/revocation only if you really need it (Redis)
