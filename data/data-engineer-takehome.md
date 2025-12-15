# GoDiverse Analytics Data Engineer Take-Home Assignment – Detailed Instructions

---

## Task: UK SME Classification Data Pipeline with ETL

Build a production-grade ETL pipeline that:

- **Extracts** company data and financial accounts for 1,000+ companies using the Companies House API efficiently and reliably. Handle API rate limits and errors gracefully.
- **Transforms** raw data by cleaning, validating, enriching (e.g., employee estimates), and classifying companies as SMEs or non-SMEs per Procurement Act 2023 criteria.
- **Loads** processed data into clean, versioned, well-structured formats (CSV, Parquet, or SQLite) with appropriate metadata and logs.
- Implements data quality checks and logs throughout pipeline stages and outputs summary reports on data completeness and classification results.

---

## SME Classification Logic

- Use official UK Procurement Act 2023 criteria:
  - Fewer than 250 employees AND
  - Annual turnover ≤ £44 million OR balance sheet total ≤ £38 million.
- Handle missing or incomplete data carefully and flag uncertain classifications.
- Provide confidence scores or reasons for classification outcomes.

---

## Deliverables

1. **Code:** Full data pipeline codebase implementing extraction, transformation, and loading.
2. **Outputs:** Structured dataset with classified companies, summary report on SME percentages, data quality metrics, and industry distributions.
3. **Documentation:** 
   - README including setup, running instructions, architecture overview, assumptions, classification methodology, data quality processes, known limitations, and improvements roadmap.
   - Inline code documentation with clear comments and type hints.
4. **Optional (Bonus):** Trading name extraction, data lineage tracking, monitoring/logging, unit tests, containerization, feature engineering.

---

## Evaluation Criteria

| Criteria                      | Weight | Description                                     |
|------------------------------|--------|------------------------------------------------|
| ETL Pipeline & Data Handling | 35%    | Robust API integration, modular extraction, transformation, and loading |
| Data Quality & Validation    | 25%    | Completeness checks, error handling, logging   |
| SME Classification Logic     | 20%    | Correct criteria implementation, edge case handling |
| Documentation & Reporting    | 15%    | Clarity, thoroughness of README and code docs |
| Output & Schema Quality      | 5%     | Data format, schema completeness and clarity   |

---

## Notes

- The Companies House API rate limit is 600 requests per 5 minutes; your code should handle limitations gracefully.
- Start testing with the provided 50-company sample, then scale to 1,000+ companies while documenting challenges.
- You may use AI tools (Copilot, ChatGPT) but ensure understanding and be ready to discuss.
- Technical feedback is provided within 5 business days; selected candidates will be invited to a follow-up technical interview.

---

## Useful Resources

- [Companies House API Documentation](https://developer-specs.company-information.service.gov.uk/companies-house-public-data-api/reference)
- [Official SME Definition (UK Procurement Act 2023)](https://www.gov.uk/government/publications/procurement-act-2023-short-guides/supplementary-information-small-and-medium-sized-enterprises-definition-html)
- [Companies House Developer Hub](https://developer.company-information.service.gov.uk/get-started)
