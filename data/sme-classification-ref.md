# SME Classification Criteria Reference
## UK Procurement Act 2023

---

## Overview

This document provides the official criteria for classifying businesses as Small and Medium-sized Enterprises (SMEs) under the UK Procurement Act 2023.

**Important**: These thresholds are specific to the Procurement Act 2023 and differ from Companies House or HMRC definitions used for financial reporting purposes.

---

## Core Threshold Criteria

To qualify as an SME, an enterprise must meet **BOTH** of the following criteria:

### 1. Employee Count
- **Fewer than 250 staff**

### 2. Financial Thresholds (Either/Or)
- **Annual turnover ≤ £44 million** OR
- **Balance sheet total ≤ £38 million**

---

## Classification Examples

### **Qualifies as SME:**

1. **Company A:**
   - Employees: 100
   - Turnover: £30m
   - Balance sheet: £25m
   - **Result: SME** ✓

2. **Company B:**
   - Employees: 249
   - Turnover: £44m
   - Balance sheet: £40m
   - **Result: SME** ✓ (turnover threshold met)

3. **Company C:**
   - Employees: 50
   - Turnover: £50m
   - Balance sheet: £35m
   - **Result: SME** ✓ (balance sheet threshold met)

### **Does NOT qualify as SME:**

1. **Company D:**
   - Employees: 250
   - Turnover: £40m
   - Balance sheet: £30m
   - **Result: NOT SME** ✗ (exceeds employee limit)

2. **Company E:**
   - Employees: 100
   - Turnover: £50m
   - Balance sheet: £40m
   - **Result: NOT SME** ✗ (exceeds both financial thresholds)

3. **Company F:**
   - Employees: 249
   - Turnover: £45m
   - Balance sheet: £39m
   - **Result: NOT SME** ✗ (exceeds both financial thresholds)

---

## SME Sub-Categories (Optional Enhancement)

While not required for the Procurement Act classification, SMEs can be further broken down:

### Micro Business
- **0-9 employees**
- **Turnover OR balance sheet ≤ €2m** (~£1.7m)

### Small Business
- **10-49 employees**
- **Turnover OR balance sheet ≤ €10m** (~£8.5m)

### Medium Business
- **50-249 employees**
- **Turnover < €50m OR balance sheet < €43m** (~£42.5m / ~£36.5m)

---

## Important Ownership Considerations

**Note**: The full SME definition also considers ownership structure:

- **Independent enterprise**: Can be assessed on its own merits
- **Linked/Connected enterprise**: Must include linked entities when calculating thresholds

For this assignment, you can **assume all companies are independent** unless you want to implement ownership analysis as a bonus feature.

---

## Data Extraction from Companies House

### Where to Find Employee Count

Companies House does not always have direct employee count data. You may need to:

1. **Check accounts data** for "average number of employees"
2. **Estimate from accounts notes** if available
3. **Flag as "unknown"** if not available and exclude from classification
4. **BONUS**: Implement estimation heuristics based on:
   - Turnover per employee benchmarks by industry (SIC code)
   - Balance sheet size correlations
   - Historical trends if multiple years available

### Where to Find Financial Data

From the **Accounts** endpoint of Companies House API:

- **Turnover**: Usually in profit & loss statement
- **Balance sheet total**: Sum of all assets or total equity + liabilities
- **Note**: Look for most recent filed accounts
- **Handle**: Companies may file abbreviated accounts with limited information

### Expected Data Availability

| Company Size | Typical Data Availability |
|--------------|---------------------------|
| **Micro (<10 employees)** | Often file micro-entity accounts (very limited data) |
| **Small (10-49)** | May file abbreviated accounts (limited detail) |
| **Medium (50-249)** | More likely to file full accounts |
| **Large (250+)** | Usually file full detailed accounts |

---

## Implementation Guidance

### Recommended Approach

