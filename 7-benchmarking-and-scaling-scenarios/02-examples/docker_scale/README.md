# Docker scaling demo

Shows horizontal scaling: 3 app replicas + Nginx as the load balancer.

> All commands start in the course folder (`flask-fastapi-en-<version>/`). Docker must be running;
> you don't need the course venv here, the app runs in the container.

## Starting

```bash
cd 7-benchmarking-and-scaling-scenarios/02-examples/docker_scale
docker compose up --build --scale app=3
```

Nginx is then reachable at `http://127.0.0.1:5610` (host port 5610, scheme
chapter 7 → 56xx). Inside the containers the app still listens on 8000 and Nginx on 80.

## Testing

In a second terminal:

```bash
for i in {1..10}; do curl -s 127.0.0.1:5610/hello; echo; done
```

Expected output: `served_by` alternates between 3 different
container IDs, because Nginx distributes the requests (strategy in `nginx.conf`:
`least_conn`; without that line, round-robin would be the default).

> **Windows:** the `for` loop runs in Git Bash or WSL. In PowerShell:
> `1..10 | % { curl.exe -s http://127.0.0.1:5610/hello; "" }`.

## More replicas while it runs

```bash
docker compose up -d --scale app=5 --no-recreate
```

After 10 s at most, the new containers get traffic too, without restarting Nginx.
`nginx.conf` takes care of that:

- `resolver 127.0.0.11 valid=10s;`: Nginx asks Docker's internal DNS every 10 s which
  containers are behind the service name `app`.
- `zone api 64k;` + `server app:8000 resolve;`: the upstream list is updated at
  runtime (open-source Nginx 1.27.3 and later, hence `nginx:1.28-alpine`).

Without these three lines, Nginx resolves `app` only **once at startup**. Containers
added later get no traffic; if Nginx starts before all replicas are in DNS, in the
worst case everything lands on a single container.

## Watching health checks in a loop

```bash
for i in {1..100}; do curl -s -o /dev/null -w "%{http_code} " 127.0.0.1:5610/readyz; done
echo
```

`readyz` simulates a flaky downstream dependency: every 10th call **per worker
process** returns `503`. The counter lives in the process's memory; with
3 replicas × 2 workers (`--workers 2` in the Dockerfile), six counters count
independently. So the `503` does not arrive at exactly every 10th response but
scattered, on average about one in ten. In a real app, this is where a `SELECT 1`
against the DB or a ping to the cache backend would go. `livez` is deliberately kept
simple: if it checked downstreams, Kubernetes would kill the pod even though the DB is
to blame.

## Cleaning up

```bash
docker compose down
```
