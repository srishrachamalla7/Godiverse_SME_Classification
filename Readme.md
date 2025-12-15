## GoDiverse Analytics – Data Engineer Take‑Home (UK SME Classification)

This project is a small ETL pipeline + API wrapper that classifies UK companies as **SME / NOT_SME / UNKNOWN** using Companies House data, following the **Procurement Act 2023** definition:

- **Employees < 250** AND
- **Turnover ≤ £44m OR Balance sheet total ≤ £38m**

The repo is set up to work well for an interview demo: you can run a 10–50 company batch, get a CSV output, a scorecard, and (when available) fetch the latest accounts PDF for a company.

---

### What’s in the repo

- **Pipeline**: `pipeline.py`
  - Pulls company profile + filing history from Companies House
  - Resolves the latest accounts **PDF URL** via the Document API (handles the 302 redirect)
  - Applies SME classification logic and writes CSV
- **API**: `main.py`
  - FastAPI app with Swagger UI at `/docs`
  - Endpoints to run scoring by `run_id`, plus PDF endpoints
- **Assignment materials**: `data/`
  - `data/sample_company_numbers.json` is a provided list of 50 company numbers for testing
  - `data/data-engineer-takehome.md` and `data/sme-classification-ref.md` describe the expected criteria/output

---

### Current state (what works today)

#### Extraction (live)
- Uses the Companies House API to fetch company profile information and filing history.

#### Document retrieval (live)
- For each company, tries to resolve the latest accounts PDF link (Document API → 302 redirect → final S3 URL).
- The API also exposes:
  - `GET /company/{company_number}/pdf-url`
  - `GET /company/{company_number}/pdf` (streams the PDF bytes when downloadable)

#### Transform (prototype)
- SME classification is implemented, including “reason” strings.
- When data is missing, classification can fall back to **UNKNOWN**.

#### Load
- Writes CSV outputs:
  - `sme_classification_results_{run_id}.csv` when a run id is provided
  - otherwise `sme_classification_results.csv`

#### Scoring / reporting (lightweight)
- The API response includes a simple **scorecard** (classification distribution + data completeness).
- The API also returns a **preview** (first ~30 rows) and timing (`elapsed_seconds`).

---

### What’s mocked (and why)

Companies House does not reliably provide turnover / balance sheet total / employee counts as clean JSON fields for all companies; those values are typically embedded in accounts PDFs/iXBRL.

So for the current prototype, the financial fields are **simulated** to validate:
- the pipeline structure,
- the SME logic wiring,
- outputs and reporting,
- and the end-to-end API demo.

This is the main piece to replace to make the pipeline “fully real”.

---

## How to run

### 1) Install dependencies

```bat
pip install -r requirements.txt
```

### 2) Set Companies House API key

Windows CMD:

```bat
set COMPANIES_HOUSE_API_KEY=your_key_here
```

PowerShell:

```powershell
$env:COMPANIES_HOUSE_API_KEY="your_key_here"
```

### 3) Run the API (recommended)

Full step-by-step commands + curl examples are in `RUN_API.md`.

```bat
uvicorn main:app --reload
```

Open Swagger UI:
- `http://127.0.0.1:8000/docs`

### 4) Run the pipeline directly (no API)

```bat
python pipeline.py
```

---

## API overview (minimal)

- `GET /health`
- `POST /run/{run_id}?sample_size=10..50&source=sample|live`
  - `source=sample` uses `data/sample_company_numbers.json` (best for demos)
  - `source=live` uses Companies House advanced search for active companies
- `GET /company/{company_number}/pdf-url`
- `GET /company/{company_number}/pdf`

---

## Future work (roadmap)

### 1) Make financial extraction real (OCR/iXBRL → structured → scoring)

Target flow:

1. **Same as today (until PDF)**: profile + filings → resolve latest accounts PDF URL
2. **OCR / iXBRL parsing**
   - If PDF is image-based: OCR (e.g., Textract or Tesseract)
   - If iXBRL is available: parse iXBRL directly (more reliable than OCR)
3. **Structured extraction**
   - Extract canonical fields:
     - `employees`
     - `turnover_gbp`
     - `balance_sheet_total_gbp`
   - Normalize units, handle multi-year filings, track the filing date used
4. **SME classification**
   - Compute classification + reason + confidence (higher when both employee and financials are present)
5. **Outputs**
   - CSV/Parquet + a small per-run summary report (completeness, unknown rate, distribution)

### 2) Better rate limiting & scaling to 1,000+ companies

The current code already tracks request timestamps, but for a “production-grade” run, the usual improvements are:

- **Token bucket / leaky bucket limiter**: enforce 600 requests / 5 minutes precisely and consistently across threads/workers.
- **Bounded concurrency**: cap parallelism (e.g., a small worker pool) so you don’t overwhelm either your own machine or the API.
- **Exponential backoff + jitter**: for transient 429/5xx responses.
- **Cache aggressively**: company profile and filing history are stable; caching avoids re-fetching across reruns.
- **Batch strategy**: run in chunks (e.g., 100-company batches) and checkpoint outputs so a run can resume after failures.
- **Multi-key approach** (if you have multiple keys and it’s allowed): shard work by key and apply a limiter per key.
- **Proxy rotation**: technically possible, but typically not needed here; if used at all, keep it for resilience testing rather than as a primary scaling mechanism.

---

### Notes / known limitations

- Financials are currently simulated → output classifications are for pipeline validation, not ground truth.
- Some sample company numbers may not exist or may be dissolved; the pipeline should continue and record missing/failed cases.
