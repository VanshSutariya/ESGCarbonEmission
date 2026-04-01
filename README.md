# 🌱 ESG Carbon Accounting Copilot
**AI-Powered Invoice-to-Emissions Platform · CECS 551 · Spring 2026**

Converts invoice PDFs into auditable CO₂e estimates using **DeepSeek-V2.5** (via SiliconFlow) + EPA USEEIO v1.3.

---

## ⚡ Setup — 5 steps

### Step 1 — Get your free SiliconFlow API key
1. Go to **https://siliconflow.cn**
2. Sign up (free) → Dashboard → API Keys → Create Key
3. Copy the key — looks like `sk-xxxxxxxxxxxxxxxx`

### Step 2 — Unzip and enter the project folder
```bash
cd carbon-copilot
```

### Step 3 — Install dependencies
```bash
pip install -r requirements.txt
```

### Step 4 — Add your API key
```bash
cp .env.example .env
```
Open `.env` in any text editor and replace `sk-your-key-here` with your real key:
```
SILICONFLOW_API_KEY=sk-xxxxxxxxxxxxxxxx
```

### Step 5 — Generate sample invoices + launch the app
```bash
python generate_invoices.py    # creates 6 PDF invoices in data/sample_invoices/
python web_app.py              # opens at http://localhost:5000
```

---

## 🎬 How to use the demo

1. Open `http://localhost:5000`
2. Upload any PDF from `data/sample_invoices/`
3. Review the extracted invoice fields and line items
4. Run NAICS classification, override if needed, then calculate emissions
5. Inspect the results dashboard, line-level trace, and generated audit note

**Best starting invoice:** `invoice_001_cloud_services.pdf` — clean layout, 4 IT items, high confidence.

---

## 🤖 AI/ML Pipeline

```
PDF Invoice
    │
    ├─ pdfplumber          → raw text extraction
    │
    └─ DeepSeek-V2.5       → Task 1: Structured extraction (NLP / Document AI)
       (SiliconFlow API)      Returns: {vendor, date, invoice_number, line_items[], total}
            │
            └─ DeepSeek-V2.5  → Task 2: Few-shot NAICS-6 classification
                                 Returns: top-3 codes + confidence scores
                                 Taxonomy: 45 NAICS-6 codes from EPA USEEIO v1.3
                                      │
                                      └─ Deterministic CO₂e Engine (no ML)
                                           Formula: CO₂e (kg) = Spend ($) × EF (kg CO₂e/$)
                                           Source:  EPA USEEIO v1.3, 2022 USD purchaser prices
                                                │
                                                └─ DeepSeek-V2.5 → Task 3: Audit note (NLG)
                                                                     GHG Protocol Scope 3 Cat. 1
```

---

## 📁 File Structure

```
carbon-copilot/
├── web_app.py              ← Flask web app — run this
├── config.py               ← API settings & model selection
├── llm_client.py           ← Shared SiliconFlow/OpenAI client
├── extractor.py            ← PDF text → structured JSON (DeepSeek)
├── classifier.py           ← Line item → NAICS-6 + confidence (DeepSeek)
├── emissions.py            ← Deterministic CO₂e + audit notes (DeepSeek)
├── factor_store.py         ← 45 EPA USEEIO v1.3 factors
├── generate_invoices.py    ← Creates 6 sample PDF invoices
├── templates/              ← Server-rendered HTML templates
├── static/                 ← CSS for the Flask UI
├── requirements.txt
├── .gitignore
├── .env.example            ← Copy to .env and add your key
└── data/
    ├── sample_invoices/    ← Generated sample PDFs
    └── web_state/          ← Temporary Flask workflow state
```

---

## 🔄 Switching AI Models

Edit `config.py` — change one line:
```python
# Options (all free on SiliconFlow):
DEFAULT_MODEL = "deepseek-ai/DeepSeek-V2.5"         # recommended
DEFAULT_MODEL = "Qwen/Qwen2.5-72B-Instruct"          # alternative
DEFAULT_MODEL = "deepseek-ai/DeepSeek-R1-Distill-Llama-8B"  # faster/lighter
```

---

## 📊 Evaluation Targets (Phase 3 Rubric)

| Component | Metric | Target |
|-----------|--------|--------|
| Extraction | Field-level accuracy | ≥ 90% on clean PDFs |
| Classification | Top-1 NAICS accuracy | ≥ 75% |
| Classification | Top-3 recall | ≥ 90% |
| CO₂e Engine | Formula correctness | 100% (deterministic) |
| End-to-End | Time per invoice | < 15s |

---

## 🛠 Troubleshooting

| Error | Fix |
|-------|-----|
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` again |
| `API key invalid` | Check `.env` — no spaces around the `=` sign |
| `No text found in PDF` | Use a digital PDF, not a scanned image |
| `JSONDecodeError` | Model returned malformed JSON — retry once |
| Port in use | Run `python3 web_app.py` on a different port or stop the existing Flask process |

---

## 👥 Team — CECS 551 Spring 2026
Vansh Sutariya · Dhruvit Sangani · Venish Korat · Rashmin Gajera
Department of Computer Engineering and Computer Science, CSULB
