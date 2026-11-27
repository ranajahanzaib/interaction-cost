# Explainability

The prediction screen currently displays the largest raw feature values as input signals. These values are descriptive, not model contributions and not explanations of why a prediction changed. SHAP, permutation importance, dependence analysis, counterfactuals, and local attribution are not implemented. The interface labels these values as raw input signals to avoid implying causal or faithful feature attribution.
