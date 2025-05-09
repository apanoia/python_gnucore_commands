#!/bin/bash

# Simple script to compare native stat and our Python implementation
# Usage: ./compare-stat.sh <file_path>

if [ $# -lt 1 ]; then
  echo "Usage: $0 <file_path>"
  exit 1
fi

TARGET="$1"

echo "=== Native stat command ==="
LANG=en_US stat "$TARGET"

echo -e "\n=== Python stat implementation ==="
LANG=en_US ./stat.py "$TARGET"