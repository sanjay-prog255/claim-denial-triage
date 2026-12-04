# Claim Denial Triage Evaluation

## Configuration

- Model: openai/gpt-oss-120b
- Evaluation samples: 60
- Reused batch predictions: 60
- Fresh predictions: 0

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
| Total samples | 60 |
| Correct predictions | 57 |
| Incorrect predictions | 3 |
| Accuracy | 95.00% |
| Macro precision | 92.78% |
| Macro recall | 95.43% |
| Macro F1-score | 93.58% |
| Recommendation coverage | 100.00% |
| Abstentions | 0 |

## Classification Report

                          precision    recall  f1-score   support
    
    CORRECT_AND_RESUBMIT       1.00      0.96      0.98        25
                  APPEAL       1.00      0.86      0.92        14
       WRITE_OFF_REQUEST       0.93      1.00      0.97        14
               NO_ACTION       0.78      1.00      0.88         7
    
                accuracy                           0.95        60
               macro avg       0.93      0.95      0.94        60
            weighted avg       0.96      0.95      0.95        60

## Confusion Matrix

Rows represent expected actions.
Columns represent predicted actions.

                          CORRECT_AND_RESUBMIT  APPEAL  WRITE_OFF_REQUEST  NO_ACTION  NEEDS_REVIEW
    CORRECT_AND_RESUBMIT                    24       0                  0          1             0
    APPEAL                                   0      12                  1          1             0
    WRITE_OFF_REQUEST                        0       0                 14          0             0
    NO_ACTION                                0       0                  0          7             0
    NEEDS_REVIEW                             0       0                  0          0             0

## Error Analysis

                expected         predicted  count
                  APPEAL         NO_ACTION      1
                  APPEAL WRITE_OFF_REQUEST      1
    CORRECT_AND_RESUBMIT         NO_ACTION      1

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

## Manual Error Analysis

The agent achieved 95.00% action accuracy, correctly predicting 57 of the 60 labeled samples. All three mismatches were manually investigated against the supplied CARC reference, applicable payer policies, and available claim context.

| CARC | Expected Action | Predicted Action | Findings |
|---|---|---|---|
| 45 | APPEAL | NO_ACTION | The reference recommends no action for contractual adjustments. No applicable payer-specific exception was identified. |
| 18 | CORRECT_AND_RESUBMIT | NO_ACTION | The reference advises against resubmitting exact duplicates. Available claim context confirms that the original claim was already paid. |
| 29 | APPEAL | WRITE_OFF_REQUEST | The reference recommends a write-off for timely filing denials. Although the appeal window remained open, available evidence did not establish grounds for a timely filing appeal. |

### Root Cause Assessment

All three expected actions matched their corresponding historical prior_resolution values. The agent independently generated recommendations using the supplied knowledge base and payer policies rather than copying historical resolutions.

The observed discrepancies suggest a possible disagreement between historical billing decisions and policy-based recommendations. However, independent domain-expert validation would be required to determine whether the expected labels or the recommendations should be revised.

### Limitations and Improvement Opportunities

- Historical resolutions are not treated as authoritative policy or used as prediction shortcuts.
- Free-text claim notes are excluded from external LLM requests to reduce privacy and prompt-injection risks. This may limit access to legitimate contextual evidence.
- Future improvements could include secure extraction of relevant facts from claim notes, access to filing receipts and remittance documentation, and independent review of disputed labels.
- Evaluation measures action agreement on 60 labeled samples, not clinical or operational correctness across the entire queue.

### Final Decision

No model, prompt, business-rule, or evaluation-label changes were made in response to these three mismatches. The original predictions and measured accuracy of 95.00% are retained to preserve evaluation integrity and avoid overfitting to the labeled sample.
