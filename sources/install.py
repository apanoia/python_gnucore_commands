#!/usr/bin/env python3
"""
Python implementation of GNU coreutils install command.
This command copies files and sets attributes.
"""

import os
import sys
import stat
import shutil
import argparse
import grp
import pwd
import subprocess
import hashlib
import tempfile
import errno
from datetime import datetime

def backup_file(dest, suffix='~', backup_mode='none'):
    """Create a backup of the destination file."""
    if backup_mode == 'none':
        return
    
    backup_path = f"{dest}{suffix}"
    
    # Handle different backup modes (simple, numbered, existing)
    if backup_mode == 'numbered':
        i = 1
        while os.path.exists(f"{dest}.~{i}~"):
            i += 1
        backup_path = f"{dest}.~{i}~"
    elif backup_mode == 'existing':
        if os.path.exists(backup_path):
            i = 1
            while os.path.exists(f"{dest}.~{i}~"):
                i += 1
            backup_path = f"{dest}.~{i}~"
    
    try:
        if os.path.exists(dest):
            shutil.copy2(dest, backup_path)
            return backup_path
    except (IOError, OSError) as e:
        print(f"install: error creating backup: {e}", file=sys.stderr)
        return None
    
    return None

def file_content_identical(src, dest):
    """Compare file contents using SHA-256 hashes."""
    if not os.path.exists(dest):
        return False
    
    try:
        with open(src, 'rb') as f_src:
            src_hash = hashlib.sha256(f_src.read()).hexdigest()
        
        with open(dest, 'rb') as f_dest:
            dest_hash = hashlib.sha256(f_dest.read()).hexdigest()
        
        return src_hash == dest_hash
    except (IOError, OSError):
        return False

def strip_binary(file_path, strip_program='strip'):
    """Strip symbols from a binary file."""
    try:
        subprocess.run([strip_program, file_path], 
                       check=True, 
                       stdout=subprocess.PIPE, 
                       stderr=subprocess.PIPE)
        return True
    except (subprocess.SubprocessError, FileNotFoundError) as e:
        print(f"install: error stripping file {file_path}: {e}", file=sys.stderr)
        return False

def create_directories(path, mode=0o755, owner=None, group=None, verbose=False):
    """Create directories with specified attributes."""
    if not path:
        return True
    
    if os.path.exists(path) and not os.path.isdir(path):
        print(f"install: cannot create directory '{path}': File exists and is not a directory", 
              file=sys.stderr)
        return False
    
    try:
        # Create directory with default mode first
        os.makedirs(path, exist_ok=True)
        
        # Then set the requested mode
        os.chmod(path, mode)
        
        # Set ownership if specified and if we have permission
        if owner is not None or group is not None:
            uid = -1
            gid = -1
            
            if owner is not None:
                if isinstance(owner, int):
                    uid = owner
                else:
                    try:
                        uid = pwd.getpwnam(owner).pw_uid
                    except KeyError:
                        print(f"install: invalid user: '{owner}'", file=sys.stderr)
                        return False
            
            if group is not None:
                if isinstance(group, int):
                    gid = group
                else:
                    try:
                        gid = grp.getgrnam(group).gr_gid
                    except KeyError:
                        print(f"install: invalid group: '{group}'", file=sys.stderr)
                        return False
            
            os.chown(path, uid, gid)
        
        if verbose:
            print(f"created directory '{path}'")
        
        return True
    
    except (IOError, OSError) as e:
        print(f"install: error creating directory '{path}': {e}", file=sys.stderr)
        return False

