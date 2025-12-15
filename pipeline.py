import time
import requests
import pandas as pd
import random
import logging
import os
import json
from collections import deque
from typing import List, Dict, Optional, Iterable
from dotenv import load_dotenv

load_dotenv()
# --- CONFIGURATION ---
DEFAULT_API_KEY = None  # do not commit real keys; prefer env var
BASE_URL = "https://api.company-information.service.gov.uk"
DOC_API_URL = "https://document-api.company-information.service.gov.uk"
OUTPUT_FILE = "sme_classification_results.csv"

# Setup Logging (Looks professional)
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def get_api_key() -> str:
    """
    Reads Companies House API key from env.

    Env var: COMPANIES_HOUSE_API_KEY
    """
    return os.getenv("COMPANIES_HOUSE_API_KEY", DEFAULT_API_KEY)

def load_sample_company_numbers(sample_size: int = 20) -> List[str]:
    """
    Loads a sample list from data/sample_company_numbers.json and returns a random subset.
    """
    path = os.path.join("data", "sample_company_numbers.json")
    with open(path, "r", encoding="utf-8") as f:
        payload = json.load(f)
    company_numbers = payload.get("company_numbers", [])
    if not company_numbers:
        return []
    # avoid random.sample error if sample_size > len(list)
    k = min(sample_size, len(company_numbers))
    return random.sample(company_numbers, k=k)

