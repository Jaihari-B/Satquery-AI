const express = require("express");
const cors = require("cors");
const multer = require("multer");
const axios = require("axios");
const FormData = require("form-data");

const PORT = process.env.PORT || 4000;
const ML_URL = process.env.ML_URL || "http://127.0.0.1:5000";
const MAX_FILES = 2;
const MAX_FILE_BYTES = 100 * 1024 * 1024;

const app = express();
app.use(cors());

const upload = multer({
  storage: multer.memoryStorage(),
  limits: { fileSize: MAX_FILE_BYTES, files: MAX_FILES },
});

const rejection = (code, message) => ({ status: "rejected", errors: [{ code, message }] });

app.get("/api/health", async (req, res) => {
  try {
    const { data } = await axios.get(`${ML_URL}/api/health`, { timeout: 3000 });
    res.json({ gateway: "ok", ml: data.status });
  } catch (error) {
    res.status(503).json({ gateway: "ok", ml: "unreachable" });
  }
});

app.post("/api/query", upload.array("images", MAX_FILES), async (req, res) => {
  const question = (req.body.question || "").trim();
  if (!question) return res.status(400).json(rejection("empty_question", "question is required"));
  if (!req.files || req.files.length === 0) {
    return res.status(400).json(rejection("no_images", "at least one image is required"));
  }
  const form = new FormData();
  form.append("question", question);
  if (req.body.modalities) form.append("modalities", req.body.modalities);
  req.files.forEach((file) => {
    form.append("images", file.buffer, { filename: file.originalname, contentType: file.mimetype });
  });
  try {
    const response = await axios.post(`${ML_URL}/api/query`, form, {
      headers: form.getHeaders(),
      maxBodyLength: Infinity,
      maxContentLength: Infinity,
      timeout: 10 * 60 * 1000,
      validateStatus: () => true,
    });
    res.status(response.status).json(response.data);
  } catch (error) {
    res.status(502).json(rejection("ml_unreachable", "analysis service is not reachable"));
  }
});

const proxyGet = (path) => async (req, res) => {
  try {
    const response = await axios.get(`${ML_URL}${path(req)}`, {
      responseType: "stream",
      validateStatus: () => true,
      timeout: 30000,
    });
    res.status(response.status);
    if (response.headers["content-type"]) res.set("Content-Type", response.headers["content-type"]);
    response.data.pipe(res);
  } catch (error) {
    res.status(502).json(rejection("ml_unreachable", "analysis service is not reachable"));
  }
};

app.get("/api/trace/:id", proxyGet((req) => `/api/trace/${encodeURIComponent(req.params.id)}`));
app.get("/api/overlays/:name", proxyGet((req) => `/api/overlays/${encodeURIComponent(req.params.name)}`));
app.get("/api/tools", proxyGet(() => "/api/tools"));

app.use((error, req, res, next) => {
  if (error instanceof multer.MulterError) {
    return res.status(400).json(rejection("upload_error", error.message));
  }
  res.status(500).json(rejection("gateway_error", "unexpected gateway error"));
});

app.listen(PORT, () => console.log(`gateway listening on ${PORT}`));
