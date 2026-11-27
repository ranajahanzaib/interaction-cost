# Model cards

## Synthetic demonstration model

Purpose: exercise the local prediction flow. It is fitted at runtime from original synthetic prompt examples and synthetic illustrative labels. It has not been trained or evaluated on real conversations. Its probabilities, ranges, and outputs are not scientific evidence.

## Locally trained baseline

Purpose: predict observed user-message count and follow-up probability from initial-message features. Intended use is exploratory research only, after source terms, privacy treatment, data quality, and evaluation are reviewed. Training stores dataset fingerprint and schema version. No model is included in the repository. Fairness, external validity, calibration, subgroup performance, and human label validation are unknown.
