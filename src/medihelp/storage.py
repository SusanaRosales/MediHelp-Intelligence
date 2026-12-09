"""Small cross-platform helpers for safe local persistence.

These helpers protect individual files across processes. They are suitable for a
single-machine prototype; a shared multi-host deployment should use a database.
"""
from __future__ import annotations

import os
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import pandas as pd


@contextmanager
def file_lock(path: str | Path) -> Iterator[None]:
    """Lock a sidecar file until the context exits (process-safe on Windows/POSIX)."""
    lock_path = Path(f"{path}.lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a+b") as lock:
        lock.seek(0, os.SEEK_END)
        if lock.tell() == 0:
            lock.write(b"\0")
            lock.flush()
        lock.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


def atomic_write_text(path: str | Path, content: str, encoding: str = "utf-8") -> None:
    """Replace a text file atomically so readers never see a partial write."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{p.name}.", suffix=".tmp", dir=p.parent)
    try:
        with os.fdopen(fd, "w", encoding=encoding, newline="") as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, p)
    except BaseException:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass
        raise


def append_dataframe(path: str | Path, frame: pd.DataFrame, *, encoding: str = "utf-8") -> None:
    """Append one frame with a locked header check to avoid interleaved CSV rows."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with file_lock(p):
        with p.open("a", encoding=encoding, newline="") as f:
            frame.to_csv(f, header=f.tell() == 0, index=False)
            f.flush()
            os.fsync(f.fileno())


def atomic_write_dataframe(path: str | Path, frame: pd.DataFrame, *, encoding: str = "utf-8") -> None:
    """Replace a CSV under a lock; safe against concurrent readers and writers."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with file_lock(p):
        write_dataframe_atomically_locked(p, frame, encoding=encoding)


def write_dataframe_atomically_locked(path: str | Path, frame: pd.DataFrame, *, encoding: str = "utf-8") -> None:
    """Atomic dataframe replacement for callers already holding ``file_lock``."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{p.name}.", suffix=".tmp", dir=p.parent)
    os.close(fd)
    try:
        frame.to_csv(tmp, index=False, encoding=encoding)
        with open(tmp, "r+b") as f:
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, p)
    except BaseException:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass
        raise
