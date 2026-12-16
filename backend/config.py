import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.environ.get("SATQUERY_UPLOAD_DIR", os.path.join(BASE_DIR, "uploads"))
TRACE_DIR = os.environ.get("SATQUERY_TRACE_DIR", os.path.join(BASE_DIR, "traces"))
MAX_CONTENT_LENGTH = 200 * 1024 * 1024
PORT = int(os.environ.get("PORT", "5000"))
OVERLAY_DIR = os.environ.get("SATQUERY_OVERLAY_DIR", os.path.join(BASE_DIR, "overlays"))
VLM_PATH = os.environ.get("SATQUERY_VLM_PATH", "")
VLM_ADAPTER = os.environ.get("SATQUERY_VLM_ADAPTER", "")
