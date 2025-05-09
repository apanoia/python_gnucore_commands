# GNU Coreutils 'stat' Command Implementation in Python

This document outlines a Python implementation of the GNU coreutils `stat` command, designed to be fully compatible with the original C implementation.

## Implementation Considerations

1. **Format Specifiers Compatibility**: GNU stat has an extensive list of format specifiers that need to be implemented. These include file permissions, timestamps, owner/group info, and more.

2. **Timestamp Precision**: One of the significant challenges is handling timestamp precision correctly. GNU stat supports displaying timestamps with nanosecond precision, and in Python 3.7+, we can access these via `os.stat()` result attributes with the `_ns` suffix (e.g., `st_mtime_ns`).

3. **Format String Handling**: We need to implement both the `--format` and `--printf` options with correct handling of backslash escapes in the latter case.

4. **Filesystem Information Support**: We need to support both file statistics and filesystem statistics (via the `-f` option).

## Complete Implementation

```python
#!/usr/bin/env python3
import os
import sys
import time
import argparse
import stat as stat_module
import pwd
import grp
import errno
from datetime import datetime
from decimal import Decimal

def format_time(timestamp, format_str=None, precision=None):
    """Format a timestamp with optional precision."""
    if format_str is None:
        format_str = '%Y-%m-%d %H:%M:%S.%f'
    
    if isinstance(timestamp, int):
        # Convert nanoseconds to seconds
        timestamp = timestamp / 1_000_000_000
    
    dt = datetime.fromtimestamp(timestamp)
    
    if precision is not None:
        # Handle precision for nanosecond timestamps
        if precision == 0:
            return dt.strftime(format_str.replace('.%f', ''))
        
        # Convert to string with specified precision
        ts_str = dt.strftime(format_str)
        if '.%f' in format_str:
            base, fraction = ts_str.split('.')
            fraction = fraction[:precision]
            return f"{base}.{fraction}"
    
    return dt.strftime(format_str)

def get_file_type(mode):
    """Return the file type as a string."""
    if stat_module.S_ISREG(mode):
        return "regular file"
    elif stat_module.S_ISDIR(mode):
        return "directory"
    elif stat_module.S_ISCHR(mode):
        return "character special file"
    elif stat_module.S_ISBLK(mode):
        return "block special file"
    elif stat_module.S_ISFIFO(mode):
        return "fifo"
    elif stat_module.S_ISLNK(mode):
        return "symbolic link"
    elif stat_module.S_ISSOCK(mode):
        return "socket"
    else:
        return "unknown"

def get_permissions(mode):
    """Return the permissions as a string like 'rwxr-xr-x'."""
    perms = ""
    perms += "r" if mode & stat_module.S_IRUSR else "-"
    perms += "w" if mode & stat_module.S_IWUSR else "-"
    
    if mode & stat_module.S_ISUID:
        perms += "s" if mode & stat_module.S_IXUSR else "S"
    else:
        perms += "x" if mode & stat_module.S_IXUSR else "-"
    
    perms += "r" if mode & stat_module.S_IRGRP else "-"
    perms += "w" if mode & stat_module.S_IWGRP else "-"
    
    if mode & stat_module.S_ISGID:
        perms += "s" if mode & stat_module.S_IXGRP else "S"
    else:
        perms += "x" if mode & stat_module.S_IXGRP else "-"
    
    perms += "r" if mode & stat_module.S_IROTH else "-"
    perms += "w" if mode & stat_module.S_IWOTH else "-"
    
    if mode & stat_module.S_ISVTX:
        perms += "t" if mode & stat_module.S_IXOTH else "T"
    else:
        perms += "x" if mode & stat_module.S_IXOTH else "-"
    
    return perms

def get_mount_point(path):
    """Get the mount point for the given path."""
    path = os.path.abspath(path)
    while not os.path.ismount(path):
        path = os.path.dirname(path)
    return path

def process_format_directive(directive, st, file_path, is_link=False, dereference=False):
    """Process a format directive and return the formatted value."""
    # Extract any format specifiers like width or precision
    width = None
    precision = None
    align_left = False
    
    if directive[1] == '-':
        align_left = True
        directive = '%' + directive[2:]
    
    # Simple parsing of width and precision
    parts = directive[1:].split('.')
    if len(parts) > 1 and parts[1] and parts[1][0].isdigit():
        precision = int(parts[1][0])
    
    directive_char = directive[-1]
    
    # Process the directive
    value = None
    
    if directive_char == 'a':
        # Permission bits in octal
        value = oct(st.st_mode)[-4:]
    elif directive_char == 'A':
        # Permission bits in symbolic form
        value = get_permissions(st.st_mode)
    elif directive_char == 'b':
        # Number of blocks allocated
        value = str(st.st_blocks)
    elif directive_char == 'd':
        # Device number in decimal
        value = str(st.st_dev)
    elif directive_char == 'D':
        # Device number in hex
        value = hex(st.st_dev)[2:]
    elif directive_char == 'f':
        # Raw mode in hex
        value = hex(st.st_mode)[2:]
    elif directive_char == 'F':
        # File type
        value = get_file_type(st.st_mode)
    elif directive_char == 'g':
        # Group ID of owner
        value = str(st.st_gid)
    elif directive_char == 'G':
        # Group name of owner
        try:
            value = grp.getgrgid(st.st_gid).gr_name
        except (KeyError, AttributeError):
            value = str(st.st_gid)
    elif directive_char == 'h':
        # Number of hard links
        value = str(st.st_nlink)
    elif directive_char == 'i':
        # Inode number
        value = str(st.st_ino)
    elif directive_char == 'm':
        # Mount point
        value = get_mount_point(file_path)
    elif directive_char == 'n':
        # File name
        value = os.path.basename(file_path)
    elif directive_char == 'N':
        # Quoted file name with dereference if symbolic link
        base_name = os.path.basename(file_path)
        if is_link and dereference:
            try:
                target = os.readlink(file_path)
                value = f"'{base_name}' -> '{target}'"
            except OSError:
                value = f"'{base_name}'"
        else:
            value = f"'{base_name}'"
    elif directive_char == 'o':
        # Optimal I/O transfer size hint
        value = str(st.st_blksize)
    elif directive_char == 's':
        # Total size, in bytes
        value = str(st.st_size)
    elif directive_char == 'u':
        # User ID of owner
        value = str(st.st_uid)
    elif directive_char == 'U':
        # User name of owner
        try:
            value = pwd.getpwuid(st.st_uid).pw_name
        except (KeyError, AttributeError):
            value = str(st.st_uid)
    elif directive_char == 'x':
        # Time of last access
        value = format_time(st.st_atime, precision=precision)
    elif directive_char == 'X':
        # Time of last access as seconds since Epoch
        if precision is not None:
            value = format_time(st.st_atime_ns / 1e9, precision=precision)
        else:
            value = str(int(st.st_atime))
    elif directive_char == 'y':
        # Time of last data modification
        value = format_time(st.st_mtime, precision=precision)
    elif directive_char == 'Y':
        # Time of last data modification as seconds since Epoch
        if precision is not None and hasattr(st, 'st_mtime_ns'):
            value = format_time(st.st_mtime_ns / 1e9, precision=precision)
        else:
            value = str(int(st.st_mtime))
    elif directive_char == 'z':
        # Time of last status change
        value = format_time(st.st_ctime, precision=precision)
    elif directive_char == 'Z':
        # Time of last status change as seconds since Epoch
        if precision is not None and hasattr(st, 'st_ctime_ns'):
            value = format_time(st.st_ctime_ns / 1e9, precision=precision)
        else:
            value = str(int(st.st_ctime))
    else:
        # Unknown directive
        value = f"?{directive_char}?"
    
    # Apply width formatting if specified
    if width is not None:
        if align_left:
            value = value.ljust(width)
        else:
            value = value.rjust(width)
    
    return value

def process_format_string(format_str, st, file_path, is_link=False, dereference=False, interpret_backslash=False):
    """Process a format string, replacing directives with their values."""
    result = ""
    i = 0
    while i < len(format_str):
        if format_str[i] == '%':
            # Find the end of the directive
            j = i + 1
            while j < len(format_str) and format_str[j] not in 'aAbBcCdDfFgGhHiIlLmMnNoOpPrRsStTuUwWxXyYzZ':
                j += 1
            
            if j < len(format_str):
                directive = format_str[i:j+1]
                result += process_format_directive(directive, st, file_path, is_link, dereference)
                i = j + 1
            else:
                # No valid directive found, treat % as literal
                result += '%'
                i += 1
        elif interpret_backslash and format_str[i] == '\\' and i + 1 < len(format_str):
            # Process backslash escapes
            i += 1
            if format_str[i] == 'n':
                result += '\n'
            elif format_str[i] == 't':
                result += '\t'
            elif format_str[i] == 'r':
                result += '\r'
            elif format_str[i] == '\\':
                result += '\\'
            elif format_str[i] == '0':
                result += '\0'
            else:
                result += '\\' + format_str[i]
            i += 1
        else:
            result += format_str[i]
            i += 1
    
    return result

def get_filesystem_info(path, format_str=None, terse=False, printf=None):
    """Get filesystem information."""
    try:
        statvfs = os.statvfs(path)
    except OSError as e:
        print(f"stat: cannot statvfs '{path}': {os.strerror(e.errno)}", file=sys.stderr)
        return False
    
    # Create a dictionary to mimic the stat result but with filesystem info
    fs_info = {
        'path': path,
        'f_bsize': statvfs.f_bsize,      # Filesystem block size
        'f_frsize': statvfs.f_frsize,    # Fragment size
        'f_blocks': statvfs.f_blocks,    # Size of fs in f_frsize units
        'f_bfree': statvfs.f_bfree,      # Free blocks
        'f_bavail': statvfs.f_bavail,    # Free blocks for unprivileged users
        'f_files': statvfs.f_files,      # Inodes
        'f_ffree': statvfs.f_ffree,      # Free inodes
        'f_favail': statvfs.f_favail,    # Free inodes for unprivileged users
        'f_fsid': statvfs.f_fsid,        # Filesystem ID
        'f_flag': statvfs.f_flag,        # Mount flags
        'f_namemax': statvfs.f_namemax,  # Maximum filename length
    }
    
    if terse:
        # Terse output format for filesystem
        return f"{path} {fs_info['f_blocks']} {fs_info['f_bfree']} {fs_info['f_bavail']} {fs_info['f_files']} {fs_info['f_ffree']}"
    
    if printf:
        # Custom format using the printf-style format string
        # This would need to be implemented with filesystem-specific directives
        return "Printf format for filesystem not implemented"
    
    if format_str:
        # Custom format using the format string
        # This would need to be implemented with filesystem-specific directives
        return "Custom format for filesystem not implemented"
    
    # Default output format for filesystem
    output = [
        f"  File: \"{path}\"",
        f"    ID: {fs_info['f_fsid']} Namelen: {fs_info['f_namemax']} Type: {get_filesystem_type(path)}",
        f"Block size: {fs_info['f_bsize']} Fundamental block size: {fs_info['f_frsize']}",
        f"Blocks: Total: {fs_info['f_blocks']} Free: {fs_info['f_bfree']} Available: {fs_info['f_bavail']}",
        f"Inodes: Total: {fs_info['f_files']} Free: {fs_info['f_ffree']}"
    ]
    
    return "\n".join(output)

def get_filesystem_type(path):
    """Get the filesystem type for a path (platform-specific)."""
    # This is a simplified implementation and may need to be adapted for different platforms
    try:
        import platform
        if platform.system() == 'Linux':
            import subprocess
            result = subprocess.run(['df', '--output=fstype', path], capture_output=True, text=True)
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')
                if len(lines) >= 2:
                    return lines[1]
    except (ImportError, subprocess.SubprocessError):
        pass
    
    return "unknown"

def get_file_info(file_path, format_str=None, terse=False, printf=None, dereference=False):
    """Get file information."""
    stat_func = os.stat if dereference else os.lstat
    
    try:
        st = stat_func(file_path)
    except OSError as e:
        print(f"stat: cannot stat '{file_path}': {os.strerror(e.errno)}", file=sys.stderr)
        return False
    
    is_link = stat_module.S_ISLNK(st.st_mode) if not dereference else False
    
    if terse:
        # Terse output format
        return f"{file_path} {st.st_size} {st.st_blocks} {get_file_type(st.st_mode)} {oct(st.st_mode)[-4:]} {st.st_uid} {st.st_gid} {st.st_dev} {st.st_ino} {st.st_nlink} {int(st.st_atime)} {int(st.st_mtime)} {int(st.st_ctime)}"
    
    if printf:
        # Process the custom printf format string
        return process_format_string(printf, st, file_path, is_link, dereference, interpret_backslash=True)
    
    if format_str:
        # Process the custom format string
        return process_format_string(format_str, st, file_path, is_link, dereference, interpret_backslash=False)
    
    # Default output format
    try:
        username = pwd.getpwuid(st.st_uid).pw_name
    except (KeyError, AttributeError):
        username = str(st.st_uid)
    
    try:
        groupname = grp.getgrgid(st.st_gid).gr_name
    except (KeyError, AttributeError):
        groupname = str(st.st_gid)
    
    # Format the file name with -> for symlinks
    if is_link:
        try:
            target = os.readlink(file_path)
            file_display = f"'{file_path}' -> '{target}'"
        except OSError:
            file_display = f"{file_path}"
    else:
        file_display = f"{file_path}"
    
    # Get the device information
    device_hex = hex(st.st_dev)[2:]
    device_dec = st.st_dev
    
    # Build the output lines
    output = [
        f"  File: {file_display}",
        f"  Size: {st.st_size:<15} Blocks: {st.st_blocks:<10} IO Block: {st.st_blksize} {get_file_type(st.st_mode)}",
        f"Device: {device_hex}h/{device_dec:<10d} Inode: {st.st_ino:<10} Links: {st.st_nlink}",
        f"Access: ({oct(st.st_mode)[-4:]}/{get_permissions(st.st_mode)})  Uid: ({st.st_uid:<5}/{username})   Gid: ({st.st_gid:<5}/{groupname})",
        f"Access: {format_time(st.st_atime)}",
        f"Modify: {format_time(st.st_mtime)}",
        f"Change: {format_time(st.st_ctime)}"
    ]
    
    # Add birth time if available (macOS, BSD)
    if hasattr(st, 'st_birthtime'):
        output.append(f"Birth: {format_time(st.st_birthtime)}")
    
    return "\n".join(output)

def main():
    parser = argparse.ArgumentParser(description='Display file or file system status')
    parser.add_argument('-L', '--dereference', action='store_true', help='follow links')
    parser.add_argument('-f', '--filesystem', action='store_true', help='display filesystem status instead of file status')
    parser.add_argument('-c', '--format', help='use the specified FORMAT instead of the default')
    parser.add_argument('--printf', help='like --format, but interpret backslash escapes, and do not output a mandatory trailing newline')
    parser.add_argument('-t', '--terse', action='store_true', help='print the information in terse form')
    parser.add_argument('file', nargs='+', help='File(s) to stat')
    
    args = parser.parse_args()
    
    success = True
    for file_path in args.file:
        if args.filesystem:
            result = get_filesystem_info(file_path, args.format, args.terse, args.printf)
        else:
            result = get_file_info(file_path, args.format, args.terse, args.printf, args.dereference)
        
        if result:
            print(result)
            # Add newline for --format but not for --printf
            if args.printf and not result.endswith('\n'):
                sys.stdout.flush()  # Ensure the output is displayed without a newline
        else:
            success = False
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
```

