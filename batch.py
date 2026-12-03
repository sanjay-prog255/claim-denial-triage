import argparse
import json
import time

from pathlib import Path
from collections import Counter

from app.agent.graph import triage_claim
from app.tools.data_loader import get_open_denials
from app.schemas import TriageResult


def load_completed_results(output_path):

    completed = {}

    if not output_path.exists():
        return completed

    with output_path.open("r", encoding="utf-8") as file:

        for line in file:

            if not line.strip():
                continue

            result = TriageResult.model_validate_json(line)

            completed[result.line_id] = result.model_dump(
                mode="json"
            )

    return completed


def run_batch(output_path, limit=None, delay=3.0):

    output_path = Path(output_path)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    denials = get_open_denials()

    total_rows = len(denials)

    # Process each unique claim line once.
    # Conflicting records are handled by claim_lookup.py.
    line_ids = denials["line_id"].drop_duplicates().tolist()

    unique_count = len(line_ids)

    print("Total open denial rows:", total_rows)
    print("Unique claim line IDs:", unique_count)
    print("Extra duplicate rows:", total_rows - unique_count)

    if limit is not None:
        line_ids = line_ids[:limit]

    completed = load_completed_results(output_path)

    pending = [
        line_id
        for line_id in line_ids
        if line_id not in completed
    ]

    print("Total selected claims:", len(line_ids))
    print("Already completed:", len(line_ids) - len(pending))
    print("Remaining claims:", len(pending))
    print("-" * 50)

    start_time = time.monotonic()

    try:

        with output_path.open("a", encoding="utf-8") as file:

            for index, line_id in enumerate(pending, start=1):

                result = triage_claim(line_id)

                record = result.model_dump(mode="json")

                # Pause on a possible temporary LLM failure.
                if result.reason.startswith(
                    "Unable to generate a reliable AI recommendation."
                ):

                    print(
                        "Possible LLM failure or rate limit. "
                        "Batch paused. Retry later."
                    )

                    break

                file.write(
                    json.dumps(record, ensure_ascii=False) + "\n"
                )

                file.flush()

                completed[line_id] = record

                print(
                    f"[{index}/{len(pending)}] "
                    f"{record['action'] or 'NO_RECOMMENDATION'} "
                    f"| {record['status']}"
                )

                if index < len(pending):
                    time.sleep(delay)

    except KeyboardInterrupt:

        print("\nBatch interrupted. Completed results saved.")

    except Exception:

        print("\nBatch stopped due to a processing error.")
        print("Completed results have been retained.")

        raise SystemExit(1) from None

    selected_results = [
        completed[line_id]
        for line_id in line_ids
        if line_id in completed
    ]

    action_counts = Counter(
        item["action"] or "NO_RECOMMENDATION"
        for item in selected_results
    )

    status_counts = Counter(
        item["status"]
        for item in selected_results
    )

    elapsed = time.monotonic() - start_time

    print("\n" + "=" * 50)
    print("BATCH SUMMARY")
    print("=" * 50)

    print("Completed:", len(selected_results))
    print("Remaining:", len(line_ids) - len(selected_results))
    print("Elapsed seconds:", round(elapsed, 2))

    print("\nAction distribution:")

    for action, count in action_counts.items():
        print(f"{action}: {count}")

    print("\nStatus distribution:")

    for status, count in status_counts.items():
        print(f"{status}: {count}")

    print("\nOutput saved to:", output_path)

    if len(selected_results) != len(line_ids):
        raise SystemExit(1)


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Batch claim denial triage"
    )

    parser.add_argument(
        "--output",
        default="outputs/batch_results.jsonl"
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None
    )

    parser.add_argument(
        "--delay",
        type=float,
        default=3.0
    )

    args = parser.parse_args()

    if args.limit is not None and args.limit <= 0:
        parser.error("--limit must be positive")

    if args.delay < 0:
        parser.error("--delay cannot be negative")

    run_batch(
        output_path=args.output,
        limit=args.limit,
        delay=args.delay
    )

    