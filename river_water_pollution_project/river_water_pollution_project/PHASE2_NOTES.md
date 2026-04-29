# Phase 2 Notes: Spatio-Temporal Graph Model

## Goal

Build a graph-based forecasting model where:

- nodes = river monitoring stations
- edges = upstream to downstream river flow
- target = next-month BOD for all stations together

This is the first spatio-temporal version of the project.

## Script

- [train_phase2_graph.py](train_phase2_graph.py)

## Station Graph

Node order used in the graph:

1. Haridwar
2. Kannauj
3. Kanpur
4. Prayagraj
5. Varanasi

This follows the downstream order of the river stretch in the dataset.

## Adjacency Design

The graph uses a fixed directed upstream-to-downstream adjacency with self-loops.

Interpretation:

- each station receives its own signal
- downstream stations also receive weighted upstream influence
- farther upstream influence is weaker than nearer upstream influence

This is a hand-crafted hydrological prior suitable for the current monthly dataset.

## Model Structure

Current Phase 2 model name:

- `st_graph_gru`

Architecture summary:

1. Build monthly graph snapshots across all 5 stations.
2. Use 12 historical graph snapshots as input.
3. Apply graph mixing with the fixed adjacency matrix.
4. Add station embeddings.
5. Encode the temporal sequence with a GRU.
6. Predict next-month BOD for all stations jointly.

This is a lightweight spatio-temporal graph model tailored to the current data size.

## Input Features

For each node and month:

- `DO`
- `BOD`
- `pH`
- `temp`
- `month_sin`
- `month_cos`

## Train / Validation / Test Setup

The graph model uses the same time-based split logic as Phase 1:

- Train: rows through 2021
- Validation: rows in 2022
- Test: rows in 2023

Because the graph model predicts all stations jointly, this becomes:

- 96 train graph samples
- 12 validation graph samples
- 11 test graph samples

Each graph sample is one monthly snapshot sequence across all 5 stations.

## Command Used

```bash
python .\train_phase2_graph.py --data-dir .\prepared_data --benchmark-dir .\rnn_outputs --output-dir .\phase2_outputs --evaluate-test
```

## Output Files

- [phase2_outputs/validation_metrics.csv](phase2_outputs/validation_metrics.csv)
- [phase2_outputs/test_metrics.csv](phase2_outputs/test_metrics.csv)
- [phase2_outputs/validation_predictions.csv](phase2_outputs/validation_predictions.csv)
- [phase2_outputs/test_predictions.csv](phase2_outputs/test_predictions.csv)
- [phase2_outputs/validation_benchmark_comparison.csv](phase2_outputs/validation_benchmark_comparison.csv)
- [phase2_outputs/test_benchmark_comparison.csv](phase2_outputs/test_benchmark_comparison.csv)
- [phase2_outputs/training_history.csv](phase2_outputs/training_history.csv)
- [phase2_outputs/stgcn_gru_best_model.pt](phase2_outputs/stgcn_gru_best_model.pt)

## Validation Benchmark Comparison

Overall validation performance:

- Seasonal naive: MAE = 0.462, RMSE = 0.709
- XGBoost: MAE = 0.329, RMSE = 0.472
- GRU: MAE = 0.255, RMSE = 0.363
- LSTM: MAE = 0.311, RMSE = 0.450
- Spatio-temporal graph GRU: MAE = 0.267, RMSE = 0.428

Interpretation:

- The Phase 2 graph model improves clearly over seasonal naive and XGBoost.
- It does not beat the Phase 1 GRU overall on validation.
- It performs especially well at Haridwar and Prayagraj on validation.

Selected validation station results for the graph model:

- Haridwar: MAE = 0.077, RMSE = 0.103
- Kannauj: MAE = 0.549, RMSE = 0.783
- Kanpur: MAE = 0.255, RMSE = 0.352
- Prayagraj: MAE = 0.137, RMSE = 0.171
- Varanasi: MAE = 0.316, RMSE = 0.373

## Test Benchmark Comparison

Overall test performance:

- Seasonal naive: MAE = 0.164, RMSE = 0.222
- GRU: MAE = 0.261, RMSE = 0.324
- Spatio-temporal graph GRU: MAE = 0.266, RMSE = 0.356
- LSTM: MAE = 0.320, RMSE = 0.409
- XGBoost: MAE = 0.335, RMSE = 0.421

Interpretation:

- Seasonal naive is still the strongest held-out test model.
- The graph model is competitive, but slightly worse than the plain GRU overall on test.
- The graph model improves over XGBoost and LSTM on test.
- It is nearly tied with GRU on Kanpur and is better than GRU on some station-specific cases, but not enough to win overall.

## Current Conclusion

Phase 2 is now implemented, but the first graph version does not yet outperform the best Phase 1 learned model overall.

Current ranking:

### On validation

1. GRU
2. Spatio-temporal graph GRU
3. LSTM
4. XGBoost
5. Seasonal naive

### On test

1. Seasonal naive
2. GRU
3. Spatio-temporal graph GRU
4. LSTM
5. XGBoost

## What This Means

The graph idea is not wrong, but it needs refinement.

Possible reasons the first graph version did not win:

1. Only 5 nodes are available.
2. The dataset is still small for a more expressive graph model.
3. Monthly data is coarse, so upstream transport may already be captured by seasonality and simple temporal structure.
4. The hand-crafted adjacency may need tuning.

## Recommended Next Steps

1. Tune the graph adjacency weights.
2. Add rainfall and flow features if available.
3. Add graph-model station-wise plots.
4. Keep GRU as the main learned benchmark until the graph model beats it consistently.