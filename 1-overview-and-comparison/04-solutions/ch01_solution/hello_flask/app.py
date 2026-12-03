"""Sample solution for the chapter 1 exercise, Flask: the starter with the TODOs filled in."""
import os

from flask import Flask, jsonify

# Task 2: constants, optionally from environment variables (a preview of 12-factor in chapter 8)
APP_NAME = os.getenv("APP_NAME", "hello-flask")
APP_VERSION = os.getenv("APP_VERSION", "0.1.0")

app = Flask(__name__)


@app.route("/hello")
def hello():
    return jsonify({"message": "Hello, Flask!"})


# Task 1
@app.route("/healthz")
def healthz():
    # 200 is the default; you only need the (body, status) tuple for non-200.
    return jsonify({"status": "ok"})


# Task 2
@app.route("/version")
def version():
    return jsonify({"app": APP_NAME, "version": APP_VERSION})


if __name__ == "__main__":
    # WARNING: debug=True only locally! The Werkzeug debugger allows
    # arbitrary code execution in the browser. Never use it in production.
    app.run(port=5011, debug=True)
