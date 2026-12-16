# SatQuery AI

Agentic satellite image query answering (ISRO PS 26167).

```
React (Vite) frontend (:5173) -> Express gateway (:4000) -> Flask controller (:5000) -> specialist tools
```

## Prerequisites

- **Python** 3.10+ (tested on Python 3.13.1)
- **Node.js** 18+ and **npm**
- **Git**

## Setup & Run on Another Laptop

### 1. Clone the repository

```bash
git clone https://github.com/Jaihari-B/Satquery-AI.git
cd Satquery-AI
```

### 2. Backend (Flask, port `5000`)

Create a virtual environment and install dependencies:

**Windows (PowerShell):**
```powershell
python -m venv myenv
.\myenv\Scripts\Activate.ps1
cd backend
pip install -r requirements.txt
python app.py
```

**macOS / Linux:**
```bash
python3 -m venv myenv
source myenv/bin/activate
cd backend
pip install -r requirements.txt
python app.py
```

### 3. Gateway (Express, port `4000`)

Open a second terminal from the repository root:

```bash
cd gateway
npm install
npm start
```

### 4. Frontend (Vite, port `5173`)

Open a third terminal from the repository root:

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** in your browser. Sample imagery for testing is included in `backend/samples/`.

## Tests

From the `backend/` directory (with the virtual environment activated):

```bash
python -m pytest -v
```

## Tool Status

| Task | Tool | Status |
|---|---|---|
| `change` | Siamese ResNet-18 U-Net (`backend/models/siamese_change.pt`, falls back to Otsu differencing if missing) | Working trained model included |
| `extraction` | SAR backscatter + optical greenness heuristic | Working baseline |
| `vqa` / `caption` | Qwen2-VL-2B adapter | Requires weights: set `SATQUERY_VLM_PATH` (and `SATQUERY_VLM_ADAPTER`) |

Without VLM weights, VQA and captioning return a `model_unavailable` warning and `0.0` confidence.

## Environment Variables

- `PORT` (backend): Flask port, default `5000`
- `SATQUERY_VLM_PATH`: local path or Hugging Face ID of the Qwen2-VL base model
- `SATQUERY_VLM_ADAPTER`: folder containing the QLoRA adapter
- `ML_URL` (gateway): Flask backend address, default `http://127.0.0.1:5000`
- `VITE_API_URL` (frontend): gateway address, configured in `frontend/.env` as `http://localhost:4000`
