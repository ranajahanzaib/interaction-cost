# Limitations and outstanding work

This repository is an early research implementation and does not yet provide a complete end-to-end research platform.

- Streaming acquisition is available for three source IDs with revision and Parquet SHA-256 manifests, duplicate-ID checks, and removal of source records marked toxic. Downloads are not resumable; the shuffle-buffer sample is not uniform; source-level quality, overlap, and comprehensive moderation analyses are absent.
- Email/phone regex redaction is incomplete; no comprehensive PII review process is integrated.
- No processed real dataset, model artifact, measured research performance, calibration, SHAP attribution, or external validation is included.
- Synthetic model is for interface demonstration only.
- Only two targets are modeled; clarification, reformulation, complexity, multi-step and long-interaction outputs are unavailable.
- Feature coverage, language identification, multilingual/domain validation, statistical study tools, generated reports, and annotation workflows are not implemented. Research routes provide contextual summaries and explicit artifact-unavailable states; they are not a complete interactive analysis suite.
- API has no authentication or rate limiting; deployment is intended for local use.
- The unit tests cover core contracts only; there is no frontend unit or browser end-to-end suite.

The absence of artifacts is intentional and must not be represented as a completed experiment.