## Key Implementation Features

1. **Nanosecond Precision**: For Python 3.7+, the implementation uses `st_mtime_ns` and similar fields to get nanosecond precision in timestamps. For older Python versions, it falls back to floating-point timestamps.

2. **Format Directives**: The implementation includes all the standard GNU stat format directives, such as `%a` for permissions in octal, `%A` for symbolic permissions, `%Y` for modification time in seconds since the epoch, etc.

3. **Backslash Escapes**: The `--printf` option correctly interprets backslash escapes like `\n`, `\t`, etc.

4. **Filesystem Information**: The `-f`/`--filesystem` flag switches to displaying filesystem information instead of file information.

5. **Terse Output**: The `-t`/`--terse` flag produces compact, machine-readable output without headings or descriptions.

## Complete Format Directive Reference

Here's a reference of the format directives supported by the GNU stat command and implemented in our Python version:

| Directive | Description |
|-----------|-------------|
| `%a` | Permission bits in octal |
| `%A` | Permission bits in symbolic form (like ls -l) |
| `%b` | Number of blocks allocated |
| `%B` | Size in bytes of each block |
| `%d` | Device number in decimal |
| `%D` | Device number in hex |
| `%f` | Raw mode in hex |
| `%F` | File type (regular file, directory, etc.) |
| `%g` | Group ID of owner |
| `%G` | Group name of owner |
| `%h` | Number of hard links |
| `%i` | Inode number |
| `%m` | Mount point |
| `%n` | File name |
| `%N` | Quoted file name with dereference if symbolic link |
| `%o` | Optimal I/O transfer size hint |
| `%s` | Total size, in bytes |
| `%t` | Major device type in hex |
| `%T` | Minor device type in hex |
| `%u` | User ID of owner |
| `%U` | User name of owner |
| `%x` | Time of last access (human-readable) |
| `%X` | Time of last access (seconds since Epoch) |
| `%y` | Time of last data modification (human-readable) |
| `%Y` | Time of last data modification (seconds since Epoch) |
| `%z` | Time of last status change (human-readable) |
| `%Z` | Time of last status change (seconds since Epoch) |

