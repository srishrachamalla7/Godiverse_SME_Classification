from typing import Any, Dict
import time
from datetime import datetime, timezone
import math

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse

from pipeline import CompaniesHouseETL, get_api_key, load_sample_company_numbers
import pandas as pd


def _sanitize_for_json(value: Any) -> Any:
    """
    Starlette sets allow_nan=False, so we must replace NaN/Inf with None.
    Also handles nested dict/list structures.
    """
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return None
    if isinstance(value, dict):
        return {k: _sanitize_for_json(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_sanitize_for_json(v) for v in value]
    return value


app = FastAPI(
    title="GoDiverse SME Scoring API",
    version="1.0.0",
    description="Simple FastAPI wrapper around `pipeline.py` (Swagger at /docs).",
)


@app.get("/health")
def health() -> Dict[str, Any]:
    return {"status": "ok"}


@app.post("/run/{run_id}")
def run(run_id: str, sample_size: int = 20, source: str = "sample") -> Any:
    """
    Run scoring for 10-50 companies.

    - source=sample: pick random companies from data/sample_company_numbers.json
    - source=live: use Companies House advanced search for active companies
    """
    if not run_id or run_id.strip() == "":
        raise HTTPException(status_code=400, detail="run_id is required")

    if sample_size < 10 or sample_size > 50:
        raise HTTPException(status_code=400, detail="sample_size must be between 10 and 50")

    etl = CompaniesHouseETL(get_api_key())

    started_at_epoch = time.time()
    started_at_iso = datetime.fromtimestamp(started_at_epoch, tz=timezone.utc).isoformat()
    t0 = time.perf_counter()

    src = source.lower().strip()
    if src == "sample":
        company_numbers = load_sample_company_numbers(sample_size=sample_size)
        df = etl.run_pipeline_for_company_numbers(company_numbers=company_numbers, run_id=run_id)
    elif src == "live":
        df = etl.run_pipeline(sample_size=sample_size, run_id=run_id)
    else:
        raise HTTPException(status_code=400, detail="source must be 'sample' or 'live'")

    elapsed_seconds = time.perf_counter() - t0
    finished_at_epoch = time.time()
    finished_at_iso = datetime.fromtimestamp(finished_at_epoch, tz=timezone.utc).isoformat()

    score = etl.score_dataframe(df)
    # Pandas uses NaN for missing values; convert to None for JSON compliance.
    preview_df = df.head(30).astype(object).where(pd.notnull(df.head(30)), None)
    preview = preview_df.to_dict(orient="records")

    payload = {
        "run_id": run_id,
        "source": src,
        "sample_size": sample_size,
        "output_file": etl.output_file_for_run(run_id),
        "row_count": int(df.shape[0]),
        "started_at": started_at_iso,
        "finished_at": finished_at_iso,
        "elapsed_seconds": elapsed_seconds,
        "score": score,
        "preview": preview,
    }

    return JSONResponse(_sanitize_for_json(payload))


@app.get("/company/{company_number}/pdf-url")
def pdf_url(company_number: str) -> Any:
    etl = CompaniesHouseETL(get_api_key())
    url = etl.resolve_pdf_link(company_number)
    if not url:
        raise HTTPException(status_code=404, detail="no accounts PDF found")
    return {"company_number": company_number, "pdf_url": url}


@app.get("/company/{company_number}/pdf")
def pdf(company_number: str) -> Any:
    """
    Streams the latest accounts PDF (if resolvable).
    """
    etl = CompaniesHouseETL(get_api_key())
    stream = etl.fetch_latest_accounts_pdf_stream(company_number)
    if stream is None:
        raise HTTPException(status_code=404, detail="no accounts PDF found")

    return StreamingResponse(stream, media_type="application/pdf")


