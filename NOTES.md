# Development Notes

## 1. Architectural Decisions

- **LangGraph:** Selected for explicit workflow orchestration, conditional routing and separation of responsibilities.
- **Hybrid retrieval:** Combined structured CARC/RARC lookup with BM25. A vector database was unnecessary for the small, structured knowledge base.
- **LLM:** Used Groq with GPT-OSS 120B for evidence-based recommendations, with provider integration isolated from the core workflow.
- **Deterministic rules:** Implemented deadline calculations, financial thresholds and approval safeguards in Python rather than relying on the LLM.

## 2. Assumptions

- The assignment's fixed as-of date is October 30, 2026.
- Applicable payer policies take precedence over general denial-handling guidance.
- Identical duplicate records represent the same claim line; conflicting records require human review.
- Insufficient evidence or unreliable recommendations result in NEEDS_REVIEW.

## 3. Unexpected Findings

- The dataset contained 280 open denial rows but only 275 unique claim line IDs.
- Payer names appeared under multiple aliases and naming conventions.
- Policy version changes required date-of-service-based selection.
- Business-day deadlines required payer-specific holiday handling.
- Embedded instructions in knowledge-base documents attempted to manipulate agent behavior and bypass approval safeguards.
- Groq rate limits interrupted batch processing, highlighting the importance of resumable execution.

## 4. Security and Reliability

The application minimizes information transmitted to the LLM through an explicit field allow
