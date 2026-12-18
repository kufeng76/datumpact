"""Read bounded package snapshots without extracting ZIP entries or following links."""
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from zipfile import BadZipFile, ZipFile, ZIP_STORED, ZIP_DEFLATED
import zlib

from .loader import compile_package
from .model import PackageError, check

MAX_FILE = 1 << 20
MAX_TOTAL = 4 << 20
MAX_ITEMS = 64


def _directory(fd, prefix=""):
    for name in os.listdir(fd):
        key = prefix + name
        meta = os.stat(name, dir_fd=fd, follow_symlinks=False)
        directory = stat.S_ISDIR(meta.st_mode)
        check(directory or (stat.S_ISREG(meta.st_mode) and meta.st_nlink == 1),
              "package", "links and special files unsupported")
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        if directory:
            yield key, 0, None
            child = os.open(name, flags | os.O_DIRECTORY, dir_fd=fd)
            try:
                yield from _directory(child, key + "/")
            finally:
                os.close(child)
        else:
            with os.fdopen(os.open(name, flags, dir_fd=fd), "rb") as stream:
                yield key, meta.st_size, stream


def _archive(stream):
    with ZipFile(stream) as archive:
        for item in archive.infolist():
            mode = stat.S_IFMT(item.external_attr >> 16)
            expected = stat.S_IFDIR if item.is_dir() else stat.S_IFREG
            check(mode in (0, expected) and not item.flag_bits & 1 and
                  item.orig_filename == item.filename and
                  item.compress_type in (ZIP_STORED, ZIP_DEFLATED),
                  "ZIP", "invalid member type or encoding")
            if item.is_dir():
                yield item.filename[:-1], 0, None
            else:
                with archive.open(item) as member:
                    yield item.filename, item.file_size, member


def _collect(entries):
    files, seen = {}, set()
    total = 0
    for key, size, stream in entries:
        parts = key.split("/")
        check(len(seen) < MAX_ITEMS and len(parts) <= 8 and len(key) <= 240 and
              all(re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._-]*", p) for p in parts)
              and key.lower() not in seen, "package", "unsafe or duplicate path")
        seen.add(key.lower())
        total += size
        check(size <= MAX_FILE and total <= MAX_TOTAL, "package", "size limit exceeded")
        if stream is None or parts[0] == "tests":
            continue
        check(key.endswith((".yaml", ".sql")), "package", "unexpected file")
        data = stream.read(size + 1)
        check(len(data) == size, "package", "inconsistent size")
        files[key] = data.decode("utf-8")
    return serialize(files)


def serialize(files):
    return json.dumps(files, sort_keys=True, separators=(",", ":")).encode()


def capture(path: Path) -> bytes:
    try:
        path = Path(path)
        meta = path.lstat()
        if stat.S_ISDIR(meta.st_mode):
            fd = os.open(path, os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                with closing(_directory(fd)) as entries:
                    return _collect(entries)
            finally:
                os.close(fd)
        check(stat.S_ISREG(meta.st_mode) and meta.st_size <= MAX_TOTAL, "ZIP", "invalid archive")
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb") as stream:
            with closing(_archive(stream)) as entries:
                return _collect(entries)
    except (OSError, BadZipFile, UnicodeError, EOFError, RuntimeError, zlib.error) as exc:
        raise PackageError("package: unreadable directory or ZIP") from exc


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def verify(blob, expected):
    check(digest(blob) == expected, "package", "SHA-256 mismatch")
    return compile_package(json.loads(blob))
