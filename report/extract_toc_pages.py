#!/usr/bin/env python3
"""Extract the page number of each TOC heading from the rendered report PDF.

Prints a JSON map {heading_text: page_number}.  We take the LAST page on which
each heading string appears (the body occurrence, since the TOC lists them
earlier without page numbers).
"""
import json
import subprocess
import sys

HEADINGS = [
    "LỜI CẢM ƠN", "TÓM TẮT",
    "CHƯƠNG 1. GIỚI THIỆU",
    "1.1. Đặt vấn đề", "1.2. Mục tiêu và phạm vi", "1.3. Đóng góp của đồ án",
    "1.4. Bố cục đồ án",
    "CHƯƠNG 2. CƠ SỞ LÝ THUYẾT",
    "2.1. Hệ thống tên miền DNS", "2.2. Botnet và hạ tầng điều khiển C&C",
    "2.3. Thuật toán sinh tên miền (DGA)", "2.4. Các hướng phát hiện DGA",
    "2.5. Học sâu cho dữ liệu chuỗi ký tự",
    "CHƯƠNG 3. CÁC NGHIÊN CỨU LIÊN QUAN",
    "CHƯƠNG 4. PHƯƠNG PHÁP ĐỀ XUẤT",
    "4.1. Tổng quan hệ thống", "4.2. Xây dựng tập dữ liệu",
    "4.3. Tiền xử lý và biểu diễn ký tự", "4.4. Kiến trúc mô hình",
    "4.5. Huấn luyện",
    "CHƯƠNG 5. THỰC NGHIỆM VÀ ĐÁNH GIÁ",
    "5.1. Môi trường và cấu hình", "5.2. Độ đo đánh giá",
    "5.3. Kết quả bài toán phát hiện", "5.4. Kết quả bài toán phân loại họ",
    "5.5. Phân tích theo từng họ", "5.6. Thảo luận và phân tích lỗi",
    "CHƯƠNG 6. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN",
    "6.1. Kết luận", "6.2. Hướng phát triển",
    "TÀI LIỆU THAM KHẢO",
]


def main() -> None:
    pdf = sys.argv[1]
    n = int(subprocess.run(["pdfinfo", pdf], capture_output=True, text=True)
            .stdout.split("Pages:")[1].split()[0])
    pages = []
    for i in range(1, n + 1):
        txt = subprocess.run(
            ["pdftotext", "-f", str(i), "-l", str(i), pdf, "-"],
            capture_output=True, text=True,
        ).stdout
        # collapse whitespace so multi-space justified text still matches
        pages.append(" ".join(txt.split()))

    # Identify the TOC page(s) (they contain "MỤC LỤC") and exclude them, so a
    # heading that appears both in the TOC and the body maps to the body page.
    toc_pages = {i for i, t in enumerate(pages, start=1) if "MỤC LỤC" in t}

    result = {}
    for h in HEADINGS:
        key = " ".join(h.split())
        last = None
        for idx, page_txt in enumerate(pages, start=1):
            if idx in toc_pages:
                continue
            if key in page_txt:
                last = idx
        if last is not None:
            result[h] = last
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
