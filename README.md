# Python GNU Core Commands

A Python implementation of GNU coreutils commands designed to provide GNU-compatible `stat` and `install` commands on non-GNU Unix systems.

## Overview

This project addresses the compatibility gap between GNU and non-GNU Unix systems (such as z/OS USS, AIX, Solaris, and others) by providing Python-based implementations of essential GNU coreutils commands. The implementations are designed to match GNU behavior and output format exactly, enabling scripts and tools that depend on GNU-specific features to work seamlessly on any Unix system with Python support.

### Target Use Cases

- **z/OS USS environments** where GNU coreutils are not available
- **Legacy Unix systems** (AIX, Solaris, HP-UX) with limited GNU tool support
- **Cross-platform development** requiring consistent command behavior
- **Container environments** where minimal GNU tooling is desired
- **Educational purposes** for understanding GNU coreutils implementation

## Features

- **GNU Compatibility**: Output matches native GNU coreutils commands exactly
- **Universal Unix Support**: Pure Python implementations work on any Unix system with Python 3.6+
- **No Dependencies**: Uses only Python standard library - no external packages required
- **Comprehensive Testing**: Automated comparison scripts validate behavior against GNU commands
- **Format Support**: Full support for GNU format directives and command-line options
- **Error Handling**: Proper error codes and messages matching GNU behavior
- **Drop-in Replacement**: Can be used as direct replacements for missing GNU tools

## Currently Implemented Commands

### `stat` - Get file and filesystem status
- Full format directive support (`%n`, `%s`, `%f`, `%F`, `%t`, `%T`, `%a`, `%A`, `%u`, `%U`, `%g`, `%G`, `%x`, `%X`, `%y`, `%Y`, `%z`, `%Z`, `%w`, `%W`, `%o`, `%d`, `%i`, `%h`, `%b`, `%B`)
- Filesystem information with `-f` option
- Custom format strings with `-c` option
- Terse output with `-t` option
- Dereference support with `-L` option

### `install` - Copy files and set attributes
- File and directory copying with attribute preservation
- Permission mode setting (octal and symbolic notation)
- Owner and group setting
- Directory creation with `-d` option
- Backup file creation with `-b` option
- Comparison and conditional copying with `-C` option
- Strip binary support with `-s` option
- Target directory support with `-t` option

## Installation

Clone the repository:

```bash
git clone https://github.com/yourusername/python_gnucore_commands.git
cd python_gnucore_commands
```

No additional dependencies required - uses only Python standard library.

## Usage

### Direct Execution

Run commands directly from the sources directory:

```bash
./sources/stat.py [options] file...
./sources/install.py [options] source... destination
```

### Using Symlinks

Use the convenient symlinks in the bin directory:

```bash
./bin/stat [options] file...
./bin/install [options] source... destination
```

### Adding to PATH

For system-wide access, add the bin directory to your PATH:

```bash
export PATH="/path/to/python_gnucore_commands/bin:$PATH"
```

Then use commands directly:

```bash
stat myfile.txt
install -m 755 script.sh /usr/local/bin/
```

## Examples

### Animated Demonstrations

#### stat command demonstration
![stat demo](stat-demo.svg)

#### install command demonstration
![install demo](install-demo.svg)

### stat command

```bash
# Basic file information (matches GNU stat exactly)
./bin/stat myfile.txt

# Custom format output with GNU format specifiers
./bin/stat -c "%n: %s bytes, %F" myfile.txt

# Filesystem information (works on non-GNU systems)
./bin/stat -f /home

# Terse output for scripting
./bin/stat -t myfile.txt

# Multiple files with dereference
./bin/stat -L file1.txt symlink.txt file2.txt
```

### install command

```bash
# Copy file with permissions (GNU-compatible mode setting)
./bin/install -m 644 source.txt /tmp/destination.txt

# Install executable with proper permissions
./bin/install -m 755 script.sh /usr/local/bin/

# Create directory structure (works where GNU install isn't available)
./bin/install -d -m 755 /path/to/new/directory

# Copy with backup (GNU backup behavior)
./bin/install -b source.txt existing.txt

# Install with ownership (where supported)
./bin/install -o user -g group -m 644 config.conf /etc/
```

### Non-GNU Unix System Usage

```bash
# On z/OS USS - provide GNU functionality
export PATH="/path/to/python_gnucore_commands/bin:$PATH"
stat /u/userid/myfile  # Now works with GNU format specifiers

# On AIX - consistent behavior with GNU
./bin/stat -c "%a %n" /tmp/*  # Works identically to GNU stat

# On Solaris - GNU-compatible install
./bin/install -m 755 -t /usr/local/bin/ myscript.sh
```

## Testing

The project includes comprehensive testing scripts that compare output with native GNU coreutils:

### Test stat implementation
```bash
./sources/compare-stat.sh testfile.txt
```

### Test install implementation
```bash
./sources/compare-install.sh -m 755 source.txt destination.txt
```

These scripts automatically compare the output and behavior of the Python implementations against the native GNU commands, highlighting any differences.

## Requirements

- Python 3.6 or higher
- Unix-like system (Linux, macOS, WSL) for full compatibility testing
- GNU coreutils (for testing comparisons)

## Project Structure

```
python_gnucore_commands/
├── bin/                    # Symlinks to implementations
│   ├── stat -> ../sources/stat.py
│   └── install -> ../sources/install.py
├── sources/                # Source implementations
│   ├── stat.py            # stat command implementation
│   ├── install.py         # install command implementation
│   ├── compare-stat.sh    # Testing script for stat
│   ├── compare-install.sh # Testing script for install
│   └── test_install/      # Test files and directories
├── docs/                  # Detailed documentation
│   ├── stat-python-implementation.md
│   └── install-python-implementation.md
└── README.md              # This file
```

## Contributing

Contributions are welcome! When adding new commands or features:

1. Implement the command in the `sources/` directory
2. Create a symlink in the `bin/` directory
3. Add comprehensive testing via a comparison script
4. Document the implementation in the `docs/` directory
5. Update this README with the new command information

## License

This project is intended for educational and compatibility purposes. Please ensure compliance with your local software licensing requirements.

## Compatibility Notes

- Output formatting matches GNU coreutils exactly, including spacing and timestamps
- Error codes and messages follow GNU conventions
- Some advanced features may require specific Python versions or system capabilities
- Testing scripts assume GNU coreutils are installed for comparison

## Documentation

Detailed implementation documentation is available in the `docs/` directory:
- [stat.py implementation details](docs/stat-python-implementation.md)
- [install.py implementation details](docs/install-python-implementation.md)