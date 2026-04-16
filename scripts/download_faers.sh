#!/bin/bash
# Download FAERS quarterly ASCII data files
# 2023 Q1-Q4 + 2024 Q1-Q4 = 8 quarters
set -e
cd /Users/gushizhi/algo-discovery/data

URLS=(
  "https://fis.fda.gov/content/Exports/faers_ascii_2023q1.zip"
  "https://fis.fda.gov/content/Exports/faers_ascii_2023q2.zip"
  "https://fis.fda.gov/content/Exports/faers_ascii_2023Q3.zip"
  "https://fis.fda.gov/content/Exports/faers_ascii_2023Q4.zip"
  "https://fis.fda.gov/content/Exports/faers_ascii_2024q1.zip"
  "https://fis.fda.gov/content/Exports/faers_ascii_2024q2.zip"
  "https://fis.fda.gov/content/Exports/faers_ascii_2024q3.zip"
  "https://fis.fda.gov/content/Exports/faers_ascii_2024Q4.zip"
)

for url in "${URLS[@]}"; do
  fname=$(basename "$url")
  if [ -f "$fname" ]; then
    echo "SKIP (exists): $fname"
  else
    echo "Downloading: $fname ..."
    curl -L -o "$fname" "$url" 2>/dev/null && echo "  OK: $(du -h $fname | cut -f1)" || echo "  FAILED: $fname"
  fi
done

echo ""
echo "=== All downloads complete ==="
ls -lh *.zip 2>/dev/null || echo "No zip files found"