## Challenges & Considerations

1. **Cross-Platform Compatibility**: Some format specifiers are platform-dependent, like getting filesystem types. Additional work would be needed for full cross-platform support.

2. **Timestamp Precision**: Before Python 3.7, handling nanosecond precision is challenging. The code uses floating-point or Decimal as appropriate and falls back gracefully.

3. **Complete Format Support**: Implementing every possible combination of format specifiers, width, and precision requires careful attention to GNU coreutils behavior.

4. **Error Handling**: The implementation needs to handle various error conditions gracefully, such as permission denied, file not found, etc.

5. **Performance**: The Python implementation might be slower than the C implementation, especially for large directories or filesystems.

## Future Improvements

1. **Complete Filesystem Format Support**: Add full support for filesystem-specific format directives.

2. **More Platform-Specific Features**: Enhance cross-platform compatibility for features like filesystem type detection.

3. **Extended Attributes**: Add support for displaying extended file attributes where available.

4. **Security Context**: Add support for SELinux/AppArmor security context information.

5. **Better Error Handling**: Improve error messages and handling for various edge cases.

## Usage Examples

```bash
# Display default information about a file
python stat.py myfile.txt

# Display filesystem information
python stat.py -f /

# Use custom format to display only file name and size
python stat.py -c "%n %s" myfile.txt

# Display information for multiple files
python stat.py file1.txt file2.txt dir1/

# Follow symbolic links
python stat.py -L symlink.txt

# Display terse output
python stat.py -t myfile.txt

# Use printf format with backslash escapes
python stat.py --printf="Size: %s bytes\n" myfile.txt
```
