# Phase 1 Notes: Pollution Forecasting Baseline

## Goal

Build a first forecasting pipeline for river pollution using the station CSV files.

Current forecasting target:

- Next-month BOD (`target_bod_t_plus_1`)

## Why One Global Model Instead of One Model Per Station

We are using one global model across all stations because:

- Each individual station has limited monthly data.
- All stations share common river-seasonality patterns.
- A shared model can learn general relationships such as:
  - higher temperature often relates to lower DO
  - recent BOD history helps predict next-month BOD
  - annual seasonality matters strongly
- The `station` column lets the model still learn station-specific behavior.

This is better as a first forecasting setup than training a separate model per station.

## Dataset Preparation

Script:

- [prepare_phase1_data.py](prepare_phase1_data.py)

What it does:

1. Merges all station CSV files.
2. Sorts the data by `station` and `timestamp`.
3. Adds time features:
   - `year`
   - `month`
   - `month_sin`
   - `month_cos`
4. Adds lag features per station for:
   - `DO`
   - `BOD`
   - `pH`
   - `temp`
5. Creates a forecasting target.
6. Splits the data by time.

Current lag set:

- `1, 2, 3, 6, 12` months

## Split Strategy

We are not using random train-test split.

Current split:

- Train: up to 2021
- Validation: 2022
- Test: 2023 onward

Why time-based split is required:

- This is a forecasting problem.
- The model should only learn from past data when predicting the future.
- Random splitting would leak future information into training.

## Baselines and First ML Model

Current approach:

1. Seasonal naive baseline
2. XGBoost regressor

### Seasonal Naive Baseline

Idea:

- Predict the target month using the same month from the previous year.

Why it is useful:

- River pollution is strongly seasonal.
- This gives a serious baseline for monthly forecasting.

### XGBoost

Why XGBoost was chosen first:

- Works well on tabular lag-feature data.
- Strong choice for small-to-medium datasets.
- Easier to train and interpret than GRU/LSTM.
- Good benchmark before deep learning.

## Training Script

Script:

- [train_phase1_baselines.py](train_phase1_baselines.py)

What it does:

1. Loads train, validation, and test splits.
2. Computes seasonal naive predictions.
3. Trains one global XGBoost model.
4. Evaluates both models overall and station-wise.
5. Writes metrics and prediction files.

## Generated Data Files

Prepared data:

- [prepared_data/merged_all_stations.csv](prepared_data/merged_all_stations.csv)
- [prepared_data/model_dataset.csv](prepared_data/model_dataset.csv)
- [prepared_data/train.csv](prepared_data/train.csv)
- [prepared_data/validation.csv](prepared_data/validation.csv)
- [prepared_data/test.csv](prepared_data/test.csv)

Model outputs:

- [model_outputs/validation_metrics.csv](model_outputs/validation_metrics.csv)
- [model_outputs/validation_predictions.csv](model_outputs/validation_predictions.csv)
- [model_outputs/xgboost_feature_importance.csv](model_outputs/xgboost_feature_importance.csv)
- [model_outputs/xgboost_feature_importance.png](model_outputs/xgboost_feature_importance.png)
- [model_outputs/validation_plots](model_outputs/validation_plots)

## Commands Used

Prepare the data:

```bash
python .\prepare_phase1_data.py --data-dir . --output-dir .\prepared_data --drop-missing-lags
```

Train and evaluate on validation:

```bash
python .\train_phase1_baselines.py --data-dir .\prepared_data --output-dir .\model_outputs
```

Evaluate test as well:

```bash
python .\train_phase1_baselines.py --data-dir .\prepared_data --output-dir .\model_outputs --evaluate-test
```

## Current Validation Results

Overall:

- Seasonal naive: MAE = 0.462, RMSE = 0.709
- XGBoost: MAE = 0.329, RMSE = 0.472

Per station:

- Haridwar:
  - Seasonal naive: MAE = 0.183, RMSE = 0.212
  - XGBoost: MAE = 0.202, RMSE = 0.244
- Kannauj:
  - Seasonal naive: MAE = 1.025, RMSE = 1.351
  - XGBoost: MAE = 0.651, RMSE = 0.808
- Kanpur:
  - Seasonal naive: MAE = 0.450, RMSE = 0.608
  - XGBoost: MAE = 0.349, RMSE = 0.480
- Prayagraj:
  - Seasonal naive: MAE = 0.333, RMSE = 0.367
  - XGBoost: MAE = 0.175, RMSE = 0.222
- Varanasi:
  - Seasonal naive: MAE = 0.317, RMSE = 0.370
  - XGBoost: MAE = 0.267, RMSE = 0.350

Interpretation:

- XGBoost is better overall than the seasonal baseline.
- Haridwar is stable enough that the seasonal baseline is slightly better there.
- XGBoost gives clear gains at Kannauj, Kanpur, Prayagraj, and Varanasi.