def copy_file(src, dest, mode=None, owner=None, group=None, preserve_timestamps=False, 
              strip=False, strip_program='strip', verbose=False, compare=False,
              backup=False, backup_suffix='~', backup_mode='none'):
    """Copy a file and set its attributes."""
    if not os.path.exists(src):
        print(f"install: cannot stat '{src}': No such file or directory", file=sys.stderr)
        return False
    
    if os.path.isdir(src):
        print(f"install: omitting directory '{src}'", file=sys.stderr)
        return False
    
    # If source and destination are the same file, skip
    if os.path.exists(dest) and os.path.samefile(src, dest):
        print(f"install: '{src}' and '{dest}' are the same file", file=sys.stderr)
        return False
    
    # If compare is True, check if files are identical
    if compare and os.path.exists(dest):
        if file_content_identical(src, dest):
            # Check if owner, group, and permissions would be the same
            src_stat = os.stat(src)
            dest_stat = os.stat(dest)
            
            # Check if we're changing mode and if the modes are already the same
            mode_identical = True
            if mode is not None:
                mode_identical = (dest_stat.st_mode & 0o7777) == mode
            else:
                mode_identical = (dest_stat.st_mode & 0o7777) == (src_stat.st_mode & 0o7777)
            
            # Check if owner and group are the same or will be changed
            owner_identical = True
            if owner is not None:
                if isinstance(owner, int):
                    owner_identical = dest_stat.st_uid == owner
                else:
                    try:
                        uid = pwd.getpwnam(owner).pw_uid
                        owner_identical = dest_stat.st_uid == uid
                    except KeyError:
                        owner_identical = False
            else:
                owner_identical = dest_stat.st_uid == src_stat.st_uid
            
            group_identical = True
            if group is not None:
                if isinstance(group, int):
                    group_identical = dest_stat.st_gid == group
                else:
                    try:
                        gid = grp.getgrnam(group).gr_gid
                        group_identical = dest_stat.st_gid == gid
                    except KeyError:
                        group_identical = False
            else:
                group_identical = dest_stat.st_gid == src_stat.st_gid
            
            # If everything is identical, no need to copy
            if mode_identical and owner_identical and group_identical:
                if verbose:
                    print(f"install: '{dest}' and '{src}' are identical (not copied)")
                return True
    
    # Create backup if requested and destination exists
    if backup and os.path.exists(dest):
        backup_path = backup_file(dest, backup_suffix, backup_mode)
        if backup_path and verbose:
            print(f"created backup of '{dest}' as '{backup_path}'")
    
    # Create a temporary file in the same directory as the destination
    dest_dir = os.path.dirname(dest) or '.'
    
    try:
        with tempfile.NamedTemporaryFile(dir=dest_dir, delete=False) as temp_file:
            temp_path = temp_file.name
            
            # Copy the file to the temporary location
            with open(src, 'rb') as src_file:
                shutil.copyfileobj(src_file, temp_file)
            
            # Ensure the file is closed before proceeding
            temp_file.flush()
            os.fsync(temp_file.fileno())
    
        # Set permissions on the temporary file
        if mode is not None:
            os.chmod(temp_path, mode)
        else:
            # Default mode for files (similar to GNU install)
            src_stat = os.stat(src)
            default_mode = (src_stat.st_mode & 0o777) | 0o200  # Add write permission
            default_mode &= ~0o111 if not (src_stat.st_mode & 0o111) else 0o7777  # Preserve executable bit
            os.chmod(temp_path, default_mode)
    
        # Strip the binary if requested
        if strip:
            strip_binary(temp_path, strip_program)
    
        # Set ownership if specified
        uid = -1
        gid = -1
        
        if owner is not None:
            if isinstance(owner, int):
                uid = owner
            else:
                try:
                    uid = pwd.getpwnam(owner).pw_uid
                except KeyError:
                    print(f"install: invalid user: '{owner}'", file=sys.stderr)
                    os.unlink(temp_path)
                    return False
        
        if group is not None:
            if isinstance(group, int):
                gid = group
            else:
                try:
                    gid = grp.getgrnam(group).gr_gid
                except KeyError:
                    print(f"install: invalid group: '{group}'", file=sys.stderr)
                    os.unlink(temp_path)
                    return False
        
        try:
            os.chown(temp_path, uid, gid)
        except OSError as e:
            if e.errno == errno.EPERM:
                print(f"install: changing ownership of '{temp_path}': Operation not permitted", file=sys.stderr)
            else:
                print(f"install: error changing ownership of '{temp_path}': {e}", file=sys.stderr)
                os.unlink(temp_path)
                return False
    
        # Preserve timestamps if requested
        if preserve_timestamps:
            src_stat = os.stat(src)
            os.utime(temp_path, (src_stat.st_atime, src_stat.st_mtime))
    
        # Rename the temporary file to the destination (atomic operation)
        try:
            os.rename(temp_path, dest)
        except OSError as e:
            print(f"install: error moving temporary file to destination: {e}", file=sys.stderr)
            os.unlink(temp_path)
            return False
    
        if verbose:
            # Format output to match GNU install exactly
            # GNU install uses the exact paths passed on the command line
            print(f"'{src}' -> '{dest}'")
    
        return True
    
    except (IOError, OSError) as e:
        print(f"install: error copying '{src}' to '{dest}': {e}", file=sys.stderr)
        if 'temp_path' in locals() and os.path.exists(temp_path):
            os.unlink(temp_path)
        return False