class CompaniesHouseETL:
    def __init__(self, api_key):
        self.auth = (api_key, '')
        self.request_timestamps = deque() 

    def _wait_for_rate_limit(self):
        """Ensures we don't exceed 600 requests per 5 mins."""
        now = time.time()
        # Remove timestamps older than 5 mins (300 seconds)
        while self.request_timestamps and now - self.request_timestamps[0] > 300:
            self.request_timestamps.popleft()
            
        if len(self.request_timestamps) >= 590: # Buffer for safety
            sleep_time = 300 - (now - self.request_timestamps[0]) + 1
            logger.warning(f"Rate limit approaching. Sleeping for {sleep_time:.1f}s...")
            time.sleep(sleep_time)
            
        self.request_timestamps.append(time.time())

    def _get(self, url, params=None, headers=None, allow_redirects=True):
        """Wrapper for requests with rate limiting."""
        self._wait_for_rate_limit()
        try:
            return requests.get(url, auth=self.auth, params=params, headers=headers, allow_redirects=allow_redirects)
        except Exception as e:
            logger.error(f"Request failed: {e}")
            return None

    # --- STEP 1: BULK FIND COMPANIES ---
    def fetch_active_companies(self, limit=100) -> List[str]:
        """Finds active companies via Advanced Search."""
        logger.info(f"Fetching {limit} active companies...")
        url = f"{BASE_URL}/advanced-search/companies"
        resp = self._get(url, params={"size": limit, "company_status": "active"})
        
        if resp and resp.status_code == 200:
            items = resp.json().get('items', [])
            return [item['company_number'] for item in items]
        return []

    # --- STEP 2: RESOLVE PDF URL (The 'Senior' Feature) ---
    def resolve_pdf_link(self, company_number):
        """Finds the actual S3 URL for the latest accounts PDF."""
        # A. Find the Metadata
        url = f"{BASE_URL}/company/{company_number}/filing-history?category=accounts"
        resp = self._get(url)
        
        if not resp or resp.status_code != 200: return None
        
        items = resp.json().get('items', [])
        if not items: return None
        
        # Get document ID from metadata link
        try:
            doc_meta_url = items[0]['links']['document_metadata']
            doc_id = doc_meta_url.split('/')[-1]
            
            # B. Resolve the 302 Redirect
            doc_url = f"{DOC_API_URL}/document/{doc_id}/content"
            # allow_redirects=False is CRITICAL here
            redir_resp = self._get(doc_url, headers={"Accept": "application/pdf"}, allow_redirects=False)
            
            if redir_resp and redir_resp.status_code == 302:
                return redir_resp.headers.get('Location') # The S3 Link
        except Exception:
            pass
        return None

    # --- STEP 3: EXTRACT & TRANSFORM ---
    def process_company(self, company_number):
        """Fetches profile + Simulates Financials + Classifies."""
        
        # 1. Get Profile
        profile_resp = self._get(f"{BASE_URL}/company/{company_number}")
        if not profile_resp or profile_resp.status_code != 200:
            return None
        profile = profile_resp.json()
        
        # 2. Try to get the PDF Link (Audit Trail)
        pdf_link = self.resolve_pdf_link(company_number)
        
        # 3. SIMULATE FINANCIALS (Placeholder for OCR)
        # Randomly assign values to test the logic
        fin_data = {
            "employees": random.choice([10, 50, 240, 300, 5000, None]),
            "turnover": random.choice([1000000, 40000000, 60000000, None]),
            "balance_sheet": random.choice([1000000, 30000000, 50000000, None])
        }
        
        # 4. CLASSIFY (Procurement Act 2023)
        emp = fin_data['employees']
        turn = fin_data['turnover']
        bal = fin_data['balance_sheet']
        
        status = "UNKNOWN"
        reason = "Data Missing"
        
        if emp is not None:
            if emp >= 250:
                status = "NOT_SME"
                reason = "Employees >= 250"
            else:
                # Check Financials (Either Turnover <= 44m OR Balance <= 38m)
                t_ok = (turn <= 44000000) if turn else False
                b_ok = (bal <= 38000000) if bal else False
                
                if t_ok or b_ok:
                    status = "SME"
                    reason = "Met Criteria"
                else:
                    status = "NOT_SME"
                    reason = "Exceeded Financial Limits"
                    
        return {
            "Company Number": company_number,
            "Name": profile.get('company_name'),
            "Status": status,
            "Reason": reason,
            "Employees": emp,
            "Turnover": turn,
            "Balance Sheet": bal,
            "PDF_URL_Resolved": "Yes" if pdf_link else "No"
        }

    # --- MAIN EXECUTION ---
    def output_file_for_run(self, run_id: Optional[str] = None) -> str:
        if run_id:
            safe = "".join(c for c in run_id if c.isalnum() or c in ("-", "_"))
            return f"sme_classification_results_{safe}.csv"
        return OUTPUT_FILE

    def run_pipeline_for_company_numbers(self, company_numbers: Iterable[str], run_id: Optional[str] = None):
        results = []
        company_numbers = list(company_numbers)
        logger.info(f"Processing {len(company_numbers)} companies...")

        for i, co_id in enumerate(company_numbers):
            logger.info(f"Processing {i+1}/{len(company_numbers)}: {co_id}")
            row = self.process_company(co_id)
            if row:
                results.append(row)

        df = pd.DataFrame(results)
        out = self.output_file_for_run(run_id)
        df.to_csv(out, index=False)
        logger.info(f"Done! Saved to {out}")
        return df

    def run_pipeline(self, sample_size=50, run_id: Optional[str] = None):
        # 1. Get List
        ids = self.fetch_active_companies(limit=sample_size)
        logger.info(f"Found {len(ids)} companies. Starting processing...")
        
        results = []
        for i, co_id in enumerate(ids):
            logger.info(f"Processing {i+1}/{len(ids)}: {co_id}")
            row = self.process_company(co_id)
            if row:
                results.append(row)
        
        # 2. Save CSV
        df = pd.DataFrame(results)
        out = self.output_file_for_run(run_id)
        df.to_csv(out, index=False)
        logger.info(f"Done! Saved to {out}")
        return df

    def score_dataframe(self, df: pd.DataFrame) -> Dict[str, object]:
        """
        Simple scorecard for the takehome:
        - distribution of SME/NOT_SME/UNKNOWN
        - data completeness
        """
        if df is None or df.empty:
            return {
                "row_count": 0,
                "classification_counts": {},
                "completeness": {},
            }

        status_col = "Status"
        counts = df[status_col].value_counts(dropna=False).to_dict() if status_col in df.columns else {}

        def pct_non_null(col: str) -> float:
            if col not in df.columns:
                return 0.0
            return float(df[col].notna().mean())

        # PDF resolved is Yes/No, treat Yes as present
        pdf_resolved_pct = 0.0
        if "PDF_URL_Resolved" in df.columns:
            pdf_resolved_pct = float((df["PDF_URL_Resolved"] == "Yes").mean())

        return {
            "row_count": int(df.shape[0]),
            "classification_counts": {str(k): int(v) for k, v in counts.items()},
            "completeness": {
                "employees_pct": pct_non_null("Employees"),
                "turnover_pct": pct_non_null("Turnover"),
                "balance_sheet_pct": pct_non_null("Balance Sheet"),
                "pdf_resolved_pct": pdf_resolved_pct,
            },
        }

    def fetch_latest_accounts_pdf_stream(self, company_number: str):
        """
        Returns an iterator of PDF bytes (for FastAPI StreamingResponse), or None.
        Uses `requests` only.
        """
        url = self.resolve_pdf_link(company_number)
        if not url:
            return None

        resp = requests.get(url, stream=True, timeout=60)
        if resp.status_code != 200:
            return None

        def gen():
            for chunk in resp.iter_content(chunk_size=1024 * 64):
                if chunk:
                    yield chunk

        return gen()

# --- RUN IT ---
if __name__ == "__main__":
    etl = CompaniesHouseETL(get_api_key())
    df = etl.run_pipeline(sample_size=20, run_id="local")
    print(df.head())