## Interpretability Outputs

We added two types of interpretability outputs:

1. XGBoost feature importance
2. Station-wise validation forecast plots

### Feature Importance

Files:

- [model_outputs/xgboost_feature_importance.csv](model_outputs/xgboost_feature_importance.csv)
- [model_outputs/xgboost_feature_importance.png](model_outputs/xgboost_feature_importance.png)

Top features from the current model:

- `BOD_lag_1`
- `BOD_lag_12`
- `station_Haridwar`
- `month`
- `temp_lag_3`
- `station_Kanpur`

Interpretation:

- The model relies most on recent BOD history.
- Annual seasonality is important through `BOD_lag_12` and month-based features.
- Station identity matters, which means the single global model is learning station-specific differences.
- Temperature history also contributes to the forecast.

### Station-wise Validation Plots

Directory:

- [model_outputs/validation_plots](model_outputs/validation_plots)

These plots compare, for each station:

- actual target values
- seasonal naive predictions
- XGBoost predictions

Purpose:

- visually inspect where XGBoost improves over the seasonal baseline
- detect stations where seasonality alone is already strong
- identify months where the model misses spikes or transitions

## What This Means

At this point we have:

1. A valid forecasting dataset.
2. A correct time-based train/validation/test split.
3. A serious seasonal baseline.
4. A stronger ML benchmark with XGBoost.

This is now a proper Phase 1 baseline for later comparison with:

- GRU
- LSTM
- other advanced temporal models

## GRU and LSTM Pipeline

Script:

- [train_phase1_rnn.py](train_phase1_rnn.py)

What it does:

1. Loads the merged station history from [prepared_data/merged_all_stations.csv](prepared_data/merged_all_stations.csv).
2. Uses the same prepared train, validation, and test splits already created for the baseline benchmark.
3. Builds 12-month input sequences ending at month `t` and predicts next-month BOD.
4. Trains one global GRU model and one global LSTM model.
5. Uses station embeddings so the deep model can learn station-specific behavior inside a shared model.
6. Writes validation and test metrics plus prediction files.
7. Writes comparison files against the seasonal naive and XGBoost benchmarks.

Command used:

```bash
python .\train_phase1_rnn.py --data-dir .\prepared_data --benchmark-dir .\model_outputs --output-dir .\rnn_outputs --evaluate-test
```

Generated outputs:

- [rnn_outputs/validation_metrics.csv](rnn_outputs/validation_metrics.csv)
- [rnn_outputs/test_metrics.csv](rnn_outputs/test_metrics.csv)
- [rnn_outputs/validation_benchmark_comparison.csv](rnn_outputs/validation_benchmark_comparison.csv)
- [rnn_outputs/test_benchmark_comparison.csv](rnn_outputs/test_benchmark_comparison.csv)
- [rnn_outputs/gru](rnn_outputs/gru)
- [rnn_outputs/lstm](rnn_outputs/lstm)

Per-model files include:

- best model checkpoint
- training history
- validation predictions
- test predictions

## GRU/LSTM Results

### Validation Result

Overall validation performance:

- Seasonal naive: MAE = 0.462, RMSE = 0.709
- XGBoost: MAE = 0.329, RMSE = 0.472
- GRU: MAE = 0.255, RMSE = 0.363
- LSTM: MAE = 0.311, RMSE = 0.450

Validation interpretation:

- GRU is the strongest validation model.
- LSTM improves over seasonal naive and is competitive with XGBoost.
- GRU beats XGBoost overall on validation.

### Held-out Test Result

Overall test performance:

- Seasonal naive: MAE = 0.164, RMSE = 0.222
- XGBoost: MAE = 0.335, RMSE = 0.421
- GRU: MAE = 0.261, RMSE = 0.324
- LSTM: MAE = 0.320, RMSE = 0.409

Test interpretation:

- Seasonal naive is the best model on the 2023 held-out test split.
- GRU is the second-best model on test.
- LSTM is slightly better than XGBoost on test overall.
- XGBoost does not generalize as well as it did on validation.

Likely reason:

- The 2023 series is highly seasonal and smoother than 2022 for several stations.
- In that setting, repeating the previous year's month is especially strong.
- The synthetic nature of later-year data may also favor the seasonal baseline.

## Current Modeling Takeaway

At this point:

1. Seasonal naive is still the strongest held-out benchmark.
2. GRU is the strongest learned model.
3. GRU is a better next deep-learning baseline than LSTM for this dataset.
4. Any future advanced model should be compared against seasonal naive first, then GRU.

## Recommended Next Steps

1. Run the test split once to get final benchmark numbers.
2. Review station-wise validation plots for failure cases.
3. Run feature-importance interpretation before changing the feature set.
4. Use GRU as the main deep-learning baseline for the next experiments.
5. Only then move to more advanced temporal or spatio-temporal models.