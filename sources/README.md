# Python Implementations of GNU Coreutils Commands

This repository contains Python implementations of several GNU coreutils commands, designed to be fully compatible with the original C implementations.

## Available Commands

### 1. `stat.py` - Display file or file system status

A complete implementation of the GNU coreutils `stat` command that displays file and filesystem information. It supports all the major features of the original command, including:

- File statistics (size, permissions, ownership)
- Filesystem statistics
- Custom format strings
- Timestamp display with nanosecond precision

Usage:
```bash
./stat.py [OPTIONS] FILE...
```

### 2. `install.py` - Copy files and set attributes

A full implementation of the GNU coreutils `install` command that copies files and sets their attributes. Features include:

- File copying with specific permissions
- Directory creation
- Ownership and group control
- Timestamp preservation
- Comparing files before copying
- Backup creation

Usage:
```bash
./install.py [OPTIONS] SOURCE... DESTINATION
```

## Testing

Each command implementation includes a comparison script that validates its behavior against the original GNU command:

- `compare-stat.sh` - Tests the `stat.py` implementation
- `compare-install.sh` - Tests the `install.py` implementation

These scripts compare the output, exit status, and resulting files to ensure full compatibility with the original commands.

## Implementation Notes

These implementations aim to be as close as possible to the original GNU coreutils commands, while leveraging Python's cross-platform capabilities. Some platform-specific features may require additional permissions or may not be available on all systems.

All commands support the same command-line arguments and produce the same output format as their GNU counterparts.