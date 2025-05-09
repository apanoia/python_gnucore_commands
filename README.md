# Python GNU Core Commands

This project implements Python versions of GNU coreutils commands.

## Currently Implemented Commands

- `stat`: Get file and filesystem status
- `install`: Copy files and set attributes

## Usage

You can use the commands directly from the sources directory:

```bash
./sources/stat.py [options] file...
./sources/install.py [options] source... destination
```

Or use the symlinks in the bin directory:

```bash
./bin/stat [options] file...
./bin/install [options] source... destination
```

Add the bin directory to your PATH for easier access:

```bash
export PATH="/path/to/python_gnucore_commands/bin:$PATH"
```

## Documentation

See the docs directory for detailed information about each command's implementation.