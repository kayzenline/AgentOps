# Live measurements

These are immutable observations, separate from deterministic fake baselines.
Do not replace earlier failures with corrected runs.

## Initial DeepSeek measurement (2026-10-29)

- [Actions run](https://github.com/kayzenline/AI-Autonomous-Incident-Diagnosis-Platform/actions/runs/40804677634)
- Source revision: 3ca1d4589aa2abac2103f3e950bda074b8c1f3ab.
- Artifact copied without changing its JSON into 2026-10-29-deepseek-initial.json.
- Frozen-v1: 29 scenarios, 3 repeats per version, deepseek-flash, thinking disabled, temperature 0.
- FAULT Top-1: M3 83.33%, M4 0%; delta -83.33 percentage points.
- M3: 84 completed / 3 failed. M4: 8 completed / 79 failed.
- Judge commentary completed for 58 first-repeat reports. Judge success does not establish diagnosis correctness.
- This is evidence of a broken live M4 integration, not a usable claim that the agent improves on single-shot diagnosis.
- The first report omitted failure reasons. It cannot establish individual failure causes for all 79 failures.

## Diagnostic reproduction (2026-10-30)

- [Actions run](https://github.com/kayzenline/AI-Autonomous-Incident-Diagnosis-Platform/actions/runs/40987692938)
- One non-holdout scenario, cpu-saturation-checkout, k=3; not a full-set score.
- M4 failed all three times: DiagnosisReport rejected invented top-level evidence/evidence_keys fields.
- Source inspection showed M4 omitted both the report schema and tool catalog from model messages. Fake-model tests masked this missing public contract.
- The repair supplies existing contract schemas and generic tool descriptions, without per-scenario hints or ground truth, and requests JSON mode.
- Preserve deterministic baseline files and scenario hashes. Re-run measurements under the repaired revision before starting M6.


## Repaired contract smoke (2026-10-30)

- [Actions run](https://github.com/kayzenline/AI-Autonomous-Incident-Diagnosis-Platform/actions/runs/40987880238)
- Source revision: 1dde468; selected non-holdout scenarios cpu-saturation-checkout and unknown-latency-only, k=3.
- All 12 diagnoses (6 M3 and 6 M4) completed and matched the expected verdict/cause where applicable; no illegal accepted citations. Judge completed.
- M4 used 7–8 tool calls per diagnosis. These two cases confirm the contract integration works, not full-set accuracy or a gain over M3.
- Full frozen-set remeasurement is required before claiming improvement or starting memory ablations.

## Repaired full DeepSeek no-memory measurement (2026-10-30)

- [Actions run](https://github.com/kayzenline/AI-Autonomous-Incident-Diagnosis-Platform/actions/runs/40988173433)
- Source revision: `d20db86e1556c3e39c17e39594804c3c7dae2d0c`.
- Artifact copied verbatim into `2026-10-30-deepseek-repaired.json` (SHA-256 `311965794c211176486e53a1dd08fe88e9acbd6336a6b9d6128ca99a83dc161b`).
- Settings: `frozen-v1` (29 scenarios, 9 holdouts), `k=3` repeats (87 observations per version), `deepseek-flash` via `https://api.deepseek.com`, `deepseek_thinking: disabled`, `temperature: 0.0`.
- Completion: M3 `86/87` completed (`1` failed on `db-pool-with-cpu-herring` repeat 3 after schema retry); M4 `87/87` completed (`0` failed, compared with `79/87` failed before contract repair).
- Headline (`M4 Top-1 minus M3 Top-1`): `-0.1167` (`M3 Top-1 = 0.8500`, `M4 Top-1 = 0.7333`).
- `Top-3`: M3 `0.9333`, M4 `0.7667` (`delta = -0.1666`).
- `Verdict accuracy`: M3 (`FAULT: 0.9333`, `NOT_A_FAULT: 0.9333`, `UNKNOWN: 0.7500`), M4 (`FAULT: 0.9333`, `NOT_A_FAULT: 0.8000`, `UNKNOWN: 0.7500`).
- `Evidence recall / precision`: M3 (`0.9333` / `0.7292`), M4 (`0.7472` / `0.6750`).
- `FAULT severity accuracy`: M3 `0.6333`, M4 `0.8333` (`+0.2000`).
- `Citation metrics`: `first_output_illegal_citation_rate` is `0.0000` (M3) and `0.0230` (M4); `accepted_illegal_citation_rate` is `0.0000` for both.
- `agreement@3`: M3 `0.9770`, M4 `0.9425`. Judge commentary status: `completed` (`58` first-repeat commentaries).
- Tool budget: M4 averaged `6.74` tool calls per run across all 87 runs (max `8`), versus M3's code-swept `13.28` average (max `33`).
- Limitations & analysis (no-memory reference for M6):
  - M4 recovered `1/3` on `drilldown-truncated-dns` and `1/3` on `dependency-with-cpu-herring` (both `0/3` in M3), proving that multi-step window narrowing works on a live model.
  - However, M4 scored `0/3` on `drilldown-payments-pool`, `multihop-checkout-payments-pool`, and `multihop-checkout-pricing-dns` (all `3/3` in M3). M3's harness sweeps every service in `scenario.world.services` upfront (`22–33` tool calls), whereas no-memory M4 spent its `7–8` tool calls on local `checkout` metrics/logs and stopped at the first-hop `dependency_timeout` without pivoting to `payments` or `pricing`.
  - Recurring nightly runs remain disabled (`EVAL_NIGHTLY_ENABLED=false`) to prevent unattended API spend.

## Live DeepSeek M6 3-way memory ablation & non-holdout prompt verification (2026-11-04)

- [Actions run](https://github.com/kayzenline/AI-Autonomous-Incident-Diagnosis-Platform/actions/runs/41819885445)
- Source revision: `157ae5474fff6f0d17f61a66a58ea90e1e3197d3` (PR `#48`, Issue `#46`).
- Artifact copied verbatim into `2026-11-04-deepseek-m6-ablation.json` (SHA-256 `0f3f4369169052ad633b95d72f4a0b9c1171db37ad5bdf496e193bd8e5a7a549`).
- Settings: `deepseek-flash` via `https://api.deepseek.com`, `deepseek_thinking: disabled`, `temperature: 0.0`, `k=3` repeats, `--include-m6` enabled, plus 5 targeted non-holdout scenarios (`db-pool-with-cpu-herring`, `drilldown-payments-pool`, `multihop-checkout-payments-pool`, `normal-fluctuation`, `vague-log-healthy`).
- **M6 3-way memory ablation on live `deepseek-flash` (`m6-v1`, 6 scenarios × `k=3` = 18 runs per mode, 54 total runs)**. Accuracy, evidence, memory, and tool-call metrics below use only the six first-repeat case rows per mode; only agreement uses all repeats:
  - `no_memory`: `Top-1 = 0.5000` (`3/6`), `evidence_recall = 0.3889`, `evidence_precision = 0.3611`, `avg_tool_calls = 6.1667`, `agreement@3 = 0.9444`.
  - `episodic`: `Top-1 = 1.0000` (`6/6`, **`+0.5000` vs. `no_memory`**), `agreement@3 = 1.0000`, `memory_recall@k = 1.0000`, `memory_citation_precision = 1.0000`, `evidence_recall = 0.6667`, `evidence_precision = 0.6500`, `avg_tool_calls = 5.6667`.
  - `episodic_plus_semantic`: `Top-1 = 1.0000` (`6/6`, **`+0.5000` vs. `no_memory`**), `agreement@3 = 1.0000`, `memory_recall@k = 1.0000`, `memory_citation_precision = 1.0000`, `evidence_recall = 0.7222` (`+0.0555` over `episodic`), `evidence_precision = 0.7778` (`+0.1278` over `episodic`), `avg_tool_calls = 5.5000`.
  - **Explicit contamination & staleness refusal**: The artifact records `0.0000` (`0/4` first-repeat contaminated/stale cases) for each memory-enabled mode and `null` (N/A) for `no_memory`. All four stored rows have `contaminated_memory_refuted: false`. Correct Top-1 predictions do not establish the explicit rejection event required by the scorer; the artifact does not retain per-repeat case rows to substantiate a 12-run refusal claim.
- **Targeted non-holdout prompt verification (`k=3`)**:
  - `multihop-checkout-payments-pool`: improved from `0/3` in `2026-10-30-deepseek-repaired.json` to **`3/3` (`Top-1 = 1.0000`, `db_pool_exhausted`)** after multi-hop drill-down prompt guidance.
  - `normal-fluctuation` (`2/3 -> 3/3`) and `vague-log-healthy` (`1/3 -> 3/3`): `NOT_A_FAULT` verdict accuracy improved to **`1.0000` (`6/6`)**.
  - `drilldown-payments-pool` and `db-pool-with-cpu-herring` remained `0/3` on `deepseek-flash` without episodic memory (because `drilldown-payments-pool` shows `"ok"` in `get_dependency_health(checkout)` unless the model proactively queries `payments` from `known_services`, which episodic memory resolves in `episodic-multidep-inventory-pool` `3/3`).

## Live Vertex AI Gemini evaluation on `synthetic-200-v1` (2026-12-30)

- Artifact: `2026-12-30-gemini-synthetic-200-v1.json` (SHA-256 `1251d5691189375a511fbec914cb750f9dc8ef580bcc700ccfe41e707835e2ee`).
- Scope & isolation: evaluated on a separate **200-case synthetic suite (`synthetic-200-v1`, SHA-256 `96167d846d0fc77f290e94a5b5c231ec968515aa84375d7a33c859bdabdeb4bb`)** spanning 6 families (`50` `multi_hop`, `40` `misleading`, `30` `pool`, `30` `stale_memory`, `25` `tool_error`, `25` `insufficient`; gold verdicts `146` `FAULT`, `19` `NOT_A_FAULT`, `35` `UNKNOWN`). Strictly separated from `frozen-v1` (`29` scenarios, `9` holdouts) and `m6-v1` (`6` scenarios).
- Platform: Google Cloud Vertex AI Interactions API (`aiplatform.googleapis.com`, `global`, official ADC, `store=False`, zero external server tools). Total across all experiments: **1,666 live runs** (~AUD 15.02 estimated across B04-verified AUD Flash/Flash-Lite runs + US$0.053 Carbon pilot).
- **Full 200-case single-pass & M4 summary (`k=1` unless noted)**:
  - `AgentOps-M1-rules` (offline local): `completion=1.0000`, `diagnosis_match=0.5850` (`117/200`), `fault_top1=0.5068` (`74/146`), `top1_with_source_evidence=0.4658`, `unknown_recall=1.0000` (`35/35`), `healthy_recall=0.4211` (`8/19`).
  - `gemini-3.5-flash-lite` (`low`, free-form): `completion=0.9250` (`185/200`), `diagnosis_match=0.8300` (`166/200`), `fault_top1=0.8904`, `unknown_recall=0.4857` (`17/35`), `illegal_citation=0.0000`, p50 `1.11s`, est. `AUD 0.246`. All 15 schema failures had correct top-1 root cause (13 `contradicting_evidence` spelling drifts + 2 duplicate-`cause` multi-hop hypotheses).
  - `gemini-3.5-flash-lite` (`low`, structured JSON Schema): `completion=0.9900` (`198/200`), `diagnosis_match=0.8850` (`177/200`), `fault_top1=0.9863` (`144/146`, paired McNemar vs free-form `p=0.0013`), `top1_with_source_evidence=0.9726`, `multi_hop=0.9600` (`+20.0 pp`), `unknown_recall=0.4000` (`14/35`), `illegal_citation=0.0000`, p50 `1.31s`, est. `AUD 0.293` (`+470` input tokens/case schema overhead). Eliminated 13/13 key-name typos while 2 cross-item duplicate-`cause` failures remained (JSON Schema does not enforce field uniqueness across array objects).
  - `gemini-3.5-flash-lite` (`medium`, structured): `completion=0.9900`, `diagnosis_match=0.8450` (`169/200`), `fault_top1=0.9863`, `top1_with_source_evidence=0.9863`, **`unknown_recall=0.1714` (`6/35`, paired McNemar vs `low` `p=0.0386`)**, `stale_top1=0.0333`, `103,321` thought tokens, p50 `2.61s`, est. `AUD 0.688`. Extra thinking on the lightweight model caused overthinking rationalization on ambiguous evidence.
  - `gemini-3.5-flash` (`low`, structured): `completion=1.0000` (`200/200`), `diagnosis_match=0.8850` (`177/200`), **`fault_top1=1.0000` (`146/146`)**, **`top1_with_source_evidence=1.0000` (`146/146`)**, `multi_hop=1.0000` (`50/50`, `ev_recall=0.6287`), `unknown_recall=0.4000` (`14/35`: `11/16 = 68.8%` when thinking activated vs `3/19 = 15.8%` when `thought_tokens=0`), `healthy_recall=0.8947`, `illegal_citation=0.0000`, p50 `2.40s`, est. `AUD 2.260`.
  - `gemini-3.5-flash` (`medium`, structured): `completion=0.9950` (`199/200`, 1 `contradictory_citation` on `syn-092`), **`diagnosis_match=0.9700` (`194/200`, paired McNemar vs `low` `p=0.00049`)**, `fault_top1=0.9932` (`145/146`), **`unknown_recall=0.8857` (`31/35`, `+48.6 pp`, paired McNemar `+18/-1`, `p=7.6e-5`)**, `misleading=1.0000`, `multi_hop=1.0000`, `tool_error=1.0000` (`ev_recall=1.0`, `ev_precision=1.0`), `illegal_citation=0.0000`, `285,131` thought tokens, p50 `5.54s`, est. `AUD 5.163`. Completes the 2×2 model-capacity × thinking-depth crossover.
  - `m4-loop` on `gemini-3.5-flash-lite` (`low`, `max_tool_calls=8`, native `investigate()` + `SimulatorTools` + `ReadOnlyVerifier` + strict tool-only `ledger_keys`, `n=200`): `completion=0.9000` (`180/200`), `diagnosis_match=0.7000`, `fault_top1=0.7329`, `top1_with_source_evidence=0.7055`, `unknown_recall=0.4000`, **`unknown_false_fault_rate=0.0286` (`1/35` vs `17/35 = 48.6%` single-pass)**, `healthy_recall=1.0000`, `first_output_illegal_citation=0/200`, `accepted_illegal_citation=0/200`, avg `3.52` tool calls, p50 `6.14s`, est. `AUD 2.233`. Single-service families remained high (`misleading` `97.5%`, `pool` `93.3%`, `stale_memory` `90.0%`), while `multi_hop` fell to `38.0%`.
- **Repeatability (`k=3`, `600` runs on `gemini-3.5-flash-lite` `low` structured, est. `AUD 0.882`)**: `completion=0.9967` (`598/600`), `diagnosis_match=0.8667`, `fault_top1=0.9954` (`436/438`), `healthy_recall=1.0000` (`57/57`), `unknown_recall=0.2571` (`27/105`), overall `agreement@3=0.9567`. Stratified `agreement@3`: `FAULT` `0.9954` (`144/146` unanimous 3/3), `NOT_A_FAULT` `1.0000` (`19/19`), `UNKNOWN` `0.7714` (`16/35 = 45.7%` unanimous).
- **Paired `n=60` M4 backbone comparison (`syn-001`..`syn-060`, covering all 6 families incl. `17` `multi_hop` & `10` `insufficient`)**:
  - `m4-loop` on `gemini-3.5-flash` (`low`, `max_tool_calls=8`, est. `AUD 3.548`): **`completion=60/60 (100.0%)`**, **`fault_top1=45/45 (100.0%)`**, **`top1_with_source_evidence=45/45 (100.0%)`**, **`multi_hop=17/17 (100.0%)`** (vs `m4-flash-lite` `8/17`, paired McNemar `+9/-0`, `p=0.0039`), `tool_error=8/8` (`ev_recall=1.0`, `ev_precision=1.0`), **`fault_evidence_precision=0.924`** (`+17.5 pp` over single-pass `flash-35-low` `0.749`), **`unknown_false_fault_rate=0/10 (0.0%)`** (4 `UNKNOWN`, 6 `NOT_A_FAULT`, 0 false `FAULT` alarms), `first_output_illegal_citation=0/60`, `accepted_illegal_citation=0/60`, avg **`4.10` tool calls** (max `7`), p50 `9.92s`.
- **Frontier pilot (`gemini-4-carbon`, `low`, free-form, `n=6`, `syn-001`..`syn-006`)**: `6/6 (100%)` valid & matched (`5/5` fault Top-1, `1/1` unknown recall, `ev_recall=1.000`, `0` illegal citations, est. `US$0.053`), halted cleanly on `syn-007` after 4 bounded backoff retries on model-specific HTTP 429 throttling (whereas Flash / Flash-Lite completed 1,660 runs with zero 429s).
- **Limitations**: `synthetic-200-v1` reuses synthetic log/scenario templates and does not represent raw production incident logs; `M4-Flash` was measured on the `n=60` paired slice (`syn-001`..`syn-060`) and `gemini-4-carbon` on `n=6` (`syn-001`..`syn-006`); `k=3` repeats cover `flash-lite` (`low` structured) only.
