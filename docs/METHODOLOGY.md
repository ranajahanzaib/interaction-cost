# Methodology

The intended question is how much observed interaction structure can be predicted from an initial request. Predictors are restricted to that message. Current features are transparent lexical and structural proxies; targets are observed user-message count and any subsequent user message.

Training uses a single random 80/20 grouped holdout. Identical normalized initial requests are assigned to a single group before splitting. A histogram gradient boosting regressor and classifier are fitted on the training portion. No hyperparameter search or calibration is performed; the holdout must not be used for repeated model selection. Reported outputs from this run are a baseline estimate only. Predictive associations are not causal effects and cannot be interpreted as human effort or task success.
