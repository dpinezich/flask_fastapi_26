# Hello Flask

Minimal Flask example for the opening demo.

> Course venv active; every `cd` starts from the course folder `flask-fastapi-en-<version>/`.

## Run

```bash
cd 1-overview-and-comparison/02-examples/hello_flask
flask --app app run --port 5001
```

## Test

```bash
curl http://127.0.0.1:5001/hello
# {"message":"Hello, Flask!"}
```
