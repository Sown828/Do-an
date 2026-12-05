# Kết quả thực nghiệm

## Bài toán phát hiện (binary)

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---|---|---|---|---|
| cnn | 0.9375 | 0.9630 | 0.9207 | 0.9414 | 0.9860 |
| lstm | 0.9327 | 0.9460 | 0.9298 | 0.9378 | 0.9840 |
| cnn_lstm | 0.9400 | 0.9615 | 0.9271 | 0.9440 | 0.9875 |
| random_forest | 0.8657 | 0.8818 | 0.8704 | 0.8761 | 0.9444 |

## Bài toán phân loại họ (multiclass)

| Model | Accuracy | Macro-P | Macro-R | Macro-F1 | Weighted-F1 |
|---|---|---|---|---|---|
| cnn | 0.6658 | 0.5795 | 0.6416 | 0.5859 | 0.6819 |
| lstm | 0.7255 | 0.6390 | 0.6910 | 0.6490 | 0.7390 |
| cnn_lstm | 0.7206 | 0.6346 | 0.6959 | 0.6418 | 0.7301 |
| random_forest | 0.7002 | 0.5593 | 0.5442 | 0.5468 | 0.6745 |
