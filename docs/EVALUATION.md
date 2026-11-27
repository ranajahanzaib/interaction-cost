# Evaluation

Training writes test-set MAE and RMSE for observed user-turn counts and Brier score and ROC AUC for follow-up where both classes occur in the holdout. It also writes train/test row counts and test prevalence. These are real measurements only after the command is run against a named dataset; this repository contains no research dataset or measured research result.

The current single holdout is not an independent test if it is repeatedly used for model selection. Calibration, confidence intervals, slices by language/domain/source, temporal and external validation, baselines, error analysis, and robustness checks are outstanding. Do not interpret a missing metric as zero.
