# Invoice Confidence Validator

A Streamlit dashboard for investigating invoice extraction errors. Compare confidence with known answers, inspect the source document and test review rules on new JSON. Runs locally with no API key or paid extraction calls.

![Five readings of one invoice date, including a wrong date at 96% extraction confidence](docs/date-study.svg)

## Try it locally

Use Python 3.12. From this directory on Linux or macOS, run

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1
```

On Windows, create the environment with `py -3.12 -m venv .venv` and activate it in PowerShell with `.\.venv\Scripts\Activate.ps1`. Then use the same two Python commands. Open [localhost:8501](http://localhost:8501).

### A two-minute walkthrough

1. In **Benchmark**, change the threshold from 80% to 97%. Check the false alarms as well as the number of missed errors. Open the confidence bands for dates and handling.
2. In **Inspect a run**, compare `enhanced5-2.pdf` to `source5.pdf`. The date changes from November 13, 2028 to November 15, 2026. Use the source PDF for a closer look.
3. In **Validate JSON**, try [the example](data/example.json). Set the receipt date to December 22, 2026 and the window to zero days. The date falls after receipt even though extraction confidence is 0.96. Edit the values or upload another result and download the review.

## Findings

The supplied dataset contains 37 live Unsiloed Basic extraction runs on 11 synthetic invoice identities from two layouts. It includes repeats and degraded copies. Of 296 fields, 291 matched the generator values. All five mismatches came from one invoice. See [the field-level evidence](data/results.csv) and [the experiment notes](docs/study.md).

| Check at the default settings | Score alone | Additional rule |
| --- | ---: | ---: |
| Wrong dates flagged across five affected runs | 4 | 5 |
| Correct handling amounts sent to review across 37 runs | 26 | 3 |

The date rule was selected after seeing the failure. Every handling value was correct, so the study cannot measure missed handling errors. Results are descriptive. They do not establish model-wide calibration or predict the effect on production invoices.

## Using your own data

Paste the top-level field dictionary or upload a JSON file up to 1 MiB. The dashboard accepts the [eight field names](data/schema.txt) used here. Values are strings. Each nested score is a number from 0 to 1. For example, this partial record triggers review for missing fields.

```json
{
  "date": {
    "value": "2028-11-13",
    "score": {"extraction_score": 0.96, "grounding_score": 0.98}
  }
}
```

Extra keys are ignored. Remove any outer API response wrapper first. The app reviews extracted JSON and displays bundled PDFs. It does not run OCR on new PDFs.

Use the local server for sensitive files. An uploaded file goes to the server running Streamlit. The app does not persist uploads or call an external inference service. The supplied examples contain synthetic data only.

## Review policy

- The date check uses an ISO date, your receipt date and the allowed number of days into the future. Adjust the window for legitimate future invoices. An incorrect date in the past may still pass.
- The handling check requires a verified one-product USD template with a handling charge and no tax, discounts or other adjustments. It checks the amount against quantity times unit price, then reconciles the total using decimal arithmetic. It also checks numeric grounding and total confidence. Balancing amounts can still contain related errors.
- The inspector independently flags low grounding and missing fields. Its field-level flags can differ from the two isolated benchmark comparisons. No score is rewritten and no invoice is approved automatically.

## Development

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
ruff check .
ruff format --check .
```

The validation logic is in [validator.py](validator.py). [benchmark.py](benchmark.py) computes the tables from CSV. The CI workflow runs the tests, including Streamlit AppTest, on Python 3.12. No network access is required for tests after installing dependencies.

Independent portfolio project by Muqeet Mahmood. No affiliation with Unsiloed AI.
