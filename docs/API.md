# API

The service uses FastAPI and exposes generated OpenAPI at `/openapi.json` and interactive docs at `/docs`.

| Route                                                                                                      | Purpose                                                                     |
| ---------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| `GET /api/v1/health`, `/status`, `/capabilities`                                                           | service health and declared availability                                    |
| `POST /api/v1/predict`                                                                                     | one initial request; returns 503 if no model is available                   |
| `POST /api/v1/predict/batch`                                                                               | bounded list of requests                                                    |
| `POST /api/v1/predict/compare`                                                                             | 2–4 independently predicted requests, with causal caution                   |
| `POST /api/v1/features/extract`                                                                            | initial-message feature values                                              |
| `GET /api/v1/features`, `/models`, `/datasets`                                                             | registries and source availability notes                                    |
| `GET /api/v1/features/{feature_id}`                                                                        | one feature registry entry                                                  |
| `GET /api/v1/analytics/overview`                                                                           | aggregate dataset overview or explicit unavailable result                   |
| `GET /api/v1/analytics/distributions`, `/domains`, `/languages`, `/correlations`, `/conversation-patterns` | aggregate research summaries; unavailable where the required data is absent |
| `GET /api/v1/conversations`                                                                                | paginated sanitized metadata; never returns transcript content              |
| `GET /api/v1/models/{id}` and `/metrics`, `/calibration`, `/importance`, `/slices`                         | model metadata and available evaluation artifacts                           |
| `GET /api/v1/experiments`, `/experiments/{id}`, `/ablation`, `/reports`                                    | local artifact listings; empty or unavailable until generated               |

Input text is capped at 12,000 characters; batches are capped at 20 and comparisons at four requests. Prediction input is not persisted by the service. User-provided content is treated as inert text. This API has no authentication or rate limiting and is intended for local research use, not direct public exposure. Unsupported targets and missing artifacts are reported as unavailable rather than filled with estimated values.
