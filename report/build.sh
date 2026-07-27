#!/usr/bin/env bash
# Two-pass build of the report so the (static) Table of Contents shows real
# page numbers.  Pass 1 renders without page numbers, we read the page of each
# heading from the PDF, then pass 2 rebuilds the TOC with those numbers.
#
# Requires: node (+ the `docx` npm package), python3, and LibreOffice
# (`soffice` or `libreoffice`) + poppler-utils (pdfinfo/pdftotext) on PATH.
set -euo pipefail
cd "$(dirname "$0")"

SOFFICE="${SOFFICE:-$(command -v soffice || command -v libreoffice || true)}"
render() {
  if [ -n "$SOFFICE" ]; then
    "$SOFFICE" --headless --convert-to pdf BaoCao_DGA.docx >/dev/null 2>&1
  else
    echo "!! LibreOffice not found; skipping PDF render (TOC page numbers need it)"
  fi
}

echo "==> Pass 1: build + render"
unset TOC_PAGES
node build_report.js
render

if [ -f BaoCao_DGA.pdf ]; then
  echo "==> Extracting heading pages"
  TOC_PAGES=$(python3 extract_toc_pages.py BaoCao_DGA.pdf)
  echo "$TOC_PAGES"
  echo "==> Pass 2: rebuild with page numbers"
  export TOC_PAGES
  node build_report.js
  render
fi
echo "==> Done: BaoCao_DGA.docx${SOFFICE:+ / BaoCao_DGA.pdf}"
