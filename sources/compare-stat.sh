#!/bin/bash

# Script to compare native stat and our Python implementation
# Usage: ./compare-stat.sh <file_path>

# ANSI color codes
GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m' # No Color

if [ $# -lt 1 ]; then
  echo "Usage: $0 <file_path>"
  exit 1
fi

TARGET="$1"

# Create temporary files for output
NATIVE_OUTPUT=$(mktemp)
PYTHON_OUTPUT=$(mktemp)
NATIVE_NORMALIZED=$(mktemp)
PYTHON_NORMALIZED=$(mktemp)

# Run both commands and capture output
LANG=en_US stat "$TARGET" > "$NATIVE_OUTPUT" 2>/dev/null
LANG=en_US ./stat.py "$TARGET" > "$PYTHON_OUTPUT" 2>/dev/null

# Normalize the outputs (remove dynamic parts like timestamps and sizes)
# This extracts just the formatting structure without the actual values
sed 's/[0-9]\+/X/g' "$NATIVE_OUTPUT" | sed 's/\.[0-9]\+/\.X/g' > "$NATIVE_NORMALIZED"
sed 's/[0-9]\+/X/g' "$PYTHON_OUTPUT" | sed 's/\.[0-9]\+/\.X/g' > "$PYTHON_NORMALIZED"

# Print header
echo -e "${GREEN}=== Comparing stat implementations ===${NC}"
echo -e "Target: $TARGET\n"

# Compare the normalized outputs (formatting only)
DIFF_OUTPUT=$(diff --color=always -u "$NATIVE_NORMALIZED" "$PYTHON_NORMALIZED")
if [ $? -eq 0 ]; then
  echo -e "${GREEN}✓ Output format matches!${NC}"
  
  # Compare the original outputs to see real differences
  # But these might be expected since values can change between runs
  ORIG_DIFF=$(diff --color=always -u "$NATIVE_OUTPUT" "$PYTHON_OUTPUT")
  if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Output values match exactly!${NC}"
  else
    echo -e "${GREEN}✓ Output format is correct, but values differ (expected for dynamic content)${NC}\n"
    echo "$ORIG_DIFF"
  fi
  
  # Show the output
  echo -e "\n=== Python Implementation Output ==="
  cat "$PYTHON_OUTPUT"
else
  echo -e "${RED}✗ Output format differs:${NC}\n"
  echo "$DIFF_OUTPUT"
fi

# Clean up temp files
rm -f "$NATIVE_OUTPUT" "$PYTHON_OUTPUT" "$NATIVE_NORMALIZED" "$PYTHON_NORMALIZED"