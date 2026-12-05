# GitHub Components Adopted for LUNA MASTER

This record identifies the external projects reviewed and the exact integration boundary.

## 1. Nixtla StatsForecast

- Repository: https://github.com/Nixtla/statsforecast
- License: Apache-2.0
- Version inspected: 2.1.1 (pyproject.toml on the repository's default branch)
- LUNA integration: optional runtime dependency in requirements-optional.txt; loaded lazily by modules/core/luna_forecasting.py.
- Models used: AutoARIMA, AutoETS, Naive, and SeasonalNaive when the series is long enough.
- Capabilities used: point forecasts and model prediction intervals.
- Packaging: LUNA.spec collects StatsForecast only when the optional package is installed in the build environment.
- License text: THIRD_PARTY_LICENSES/StatsForecast-LICENSE.txt.

The numerical forecaster is intentionally optional because StatsForecast brings pandas, SciPy, statsmodels, Fugue, and other dependencies. LUNA's conversational scenario predictor remains available without that package.

## 2. DeepEval

- Repository: https://github.com/confident-ai/deepeval
- License: Apache-2.0
- Reviewed implementation: deepeval/metrics/faithfulness/faithfulness.py and its claim-verdict prompt.
- LUNA integration: the claim extraction and evidence-alignment pattern is implemented in modules/core/luna_accuracy.py using LUNA's existing model router. The DeepEval package itself is not installed or vendored.

The verifier distinguishes supported, contradicted, and not-in-context claims. Missing evidence is not automatically treated as proof that a claim is false.

## 3. SelfCheckGPT

- Repository: https://github.com/potsawee/selfcheckgpt
- License: MIT
- Reviewed implementation: API-prompt consistency method in selfcheckgpt/modeling_selfcheck_apiprompt.py.
- LUNA integration: two alternative answer samples can be compared for consistency when a factual question has no supplied evidence. This is a consistency signal only, not proof of truth. The SelfCheckGPT package itself is not installed or vendored because its standard package pulls in large ML dependencies such as PyTorch, Transformers, spaCy, and BERTScore.

## 4. LUNA-native integration

- modules/core/loky_cognition.py: existing reasoning engine plus scenario prediction and explicit prediction detection.
- modules/core/luna_forecasting.py: StatsForecast adapter and labelled time-series input parser.
- modules/core/luna_accuracy.py: evidence-grounded answer review, self-consistency review, deterministic multiplication correction, Python syntax checking, and one-step correction.
- modules/core/loky_quality_lab.py: persisted verification reports and estimated confidence metadata.
- main.py: routes prediction requests and eligible answers through the corresponding engines.

No third-party component is represented as guaranteeing perfect answers or perfectly accurate forecasts. All review scores are estimates and should be calibrated against LUNA's own labelled evaluation set.
