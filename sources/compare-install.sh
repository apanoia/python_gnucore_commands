#!/bin/bash

# Script to compare native install and our Python implementation
# Usage: ./compare-install.sh <options> <sources> <destination>

# ANSI color codes
GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Create temporary directories for testing
SRC_DIR="./test_install/source"
GNU_DEST_DIR="./test_install/dest/gnu"
PY_DEST_DIR="./test_install/dest/python"

# Recreate the destination directories
rm -rf "$GNU_DEST_DIR" "$PY_DEST_DIR" 2>/dev/null
mkdir -p "$GNU_DEST_DIR" "$PY_DEST_DIR"

# Check if there are arguments
if [ $# -lt 2 ]; then
  echo "Usage: $0 <options> <sources> <destination>"
  echo "Example: $0 -m 644 test_install/source/test_file.txt test_install/dest/"
  exit 1
fi

# Determine the last argument (destination)
LAST_ARG="${@: -1}"
DEST_BASE=$(basename "$LAST_ARG")

# Create the command strings with the replaced destinations
GNU_CMD="install"
PY_CMD="./install.py"

# Handle -v flag separately to normalize the verbose output
VERBOSE=false
for arg in "$@"; do
  if [[ "$arg" == "-v" ]] || [[ "$arg" == "--verbose" ]]; then
    VERBOSE=true
  fi
done

# Build command strings for each argument except the last
for ((i=1; i<$#; i++)); do
  GNU_CMD="$GNU_CMD ${!i}"
  PY_CMD="$PY_CMD ${!i}"
done

# Add the destination paths
if [[ "$LAST_ARG" == */ ]]; then
  # If destination is a directory
  GNU_CMD="$GNU_CMD $GNU_DEST_DIR/"
  PY_CMD="$PY_CMD $PY_DEST_DIR/"
else
  # If destination is a file
  GNU_CMD="$GNU_CMD $GNU_DEST_DIR/$DEST_BASE"
  PY_CMD="$PY_CMD $PY_DEST_DIR/$DEST_BASE"
fi

# Print header
echo -e "${GREEN}=== Comparing install implementations ===${NC}"
echo -e "Original command: install $*\n"
echo -e "GNU command: $GNU_CMD"
echo -e "Python command: $PY_CMD\n"

# Run both commands and capture output and exit status
GNU_OUTPUT=$(eval "$GNU_CMD" 2>&1)
GNU_STATUS=$?

PY_OUTPUT=$(eval "$PY_CMD" 2>&1)
PY_STATUS=$?

# Compare exit statuses
if [ $GNU_STATUS -eq $PY_STATUS ]; then
  echo -e "${GREEN}✓ Exit statuses match: $GNU_STATUS${NC}"
else
  echo -e "${RED}✗ Exit statuses differ: GNU=$GNU_STATUS, Python=$PY_STATUS${NC}"
fi

# If verbose, normalize output paths for comparison
if [ "$VERBOSE" = true ]; then
  # Replace the specific paths in output to make them comparable
  GNU_OUTPUT_NORM=$(echo "$GNU_OUTPUT" | sed "s|$GNU_DEST_DIR|DEST_DIR|g")
  PY_OUTPUT_NORM=$(echo "$PY_OUTPUT" | sed "s|$PY_DEST_DIR|DEST_DIR|g")
  
  if [ "$GNU_OUTPUT_NORM" = "$PY_OUTPUT_NORM" ]; then
    echo -e "${GREEN}✓ Command outputs match after normalization${NC}"
    echo -e "GNU output: $GNU_OUTPUT"
    echo -e "Python output: $PY_OUTPUT"
  else
    echo -e "${RED}✗ Command outputs differ even after normalization:${NC}"
    echo -e "${GREEN}GNU output:${NC} $GNU_OUTPUT"
    echo -e "${RED}Python output:${NC} $PY_OUTPUT"
    
    echo -e "\nNormalized outputs:"
    echo -e "${GREEN}GNU normalized:${NC} $GNU_OUTPUT_NORM"
    echo -e "${RED}Python normalized:${NC} $PY_OUTPUT_NORM"
  fi
else
  # For non-verbose mode, compare outputs directly
  if [ "$GNU_OUTPUT" = "$PY_OUTPUT" ]; then
    if [ -n "$GNU_OUTPUT" ]; then
      echo -e "${GREEN}✓ Command outputs match:${NC}"
      echo "$GNU_OUTPUT"
    else
      echo -e "${GREEN}✓ Both commands produced no output${NC}"
    fi
  else
    echo -e "${RED}✗ Command outputs differ:${NC}"
    echo -e "${GREEN}GNU output:${NC} $GNU_OUTPUT"
    echo -e "${RED}Python output:${NC} $PY_OUTPUT"
  fi
fi

# Compare resulting files
echo -e "\n${GREEN}=== Comparing resulting files ===${NC}"

# Files only exist in GNU output
GNU_ONLY=$(find "$GNU_DEST_DIR" -type f -print | sed "s|$GNU_DEST_DIR|DEST|g" | sort)
PY_ONLY=$(find "$PY_DEST_DIR" -type f -print | sed "s|$PY_DEST_DIR|DEST|g" | sort)

# Find common files
COMMON_FILES=$(comm -12 <(echo "$GNU_ONLY") <(echo "$PY_ONLY"))

if [ -z "$COMMON_FILES" ]; then
  echo -e "${RED}✗ No common files found${NC}"
else
  # For each common file, compare permissions and content
  echo -e "${GREEN}Comparing common files:${NC}"
  ALL_FILES_MATCH=true
  while IFS= read -r file; do
    GNU_FILE="$GNU_DEST_DIR/${file#DEST}"
    PY_FILE="$PY_DEST_DIR/${file#DEST}"
    
    echo -e "\nFile: ${file#DEST}"
    
    # Compare file existence
    if [ -f "$GNU_FILE" ] && [ -f "$PY_FILE" ]; then
      echo -e "${GREEN}✓ Both files exist${NC}"
      
      # Compare permissions
      GNU_PERMS=$(stat -c "%a" "$GNU_FILE")
      PY_PERMS=$(stat -c "%a" "$PY_FILE")
      if [ "$GNU_PERMS" = "$PY_PERMS" ]; then
        echo -e "${GREEN}✓ Permissions match: $GNU_PERMS${NC}"
      else
        echo -e "${RED}✗ Permissions differ: GNU=$GNU_PERMS, Python=$PY_PERMS${NC}"
        ALL_FILES_MATCH=false
      fi
      
      # Compare content
      if diff -q "$GNU_FILE" "$PY_FILE" >/dev/null; then
        echo -e "${GREEN}✓ File contents match${NC}"
      else
        echo -e "${RED}✗ File contents differ${NC}"
        ALL_FILES_MATCH=false
      fi
    else
      if [ ! -f "$GNU_FILE" ]; then
        echo -e "${RED}✗ GNU file missing${NC}"
      fi
      if [ ! -f "$PY_FILE" ]; then
        echo -e "${RED}✗ Python file missing${NC}"
      fi
      ALL_FILES_MATCH=false
    fi
  done <<< "$COMMON_FILES"
  
  if $ALL_FILES_MATCH; then
    echo -e "\n${GREEN}✓ All files match perfectly${NC}"
  else
    echo -e "\n${RED}✗ Some differences found${NC}"
  fi
fi

# Check for files only in one implementation
GNU_ONLY_FILES=$(comm -23 <(echo "$GNU_ONLY") <(echo "$PY_ONLY"))
PY_ONLY_FILES=$(comm -13 <(echo "$GNU_ONLY") <(echo "$PY_ONLY"))

if [ -n "$GNU_ONLY_FILES" ]; then
  echo -e "\n${RED}Files only in GNU implementation:${NC}"
  echo "$GNU_ONLY_FILES"
  ALL_FILES_MATCH=false
fi

if [ -n "$PY_ONLY_FILES" ]; then
  echo -e "\n${RED}Files only in Python implementation:${NC}"
  echo "$PY_ONLY_FILES"
  ALL_FILES_MATCH=false
fi