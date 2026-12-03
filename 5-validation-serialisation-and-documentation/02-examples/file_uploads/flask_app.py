"""File uploads with Flask: request.files + MAX_CONTENT_LENGTH.

Start (in this example's folder):
    flask --app flask_app run --port 5403
Try it out:
    curl -F "file=@logo.png" -F "description=Company logo" http://127.0.0.1:5403/files
"""
from io import BytesIO
from uuid import uuid4

from flask import Flask, abort, jsonify, request, send_file
from werkzeug.utils import secure_filename

ALLOWED = {
    "image/png": b"\x89PNG\r\n\x1a\n",
    "image/jpeg": b"\xff\xd8\xff",
    "application/pdf": b"%PDF-",
    "text/plain": b"",
}

app = Flask(__name__)
# Werkzeug itself aborts larger requests with 413 before your view runs.
app.config["MAX_CONTENT_LENGTH"] = 1 * 1024 * 1024

_files: dict[str, tuple[dict, bytes]] = {}


@app.errorhandler(413)
def too_large(_err):
    return jsonify(detail="File larger than 1024 KiB"), 413


@app.post("/files")
def upload_file():
    file = request.files.get("file")
    if file is None or file.filename == "":
        abort(400, "Field 'file' is missing")
    if file.mimetype not in ALLOWED:
        return jsonify(detail=f"Type {file.mimetype!r} not allowed"), 415

    data = file.read()
    if not data.startswith(ALLOWED[file.mimetype]):
        return jsonify(detail="Content does not match the declared type"), 415

    meta = {
        "id": uuid4().hex,
        # secure_filename turns "../../etc/passwd" into a harmless "etc_passwd"
        # and keeps only ASCII ("Übersicht.png" → "Ubersicht.png")
        "filename": secure_filename(file.filename) or "upload",
        "content_type": file.mimetype,
        "size": len(data),
        # Regular form fields end up in request.form, not in request.files
        "description": request.form.get("description", "")[:200],
    }
    _files[meta["id"]] = (meta, data)
    return jsonify(meta), 201


@app.get("/files/<file_id>")
def download_file(file_id: str):
    if file_id not in _files:
        abort(404)
    meta, data = _files[file_id]
    return send_file(
        BytesIO(data),
        mimetype=meta["content_type"],
        as_attachment=True,
        download_name=meta["filename"],
    )
