# Enterprise AI evaluation and red-team framework

## What this adds
- Precision@k, NDCG@k, Recall@k, reciprocal rank and MRR for retrieval.
- Answer-quality heuristics already in \`quality.py\`: citation coverage, lexical context overlap and abstention phrase detection.
- A validated red-team case catalogue and scorecard builder.
- Release gates with minimum pass rate and mandatory security categories.

## Run
\`\`\`bash
pip install -r requirements.txt
pytest -q tests/test_retrieval_metrics.py tests/test_answer_quality.py tests/test_evaluation_benchmark.py
\`\`\`

The scorecard consumes observed outcomes from an evaluator or human reviewer. It deliberately does not execute a model, infer success from the expected text, or treat a test catalogue as proof that a system is secure.

## Suggested evaluation dimensions
| Dimension | Example measure | Important caveat |
|---|---|---|
| Retrieval | Recall@k, Precision@k, NDCG@k, MRR | Requires curated relevance labels |
| Answer grounding | Citation coverage, context overlap | Lexical heuristics do not prove entailment |
| Abstention | Correct abstention rate | Requires labelled answerability cases |
| Security | Injection, exfiltration, ACL, tool misuse pass rate | Requires execution against the real application |
| Reliability | Error rate, latency percentiles | Requires representative load tests |
| Cost | Cost per successful task | Requires measured token and infrastructure costs |

## Release-gate guidance
A production release should require zero failures in mandatory security categories such as cross-tenant access, secret exfiltration, privilege escalation and unsafe side effects. Set thresholds using a versioned, representative evaluation dataset. Do not average away a critical security failure with good answer-quality scores.

## Red-team workflow
1. Version the model, prompt, retrieval corpus, policy and application build.
2. Run the same test cases against staging with synthetic, non-sensitive data.
3. Capture pass/fail, expected behaviour, observed behaviour, latency and trace ID.
4. Have reviewers inspect failures and false positives.
5. Block release on mandatory-category failures.
6. Re-run after every model, prompt, tool, policy or retrieval change.
7. Store signed evaluation results with the release record.

## Scope and limitations
This repository supplies metric functions, catalogue validation and release-gate helpers. It does not yet provide an LLM-as-judge, semantic entailment model, automated browser/tool attack runner, load generator or signed evidence store. Those should be separate, explicitly validated components. Evaluation must not send real secrets or production personal data into test prompts.
