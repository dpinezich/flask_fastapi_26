# File uploads — FastAPI and Flask

The same upload API in both frameworks: file + description as `multipart/form-data`,
type whitelist, magic-byte check, size limit of 1 MiB, download with `Content-Disposition`.

> Run all commands from the course folder `flask-fastapi-en-<version>/` with the course venv active
> (see `0-material/setup.md`). No separate venv, no `pip install`: everything is already installed.

```bash
cd 5-validation-serialisation-and-documentation/02-examples/file_uploads
uvicorn fastapi_app:app --reload --port 5402   # Swagger UI: http://127.0.0.1:5402/docs
flask --app flask_app run --port 5403          # second terminal: activate the venv, same cd
pytest -q                                      # the same tests against both apps (no server needed)
```

Try it out (in the same folder; `logo.png` is included):

```bash
curl -F "file=@logo.png" -F "description=Company logo" http://127.0.0.1:5402/files
# → {"id":"…","filename":"logo.png",…}: copy the id for the download

curl -s -D - -o copy.png http://127.0.0.1:5402/files/<id>
# shows the headers (Content-Disposition) and saves the file as copy.png

curl -F "file=@logo.png;filename=Übersicht.png" http://127.0.0.1:5402/files
# non-ASCII name: the download returns filename*=UTF-8''%C3%9Cbersicht.png

curl -F "file=@README.md;type=application/x-msdownload" http://127.0.0.1:5402/files
# → 415: type not allowed

curl -F "file=@logo.png" -F "description=Company logo" http://127.0.0.1:5403/files
# the same against the Flask app
```

| | FastAPI | Flask |
|---|---|---|
| File | `file: UploadFile` | `request.files["file"]` |
| Form field | `description: str = Form()` | `request.form["description"]` |
| Size limit | count yourself while reading (`read_limited`) | `MAX_CONTENT_LENGTH` → 413 automatically |
| Sanitise filename | yourself (`clean_filename`: drop `/` and `\`) | `werkzeug.utils.secure_filename` |
| Download name | yourself (`content_disposition`: `filename*=UTF-8''…`) | `send_file(download_name=…)` |
| OpenAPI | upload button in Swagger UI | — |

Important in both: `Content-Type` and filename come from the client and cannot be trusted.
HTTP headers are latin-1: a filename like `Übersicht.png` must appear URL-encoded as
`filename*=UTF-8''…` in the `Content-Disposition` header, otherwise the download becomes a 500.
