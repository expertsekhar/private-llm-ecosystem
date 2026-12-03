# Answer-quality checks

`quality.py` contains simple screening heuristics:
- Citation coverage: share of answer sentences containing a source filename.
- Lexical context overlap: fraction of answer terms also present in retrieved context.
- Abstention phrase detection.

These signals can be gamed and do not establish factual correctness, entailment, or safe behaviour. For meaningful evaluation, create a representative, human-reviewed test set and measure citation correctness, answer relevance, groundedness, refusal quality, fairness and policy compliance. Review failures manually and track regressions across model and prompt versions.
