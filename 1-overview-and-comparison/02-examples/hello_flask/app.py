"""Minimal Flask example: "Hello API"."""
from flask import Flask, jsonify

app = Flask(__name__)


@app.route("/hello")
def hello():
    return jsonify({"message": "Hello, Flask!"})


if __name__ == "__main__":
    # WARNING: debug=True only locally! The Werkzeug debugger allows
    # arbitrary code execution in the browser. Never use it in production.
    app.run(port=5001, debug=True)
