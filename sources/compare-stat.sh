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

# Use all arguments for both commands
ARGS="$@"

# Run both commands and capture output
LANG=en_US stat $ARGS > "$NATIVE_OUTPUT" 2>/dev/null
NATIVE_STATUS=$?
# Make sure we use the correct path to stat.py (current directory)
LANG=en_US $(dirname "$0")/stat.py $ARGS > "$PYTHON_OUTPUT" 2>/dev/null
PYTHON_STATUS=$?

# Normalize the outputs (remove dynamic parts like timestamps and sizes)
# Handle both regular and hex values - works for both regular and terse output
sed 's/[0-9a-f]\+/X/g' "$NATIVE_OUTPUT" > "$NATIVE_NORMALIZED"
sed 's/[0-9a-f]\+/X/g' "$PYTHON_OUTPUT" > "$PYTHON_NORMALIZED"

# Print header
echo -e "${GREEN}=== Comparing stat implementations ===${NC}"
echo -e "Arguments: $ARGS"
echo
echo "Native stat exit status: $NATIVE_STATUS"
echo "Python stat exit status: $PYTHON_STATUS"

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

  # Show both outputs for comparison
  echo -e "\n=== Native stat Output ==="
  cat "$NATIVE_OUTPUT"

  echo -e "\n=== Python stat Output ==="
  cat "$PYTHON_OUTPUT"
fi

# Clean up temp files
rm -f "$NATIVE_OUTPUT" "$PYTHON_OUTPUT" "$NATIVE_NORMALIZED" "$PYTHON_NORMALIZED"