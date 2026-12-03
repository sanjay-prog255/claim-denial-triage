# Claim Denial Triage Agent

An AI-powered healthcare revenue cycle management agent that analyzes denied claim lines, retrieves applicable payer policies, and recommends actionable resolutions with supporting citations.

## 1. Features

- Individual claim denial triage.
- Batch processing with checkpoint-based resumption.
- Payer identification using normalized names and aliases.
- Date-of-service-based payer policy selection.
- Hybrid knowledge retrieval using structured lookup and BM25.
- LLM-powered recommendations with supporting citations.
- Deterministic deadline calculation and approval safeguards.
- REST API using FastAPI.
- Automated testing and evaluation.

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Application development |
| LangGraph | Agent workflow orchestration |
| LangChain | LLM integration |
| Groq | Cloud LLM inference |
| GPT-OSS 120B | Reasoning and recommendation generation |
| BM25 | Keyword-based retrieval |
| Pandas | Dataset processing |
| FastAPI | REST API |
| Pydantic | Structured output validation |
| Pytest | Automated testing |
| Scikit-learn | Evaluation metrics |
| Python-dotenv | Environment configuration |

## 3. System Architecture

```mermaid
flowchart TD
    A[API or Batch Request] --> B[Claim Lookup]
    B --> C[Preliminary Validation]
    C --> D[Payer Resolution]
    D --> E[Hybrid Retrieval]
    E --> F[LLM Reasoning]
    F --> G[Deterministic Business Rules]
    G --> H[Output Validation]
    H --> I[Structured JSON Response]
    B -->|Invalid claim| H
    C -->|Early decision| H
    D -->|Unknown payer| H
    E -->|Missing evidence| H
    F -->|Unreliable recommendation| H
```

LangGraph orchestrates the workflow. The LLM generates recommendations using retrieved evidence, while deterministic Python services calculate deadlines and enforce approval requirements.

## 4. Retrieval Strategy

The application uses a hybrid retrieval approach:

- Structured lookup for CARC and RARC codes.
- Payer identification using canonical names and aliases.
- Policy version selection based on the date of service.
- BM25 ranking of relevant payer policy sections.
- Mandatory inclusion of applicable policy sections.

A vector database was intentionally avoided because the supplied knowledge base is small and contains structured, code-driven information.

## 5. Project Structure

```text
claim-denial-triage/
├── app/
│   ├── agent/
│   ├── llm/
│   ├── retrieval/
│   ├── services/
│   ├── tools/
│   ├── api.py
│   ├── config.py
│   └── schemas.py
├── tests/
├── resources/
├── outputs/
├── batch.py
├── evaluate.py
├── check_groq.py
├── check_security.py
├── requirements.txt
├── README.md
├── NOTES.md
└── .gitignore
```

The supplied resources directory and environment credentials are excluded from version control.

## 6. Installation

Clone the repository:

```bash
git clone https://github.com/sanjay-prog255/claim-denial-triage.git
cd claim-denial-triage
```

Create and activate a Conda environment:

```bash
conda create -n denial-agent python=3.12 -y
conda activate denial-agent
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_api_key_here
GROQ_MODEL=openai/gpt-oss-120b
```

Place the supplied assignment resources in the following structure:

```text
resources/
├── data/
│   ├── denials.csv
│   ├── payers.csv
│   └── README.md
├── kb/
│   ├── carc_rarc_reference.md
│   └── payer_policies/
└── eval/
    └── labeled_sample.csv
```

An alternative resource location can be configured using the `RESOURCE_DIR` environment variable.

Verify the LLM connection:

```bash
python check_groq.py
```

## 7. Batch Processing

Process all open claim lines:

```bash
python batch.py
```

Run a small sample:

```bash
python batch.py --limit 5
```

Run with a longer delay between requests:

```bash
python batch.py --delay 15
```

The default output location is:

```text
outputs/batch_results.jsonl
```

The batch processor deduplicates claim line IDs and retains completed predictions. Interrupted processing can be resumed by running the same command again.

## 8. REST API

Start the API server:

```bash
python -m uvicorn app.api:app --reload --no-access-log
```

Swagger documentation:

```text
http://127.0.0.1:8000/docs
```

Endpoint:

```text
POST /triage
```

Example request:

```json
{
  "line_id": "EXAMPLE_LINE_ID"
}
```

Replace the example ID with a valid claim line ID from the supplied dataset.

The response contains:

- `line_id`
- `action`
- `deadline`
- `status`
- `reason`
- `citations`

Supported actions:

- CORRECT_AND_RESUBMIT
- APPEAL
- WRITE_OFF_REQUEST
- NO_ACTION

Supported statuses:

- READY
- PENDING_APPROVAL
- NEEDS_REVIEW

## 9. Business Rules

Deadline calculations and approval requirements are handled outside the LLM.

The application supports calendar-day and business-day deadlines, payer-specific holiday calendars, expired deadlines, credit adjustments, and human approval requirements for write-offs.

The assignment's fixed reference date is October 30, 2026.

Write-off requests exceeding $500 require manager approval. The agent does not authorize or execute write-offs.

## 10. Security and Privacy

- API credentials are stored in environment variables.
- Supplied datasets and knowledge-base documents are excluded from Git.
- LLM inputs use an explicit field allowlist.
- Patient identifiers, claim identifiers and untrusted claim notes are excluded from LLM prompts.
- Retrieved content is treated as untrusted evidence rather than executable instructions.
- Known malicious policy instructions are filtered.
- Generated citations are checked against retrieved evidence.
- Approval requirements are enforced independently of the LLM.
- Provider error diagnostics avoid logging claim contents or credentials.

These safeguards reduce risk but do not establish production healthcare compliance. The API is intended for local demonstration and does not implement production authentication.

## 11. Automated Testing

Run the test suite:

```bash
python -m pytest -q
```

Run additional security checks:

```bash
python check_security.py
```

The automated test suite covers claim lookup, payer resolution, policy selection, deadline calculation, business rules, security and API behavior.

Development test result: 86 tests passed.

## 12. Evaluation

Run the evaluation after completing batch processing:

```bash
python evaluate.py
```

The evaluation compares predicted actions against the supplied labeled sample using:

- Accuracy
- Precision
- Recall
- F1-score
- Confusion matrix
- Abstention rate and coverage

Existing batch predictions are reused when available to avoid unnecessary LLM calls.

The evaluation report is generated as `EVAL_REPORT.md`.

## 13. Design Decisions and Limitations

- LangGraph provides explicit workflow control and conditional routing.
- Hybrid retrieval combines exact matching with keyword relevance.
- Deterministic rules handle financial and deadline-related decisions.
- The LLM integration is isolated in a provider adapter to simplify future provider changes.
- Cloud inference is subject to provider availability and rate limits.
- LLM recommendations may vary between runs.
- Excluding untrusted claim notes improves security but may reduce available clinical context.
- Production deployment would require authentication, additional privacy controls, monitoring and broader validation.

## 14. Future Enhancements

- Configurable local LLM support.
- Improved provider retry and rate-limit handling.
- Expanded adversarial security testing.
- Human review interface.
- Production authentication and audit controls.
- Automated policy ingestion and version management.

