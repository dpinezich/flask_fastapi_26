"""Starter for the chapter 1 exercise, Flask. A copy of the demo; the gaps are marked TODO."""
import os

from flask import Flask, jsonify

# TODO task 2: define the constants APP_NAME ("hello-flask") and APP_VERSION ("0.1.0").

app = Flask(__name__)


@app.route("/hello")
def hello():
    return jsonify({"message": "Hello, Flask!"})


# TODO task 1: GET /healthz returns {"status": "ok"} with status code 200.


# TODO task 2: GET /version returns {"app": APP_NAME, "version": APP_VERSION}.


if __name__ == "__main__":
    # WARNING: debug=True only locally! The Werkzeug debugger allows
    # arbitrary code execution in the browser. Never use it in production.
    app.run(port=5011, debug=True)