def install_command(args):
    """Main function implementing the install command functionality."""
    # Check if we need to create directories only
    if args.directory:
        success = True
        for directory in args.files:
            if not create_directories(directory, 
                                     args.mode, 
                                     args.owner, 
                                     args.group, 
                                     args.verbose):
                success = False
        return 0 if success else 1
    
    # Otherwise, we're copying files
    # Check if the last argument is a directory (unless -T is specified)
    if not args.no_target_directory and len(args.files) > 1:
        target = args.files[-1]
        sources = args.files[:-1]
        
        # If target_directory was specified, use that instead
        if args.target_directory:
            target = args.target_directory
            sources = args.files
        
        # Check if target is a directory or needs to be created as one
        target_is_dir = os.path.isdir(target)
        target_parent_exists = os.path.exists(os.path.dirname(target))
        
        # If target doesn't exist, check if its parent exists
        if not os.path.exists(target):
            # If target doesn't exist and has a parent directory, it might be a file path
            if target_parent_exists and len(sources) == 1:
                # This is likely a "install source dest_file" case
                result = copy_file(sources[0], target, 
                                args.mode, 
                                args.owner, 
                                args.group, 
                                args.preserve_timestamps, 
                                args.strip, 
                                args.strip_program, 
                                args.verbose,
                                args.compare,
                                args.backup,
                                args.suffix,
                                args.backup_mode)
                return 0 if result else 1
            
            # Otherwise, create missing directory if requested
            if args.create_leading_dirs:
                # Create the directory hierarchy
                if not create_directories(target, 
                                         args.mode if args.directory_mode is None else args.directory_mode, 
                                         args.owner, 
                                         args.group, 
                                         args.verbose):
                    return 1
                target_is_dir = True
        
        # At this point, target should be a directory
        if not target_is_dir and not os.path.isdir(target):
            print(f"install: target '{target}' is not a directory", file=sys.stderr)
            return 1
        
        # Copy each source file to the target directory
        success = True
        for src in sources:
            src_name = os.path.basename(src)
            dest = os.path.join(target, src_name)
            if not copy_file(src, dest, 
                            args.mode, 
                            args.owner, 
                            args.group, 
                            args.preserve_timestamps, 
                            args.strip, 
                            args.strip_program, 
                            args.verbose,
                            args.compare,
                            args.backup,
                            args.suffix,
                            args.backup_mode):
                success = False
        
        return 0 if success else 1
    
    # If we have exactly two arguments and the second one isn't a directory
    # or if -T is specified, treat it as a direct file copy
    elif len(args.files) == 2 or args.no_target_directory:
        if args.target_directory:
            # If target directory is specified, copy all files there
            success = True
            for src in args.files:
                src_name = os.path.basename(src)
                dest = os.path.join(args.target_directory, src_name)
                
                # Create directory if needed
                if args.create_leading_dirs and not os.path.exists(os.path.dirname(dest)):
                    if not create_directories(os.path.dirname(dest), 
                                            args.mode if args.directory_mode is None else args.directory_mode, 
                                            args.owner, 
                                            args.group, 
                                            args.verbose):
                        success = False
                        continue
                
                if not copy_file(src, dest, 
                                args.mode, 
                                args.owner, 
                                args.group, 
                                args.preserve_timestamps, 
                                args.strip, 
                                args.strip_program, 
                                args.verbose,
                                args.compare,
                                args.backup,
                                args.suffix,
                                args.backup_mode):
                    success = False
            
            return 0 if success else 1
        elif args.no_target_directory:
            # With -T, the last argument is always the destination file
            sources = args.files[:-1]
            target = args.files[-1]
            
            # Create directory if needed
            if args.create_leading_dirs and not os.path.exists(os.path.dirname(target)):
                if not create_directories(os.path.dirname(target), 
                                         args.mode if args.directory_mode is None else args.directory_mode, 
                                         args.owner, 
                                         args.group, 
                                         args.verbose):
                    return 1
            
            if len(sources) > 1:
                print(f"install: with -T, the destination must be a file, not a directory", file=sys.stderr)
                return 1
            
            return 0 if copy_file(sources[0], target, 
                                 args.mode, 
                                 args.owner, 
                                 args.group, 
                                 args.preserve_timestamps, 
                                 args.strip, 
                                 args.strip_program, 
                                 args.verbose,
                                 args.compare,
                                 args.backup,
                                 args.suffix,
                                 args.backup_mode) else 1
        else:
            # Simple copy from source to destination
            return 0 if copy_file(args.files[0], args.files[1], 
                                 args.mode, 
                                 args.owner, 
                                 args.group, 
                                 args.preserve_timestamps, 
                                 args.strip, 
                                 args.strip_program, 
                                 args.verbose,
                                 args.compare,
                                 args.backup,
                                 args.suffix,
                                 args.backup_mode) else 1
    else:
        print("install: missing destination file operand after '{}'".format(args.files[0]), file=sys.stderr)
        return 1

