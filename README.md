# Phát hiện và phân loại tên miền DGA bằng học sâu

> Đồ án tốt nghiệp — *Nghiên cứu phát hiện và phân loại tên miền DGA sử dụng học sâu*

Dự án xây dựng một hệ thống **học sâu (deep learning)** hoàn chỉnh để:

1. **Phát hiện (detection)** — phân biệt tên miền lành tính (benign) với tên miền do
   **thuật toán sinh tên miền (Domain Generation Algorithm - DGA)** tạo ra (bài toán nhị phân).
2. **Phân loại (classification)** — xác định tên miền DGA thuộc **họ mã độc (family)** nào
   (bài toán đa lớp, 15 họ + benign).

Toàn bộ pipeline chạy được trên CPU, tái lập được (deterministic) và không phụ thuộc GPU.

---

## 1. DGA là gì?

Nhiều dòng mã độc/botnet không "nhúng cứng" địa chỉ máy chủ điều khiển (C&C) mà dùng một
**thuật toán sinh tên miền** để tạo ra hàng trăm/nghìn tên miền giả mỗi ngày. Máy nạn nhân
lần lượt truy vấn các tên miền này cho tới khi tìm được máy chủ mà kẻ tấn công đã đăng ký.
Cách làm này giúp mã độc kháng lại việc chặn theo danh sách đen (blacklist) và takedown.

Tên miền DGA thường "trông ngẫu nhiên" (`kwtoestnessbiophysicalohax`, `1q2w3e4r5t6y`) hoặc
được ghép từ từ điển (`smichbrief`, `knivedawfullerdivinely`). Việc phát hiện dựa trên đặc
trưng ký tự là bài toán rất phù hợp cho học sâu ở mức ký tự (character-level).

## 2. Cấu trúc dự án

```
dga_dl/
├── data/
│   ├── dga_families.py   # 15 bộ sinh DGA (clean-room reimplementation)
│   ├── wordlists.py      # từ điển tiếng Anh dùng cho các họ dictionary-based
│   ├── wordlist.txt      # 4.000 từ (public domain)
│   ├── benign.py         # tải & trích xuất SLD của tên miền lành tính
│   └── build_dataset.py  # ghép dữ liệu, chia train/val/test (stratified)
├── features.py           # từ vựng ký tự + mã hoá chuỗi
├── datasets.py           # PyTorch Dataset
├── models/
│   ├── cnn.py            # CharCNN (n-gram tích chập song song)
│   ├── lstm.py           # BiLSTM
│   ├── cnn_lstm.py       # CNN-BiLSTM hybrid
│   └── registry.py
├── train.py              # huấn luyện (binary | multiclass)
├── evaluate.py           # đánh giá + confusion matrix + ROC
├── predict.py            # suy luận trên tên miền bất kỳ
└── baseline.py           # baseline ML cổ điển (Random Forest + đặc trưng thủ công)
scripts/                  # prepare_data.sh, run_all.sh
tests/                    # pytest (offline)
```

## 3. Cài đặt

```bash
pip install -r requirements.txt        # hoặc: pip install -e .
```

## 4. Chạy toàn bộ pipeline

```bash
bash scripts/run_all.sh                # build data + train + eval cho cả 2 bài toán
```

Hoặc chạy từng bước:

```bash
# 1) Chuẩn bị dữ liệu (tải danh sách benign 1 lần rồi cache lại)
python -m dga_dl.data.build_dataset --benign 25000 --per-family 2000

# 2) Huấn luyện mô hình phát hiện (nhị phân)
python -m dga_dl.train --task binary --model cnn --epochs 15 --out-dir runs/binary_cnn

# 3) Đánh giá
python -m dga_dl.evaluate --checkpoint runs/binary_cnn/model.pt

# 4) Phân loại họ DGA (đa lớp)
python -m dga_dl.train --task multiclass --model cnn_lstm --epochs 20 \
    --out-dir runs/multiclass_cnn_lstm

# 5) Suy luận thử
python -m dga_dl.predict --checkpoint runs/binary_cnn/model.pt \
    google.com paypal.com kwtoestnessbiophysicalohax.com
```

## 5. Dữ liệu

| Nhãn | Nguồn | Số lượng (mặc định) |
|------|-------|---------------------|
| Benign | Top-100k domains (`zer0h/top-1000000-domains`) → lấy SLD | 25.000 |
| DGA | 15 họ, mỗi họ 2.000 nhãn sinh từ `dga_families.py` | 30.000 |

**15 họ DGA:** banjori, chinad, corebot, dircrypt, gozi, matsnu, murofet, necurs,
proslikefan, qakbot, ramdo, ranbyus, simda, suppobox, tinba — gồm cả họ *arithmetic*
(trông ngẫu nhiên) lẫn *dictionary-based* (ghép từ, khó phát hiện hơn).

> Tất cả tên miền DGA đều được **tự sinh trong máy** phục vụ mục đích nghiên cứu phòng thủ.
> Các thuật toán được viết lại sạch (clean-room) dựa trên phân tích công khai của Johannes
> Bader (github.com/baderj/domain_generation_algorithms) và các báo cáo mã độc liên quan.

## 6. Mô hình

- **CharCNN** — nhúng ký tự → nhiều tích chập 1-D (kernel 2/3/4/5) như bộ dò n-gram →
  global max-pool → FC.
- **BiLSTM** — nhúng ký tự → LSTM hai chiều → mean-pool → FC.
- **CNN-BiLSTM** — CNN trích đặc trưng cục bộ → BiLSTM mô hình hoá phụ thuộc dài.

Tất cả dùng `CrossEntropyLoss` (có class weight cho bài toán đa lớp), tối ưu Adam,
early-stopping theo val-loss.

## 7. Kiểm thử

```bash
python -m pytest        # chạy offline, không cần mạng
```

## 8. Báo cáo

Báo cáo tốt nghiệp chi tiết (tiếng Việt) nằm trong thư mục [`report/`](report/).

## 9. Giấy phép

Mã nguồn phát hành theo giấy phép MIT (xem `LICENSE`). Danh sách từ vựng lấy từ
`dwyl/english-words` (public domain).