```python
def classify_sme(employee_count, turnover, balance_sheet_total):
    """
    Classify company as SME based on Procurement Act 2023 criteria.
    
    Args:
        employee_count: Number of employees (int or None)
        turnover: Annual turnover in £ (float or None)
        balance_sheet_total: Balance sheet total in £ (float or None)
    
    Returns:
        dict with classification result and confidence
    """
    
    # Check employee threshold
    if employee_count is None:
        return {
            "classification": "UNKNOWN",
            "confidence": 0.0,
            "reason": "Missing employee count"
        }
    
    if employee_count >= 250:
        return {
            "classification": "NOT_SME",
            "confidence": 1.0,
            "reason": "Exceeds employee limit (≥250)"
        }
    
    # Check financial thresholds
    if turnover is None and balance_sheet_total is None:
        return {
            "classification": "UNKNOWN",
            "confidence": 0.0,
            "reason": "Missing all financial data"
        }
    
    # Either threshold can qualify
    meets_turnover = turnover <= 44_000_000 if turnover else False
    meets_balance = balance_sheet_total <= 38_000_000 if balance_sheet_total else False
    
    if meets_turnover or meets_balance:
        confidence = 1.0 if (turnover and balance_sheet_total) else 0.7
        return {
            "classification": "SME",
            "confidence": confidence,
            "reason": f"Meets criteria: <250 employees, "
                     f"turnover={meets_turnover}, balance={meets_balance}"
        }
    
    return {
        "classification": "NOT_SME",
        "confidence": 1.0,
        "reason": "Exceeds both financial thresholds"
    }
```

### Handling Edge Cases

1. **Missing Employee Data**
   - Mark as "UNKNOWN" with low confidence
   - BONUS: Implement estimation logic
   - Document assumption made

2. **Missing Financial Data**
   - If one threshold available, use it
   - If both missing, mark as "UNKNOWN"
   - Note: Micro entities often don't report turnover

3. **Dormant Companies**
   - Check company status
   - May exclude from analysis or flag separately

4. **Recently Incorporated**
   - May not have filed accounts yet
   - Flag and handle appropriately

5. **Currency Conversion**
   - Companies House stores in GBP
   - Be aware of historical exchange rates if needed

---

## Data Quality Metrics to Track

Your pipeline should report:

1. **Classification Distribution**
   - % SME
   - % Not SME  
   - % Unknown (insufficient data)

2. **Data Completeness**
   - % with employee count
   - % with turnover data
   - % with balance sheet data
   - % with complete financial data

3. **Confidence Distribution**
   - Average confidence score
   - Distribution by confidence level

4. **Edge Cases Encountered**
   - Dissolved companies
   - Dormant companies
   - Companies with no accounts filed

---

## Expected Output Schema

Your output data should include (at minimum):

```json
{
  "company_number": "00000006",
  "company_name": "MARKS AND SPENCER GROUP PLC",
  "company_status": "active",
  "incorporation_date": "1926-06-01",
  "sic_codes": ["47190", "64209"],
  "employees": 80000,
  "turnover_gbp": 11500000000,
  "balance_sheet_total_gbp": 9800000000,
  "sme_classification": "NOT_SME",
  "classification_confidence": 1.0,
  "classification_reason": "Exceeds employee limit (≥250)",
  "data_quality_flags": [],
  "extraction_timestamp": "2025-11-03T00:00:00Z",
  "accounts_filing_date": "2024-05-31",
  "data_source": "companies_house_api"
}
```

---

## References

- **Official SME Definition**: https://www.gov.uk/government/publications/procurement-act-2023-short-guides/supplementary-information-small-and-medium-sized-enterprises-definition-html
- **Companies House API Docs**: https://developer-specs.company-information.service.gov.uk/companies-house-public-data-api/reference
- **Procurement Act 2023**: https://www.legislation.gov.uk/ukpga/2023/54/contents

---

## Notes for Candidates

- **Be pragmatic**: Perfect data is rare. Document your assumptions and trade-offs.
- **Prioritize data quality**: Better to flag uncertainty than make incorrect classifications.
- **Think about scale**: How would your approach handle 100,000 companies?
- **Consider business value**: What additional data would help public procurement officers?

Good luck!
