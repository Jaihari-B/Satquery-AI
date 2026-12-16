import axios from "axios";

export const API_URL = import.meta.env.VITE_API_URL || "http://localhost:5000";

const client = axios.create({ baseURL: API_URL, timeout: 10 * 60 * 1000 });

export async function submitQuery(question, entries) {
  const form = new FormData();
  form.append("question", question);
  entries.forEach((entry) => form.append("images", entry.file));
  if (entries.some((entry) => entry.modality)) {
    form.append("modalities", entries.map((entry) => entry.modality).join(","));
  }
  try {
    const { data } = await client.post("/api/query", form);
    return data;
  } catch (error) {
    if (error.response && error.response.data) return error.response.data;
    return {
      status: "error",
      errors: [{ code: "network", message: "Could not reach the server. Is the gateway running?" }],
    };
  }
}

export const overlayUrl = (path) => (path ? `${API_URL}${path}` : null);
