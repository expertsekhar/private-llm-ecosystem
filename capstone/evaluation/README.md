# Retrieval evaluation starter

The metric functions calculate Recall@k, reciprocal rank and mean reciprocal rank (MRR) using document/chunk IDs. Build a fixed, human-reviewed query set with expected relevant IDs and report results across chunking, embedding and retrieval configurations.

Example:
```python
from capstone.evaluation.metrics import recall_at_k, mean_reciprocal_rank
print(recall_at_k(["chunk-1", "chunk-2"], {"chunk-2"}, 2))
print(mean_reciprocal_rank([(["chunk-1"], {"chunk-1"}), (["chunk-3"], {"chunk-2"})]))
```

Do not treat these retrieval metrics as proof of answer correctness, safety or fairness. Add separate groundedness, citation accuracy, abstention, access-control and human review evaluations.
