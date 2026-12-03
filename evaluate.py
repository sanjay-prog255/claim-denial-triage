import argparse
import time
from pathlib import Path

import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support
)

from app.config import EVAL_PATH, GROQ_MODEL
from app.agent.graph import triage_claim
from app.schemas import Action
from batch import load_completed_results


LABELS = [
    action.value for action in Action
] + ["NEEDS_REVIEW"]


def format_report_block(value):

    return "\n".join(
        "    " + line
        for line in str(value).splitlines()
    )


def evaluate(batch_path, report_path):

    labeled = pd.read_csv(
        EVAL_PATH,
        dtype=str,
        keep_default_na=False
    )

    if labeled.empty:
        raise ValueError("Evaluation dataset is empty")

    if labeled["line_id"].duplicated().any():
        raise ValueError("Duplicate evaluation claim IDs")

    expected = labeled["expected_action"].str.strip()

    if not expected.isin(LABELS).all():
        raise ValueError("Unknown expected action")

    completed = load_completed_results(
        Path(batch_path)
    )

    actual_actions = []
    predicted_actions = []

    reused_count = 0
    fresh_count = 0

    print("Total evaluation samples:", len(labeled))
    print("-" * 50)

    for index, (_, row) in enumerate(
        labeled.iterrows(),
        start=1
    ):

        line_id = row["line_id"]
        actual = row["expected_action"].strip()

        if line_id in completed:

            result = completed[line_id]
            reused_count += 1

        else:

            result = triage_claim(
                line_id
            ).model_dump(mode="json")

            fresh_count += 1

            time.sleep(3)

        predicted = result["action"] or "NEEDS_REVIEW"

        actual_actions.append(actual)
        predicted_actions.append(predicted)

        outcome = (
            "MATCH"
            if actual == predicted
            else "MISMATCH"
        )

        print(f"[{index}/{len(labeled)}] {outcome}")

    accuracy = accuracy_score(
        actual_actions,
        predicted_actions
    )

    active_labels = [
        label for label in LABELS
        if label in actual_actions
        or label in predicted_actions
    ]

    precision, recall, f1, _ = (
        precision_recall_fscore_support(
            actual_actions,
            predicted_actions,
            labels=active_labels,
            average="macro",
            zero_division=0
        )
    )

    abstentions = predicted_actions.count(
        "NEEDS_REVIEW"
    )

    coverage = (
        len(predicted_actions) - abstentions
    ) / len(predicted_actions)

    correct_count = sum(
        actual == predicted
        for actual, predicted in zip(
            actual_actions,
            predicted_actions
        )
    )

    classification = classification_report(
        actual_actions,
        predicted_actions,
        labels=active_labels,
        zero_division=0
    )

    matrix = confusion_matrix(
        actual_actions,
        predicted_actions,
        labels=LABELS
    )

    matrix_df = pd.DataFrame(
        matrix,
        index=LABELS,
        columns=LABELS
    )

    comparisons = pd.DataFrame({
        "expected": actual_actions,
        "predicted": predicted_actions
    })

    errors = comparisons[
        comparisons["expected"]
        != comparisons["predicted"]
    ]

    error_summary = (
        errors.groupby(
            ["expected", "predicted"]
        )
        .size()
        .reset_index(name="count")
        .sort_values("count", ascending=False)
    )

    classification_text = format_report_block(
        classification
    )

    matrix_text = format_report_block(
        matrix_df.to_string()
    )

    error_text = (
        "No action mismatches found."
        if errors.empty
        else format_report_block(
            error_summary.to_string(index=False)
        )
    )

    report = f"""# Claim Denial Triage Evaluation

## Configuration

- Model: {GROQ_MODEL}
- Evaluation samples: {len(labeled)}
- Reused batch predictions: {reused_count}
- Fresh predictions: {fresh_count}

## Methodology

Compare the agent's final recommended action against
the senior biller's expected action.

Abstentions are represented as NEEDS_REVIEW and
included in the overall evaluation.

Macro metrics assign equal weight to each action
class present in the expected or predicted results.

## Results

| Metric | Value |
|---|---:|
| Total samples | {len(labeled)} |
| Correct predictions | {correct_count} |
| Incorrect predictions | {len(errors)} |
| Accuracy | {accuracy:.2%} |
| Macro precision | {precision:.2%} |
| Macro recall | {recall:.2%} |
| Macro F1-score | {f1:.2%} |
| Recommendation coverage | {coverage:.2%} |
| Abstentions | {abstentions} |

## Classification Report

{classification_text}

## Confusion Matrix

Rows represent expected actions.
Columns represent predicted actions.

{matrix_text}

## Error Analysis

{error_text}

## Limitations

- Evaluation measures action agreement, not clinical
  correctness or deadline accuracy.
- The labeled sample contains only 60 claim lines.
- LLM responses may vary between runs.
- Reused predictions must belong to the same dataset
  and agent configuration.
- Error patterns require manual investigation before
  drawing conclusions about their root causes.
- Provider failures may contribute to abstentions.
"""

    report_path = Path(report_path)

    report_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    report_path.write_text(
        report,
        encoding="utf-8"
    )

    print("\n" + "=" * 50)
    print("EVALUATION SUMMARY")
    print("=" * 50)

    print("Total samples:", len(labeled))
    print("Correct predictions:", correct_count)
    print("Incorrect predictions:", len(errors))

    print(f"Accuracy: {accuracy:.2%}")
    print(f"Macro precision: {precision:.2%}")
    print(f"Macro recall: {recall:.2%}")
    print(f"Macro F1-score: {f1:.2%}")
    print(f"Coverage: {coverage:.2%}")

    print("Abstentions:", abstentions)
    print("Reused predictions:", reused_count)
    print("Fresh predictions:", fresh_count)

    print("\nConfusion matrix:")
    print(matrix_df)

    print("\nError summary:")
    print(error_summary.to_string(index=False))

    print("\nReport saved to:", report_path)


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Evaluate claim denial triage agent"
    )

    parser.add_argument(
        "--batch",
        default="outputs/batch_results.jsonl"
    )

    parser.add_argument(
        "--report",
        default="EVAL_REPORT.md"
    )

    args = parser.parse_args()

    evaluate(
        batch_path=args.batch,
        report_path=args.report
    )
    