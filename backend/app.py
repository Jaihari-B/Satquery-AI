import os
import shutil
import uuid

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename

import config
import tools  # noqa: F401
from controller.pipeline import run_pipeline
from controller.registry import list_tools
from audit.logger import load_trace


def _error(code, message, status):
    return jsonify({"status": "rejected", "errors": [{"code": code, "message": message}]}), status


def create_app(upload_dir=None, trace_dir=None, overlay_dir=None):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = config.MAX_CONTENT_LENGTH
    app.config["UPLOAD_DIR"] = upload_dir or config.UPLOAD_DIR
    app.config["TRACE_DIR"] = trace_dir or config.TRACE_DIR
    app.config["OVERLAY_DIR"] = overlay_dir or config.OVERLAY_DIR
    CORS(app)

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok"})

    @app.get("/api/tools")
    def tools_list():
        return jsonify({"tools": list_tools()})

    @app.post("/api/query")
    def query():
        question = (request.form.get("question") or "").strip()
        files = request.files.getlist("images")
        if not question:
            return _error("empty_question", "question is required", 400)
        if not files:
            return _error("no_images", "at least one image is required", 400)
        raw = request.form.get("modalities", "")
        modalities = [item.strip() or None for item in raw.split(",")] if raw else []
        workdir = os.path.join(app.config["UPLOAD_DIR"], uuid.uuid4().hex)
        os.makedirs(workdir, exist_ok=True)
        try:
            paths = []
            for index, file in enumerate(files):
                filename = secure_filename(file.filename or "") or f"image_{index}"
                path = os.path.join(workdir, f"{index}_{filename}")
                file.save(path)
                paths.append(path)
            result = run_pipeline(
                question, paths, modalities, app.config["TRACE_DIR"], app.config["OVERLAY_DIR"]
            )
        finally:
            shutil.rmtree(workdir, ignore_errors=True)
        code = {"ok": 200, "rejected": 422}.get(result["status"], 500)
        return jsonify(result), code

    @app.get("/api/trace/<trace_id>")
    def trace_detail(trace_id):
        data = load_trace(trace_id, app.config["TRACE_DIR"])
        if data is None:
            return jsonify({"status": "error", "errors": [{"code": "not_found", "message": "trace not found"}]}), 404
        return jsonify(data)

    @app.get("/api/overlays/<name>")
    def overlay(name):
        return send_from_directory(app.config["OVERLAY_DIR"], name, mimetype="image/png")

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=config.PORT, debug=True)