def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Copy files and set attributes",
        epilog="""
        Each FILE is copied to DIRECTORY or multiple FILEs are copied to DIRECTORY.
        The options control the copying and the attributes set on the destination files.
        """,
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    # Backup options
    backup_group = parser.add_argument_group('backup options')
    backup_group.add_argument('-b', '--backup', action='store_true',
                            help='make a backup of each existing destination file')
    backup_group.add_argument('--backup-mode', default='none',
                            choices=['none', 'numbered', 'existing', 'simple'],
                            help='control the type of backup made')
    backup_group.add_argument('-S', '--suffix', default='~',
                            help='override the usual backup suffix')
    
    # Basic options
    parser.add_argument('-c', '--compare', action='store_true',
                       help='compare and skip identical files')
    parser.add_argument('-d', '--directory', action='store_true',
                       help='treat all arguments as directory names; create all components of the specified directories')
    parser.add_argument('-D', '--create-leading-dirs', action='store_true',
                       help='create any missing parent directories for destination')
    parser.add_argument('-g', '--group', metavar='GROUP',
                       help='set group ownership, instead of process\' current group')
    parser.add_argument('-m', '--mode', type=lambda x: int(x, 8) if x.startswith('0') or x.isdigit() else x,
                       default=0o755,
                       help='set permission mode (as in chmod), instead of rwxr-xr-x')
    parser.add_argument('--directory-mode', type=lambda x: int(x, 8) if x.startswith('0') or x.isdigit() else x,
                       help='set permissions for created directories (if different from -m)')
    parser.add_argument('-o', '--owner', metavar='OWNER',
                       help='set ownership (super-user only)')
    parser.add_argument('-p', '--preserve-timestamps', action='store_true',
                       help='preserve access/modification times of source files')
    parser.add_argument('-s', '--strip', action='store_true',
                       help='strip symbol tables')
    parser.add_argument('--strip-program', default='strip',
                       help='program used to strip binaries')
    parser.add_argument('-t', '--target-directory', metavar='DIRECTORY',
                       help='copy all SOURCE arguments into DIRECTORY')
    parser.add_argument('-T', '--no-target-directory', action='store_true',
                       help='treat DEST as a normal file')
    parser.add_argument('-v', '--verbose', action='store_true',
                       help='print name of each file as it is copied')
    
    # SELinux options (simplified, would need more implementation)
    selinux_group = parser.add_argument_group('SELinux options')
    selinux_group.add_argument('-Z', '--context', metavar='CONTEXT',
                              help='set SELinux security context of destination to CONTEXT')
    selinux_group.add_argument('--preserve-context', action='store_true',
                              help='preserve SELinux security context')
    
    # Positional arguments
    parser.add_argument('files', metavar='FILE', nargs='+',
                       help='source file(s) and destination directory')
    
    return parser.parse_args()

def main():
    """Main entry point for the script."""
    args = parse_arguments()
    return install_command(args)

if __name__ == "__main__":
    sys.exit(main())