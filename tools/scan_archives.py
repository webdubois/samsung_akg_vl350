#!/usr/bin/env python3
"""Read-only inventory + targeted pattern scan of archive files.

Safety properties (and their limits):
  * Originals are never modified: Python opens them read-only, and the only
    external process is the system ``7z`` CLI, invoked as ``7z l`` (list) or
    ``7z x -so`` (stream a member to stdout, never extract to a path).
  * No archive member / vendor code is executed. zip/tar/rpm are parsed
    in-process with the Python stdlib; nested archives are buffered in memory
    up to ``--max-nested-bytes``. Nested 7z blobs are staged in a private
    TemporaryDirectory because 7z needs a seekable file; top-level 7z files
    are read in place. RPM payloads are decompressed into memory up to
    ``--max-rpm-decompressed``.
  * Per-member byte caps, nested-archive size/depth caps, and a cooperative
    per-7z-batch deadline bound resource use, but this is not a sandbox.
    The 7z binary is not sandboxed and only 7z batch streaming is time-bounded;
    other container scans rely on byte caps. Do not run on hostile archives
    without external isolation.
  * No network access is used. Requires Python 3.10+ stdlib; the ``7z`` CLI
    on PATH is required only for .7z containers, and nested zstd needs
    Python's optional ``compression.zstd`` module.
  * Publication outputs are aggregate counts/hashes only
    (``archive_inventory.tsv`` + ``archive_scan_summary.md``).
    ``pattern_hits_by_member.tsv`` is a LOCAL-ONLY working file containing
    raw source snippets; do not publish/commit/share it, and colleagues
    should ignore it.

Usage (from project root; reruns are offline and deterministic apart from
the generation timestamp in the summary):
    python3 tools/scan_archives.py
    python3 tools/scan_archives.py --root 18_AV_HawkA_Tizen4.0 --out review
    python3 tools/scan_archives.py --only 'linux-4.1.10.tgz'  # test one
"""

from __future__ import annotations

import argparse
import bz2
import fnmatch
import gzip
import hashlib
import io
import lzma
import re
import select
import subprocess
import sys
import tarfile
import tempfile
import time
import warnings
import zipfile
import zlib
from datetime import datetime, timezone
from pathlib import Path

warnings.simplefilter("ignore")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ROOT_NAME = "18_AV_HawkA_Tizen4.0"
DEFAULT_OUT_NAME = "review"

# ---------------------------------------------------------------------------
# Search terms (all matched case-insensitively on raw bytes).
# Strong/targeted terms only; generic substrings ("uic", "cpm", "provider",
# "samsung") are false-positive prone and are therefore checked in member
# *filenames* only (see FILENAME_ONLY_TERMS), not in file contents.
# Note the deliberate overlaps, kept so each requested string is reported
# verbatim: "_spotify-connect" occurrences also count under "spotify";
# "getcpinfo" occurrences also count under "cpinfo".
# ---------------------------------------------------------------------------
TERMS = [
    "spotify",
    "_spotify-connect",
    "getcpinfo",
    "cplist",
    "cpinfo",
    "signinstatus",
    "musiccontentsprovider",
    "contentprovider",
    "vl350",
    "vl550",
    "wah-vl",
    "hw-q90r",
    "wam-hka17",
    "deezer",
    "tunein",
]
FILENAME_ONLY_TERMS = ["uic", "cpm"]

TERM_BYTES = [(t, t.encode("ascii")) for t in TERMS]
FILENAME_TERM_BYTES = [(t, t.encode("ascii")) for t in TERMS]
WEAK_FILENAME_RE = {
    t: re.compile(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])")
    for t in FILENAME_ONLY_TERMS
}
MAX_TERM_LEN = max(len(b) for _, b in TERM_BYTES)

MAGICS = [
    ("zip", b"PK\x03\x04"),
    ("zip-empty", b"PK\x05\x06"),
    ("gzip", b"\x1f\x8b"),
    ("xz", b"\xfd7zXZ\x00"),
    ("bzip2", b"BZh"),
    ("zstd", b"\x28\xb5\x2f\xfd"),
    ("7z", b"7z\xbc\xaf\x27\x1c"),
    ("rpm", b"\xed\xab\xee\xdb"),
]


class SliceReader:
    """Read exactly `size` bytes from a concatenated 7z stdout stream,
    computing CRC32 so each slice can be verified against the listing."""

    def __init__(self, underlying, size: int, deadline: float | None = None):
        self.underlying = underlying
        self.remaining = size
        self.deadline = deadline
        self.crc = 0
        self.total = 0

    def read(self, n: int = -1) -> bytes:
        if self.remaining <= 0:
            return b""
        if n is None or n < 0:
            n = self.remaining
        if self.deadline is not None:
            timeout = self.deadline - time.monotonic()
            if timeout <= 0:
                raise TimeoutError("7z stream deadline exceeded")
            ready, _, _ = select.select([self.underlying], [], [], timeout)
            if not ready:
                raise TimeoutError("7z stream deadline exceeded")
        data = self.underlying.read(min(n, self.remaining))
        self.remaining -= len(data)
        self.total += len(data)
        if data:
            self.crc = zlib.crc32(data, self.crc)
        return data


def detect_magic(prefix: bytes) -> str | None:
    for name, magic in MAGICS:
        if prefix.startswith(magic):
            return name
    if len(prefix) >= 262 and prefix[257:262] == b"ustar":
        return "tar"
    return None


def sanitize_snippet(raw: bytes, limit: int = 160) -> str:
    text = raw.decode("utf-8", errors="ignore")
    text = "".join(ch if (ch.isprintable() and ch not in "\t\r\n") else "?" for ch in text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit].replace("\t", " ")


def redact_private_paths(text: str) -> str:
    """Keep local usernames/temp paths out of publication-facing notes."""
    text = re.sub(r"/(?:home|Users)/[^/\s'\"]+(?:/[^\s'\"]*)?",
                  "<redacted-path>", text)
    text = re.sub(r"/(?:tmp|var/folders|private)/[^\s'\"]+",
                  "<temp-path>", text)
    text = re.sub(r"[A-Za-z]:\\Users\\[^\\\s'\"]+(?:\\[^\s'\"]*)?",
                  "<redacted-path>", text)
    return text


class Stats:
    """Per-top-level-archive counters."""

    def __init__(self, rel: str, fmt: str, size: int, sha256: str):
        self.rel = rel
        self.format = fmt
        self.size = size
        self.sha256 = sha256
        self.members_seen = 0          # all depths, all types
        self.regular_files = 0         # all depths
        self.dirs = 0
        self.other_types = 0           # links, devices, fifos, ...
        self.scanned_files = 0         # regular files whose content was scanned
        self.scanned_bytes = 0         # bytes actually scanned (post-cap)
        self.skipped_too_large = 0
        self.skipped_nonregular = 0
        self.skipped_encrypted = 0
        self.truncated = 0             # stream exceeded cap / declared size
        self.errors = 0
        self.nested_found = 0
        self.nested_scanned = 0
        self.nested_errors = 0
        self.max_depth_seen = 0
        self.notes: list[str] = []

    def note(self, msg: str) -> None:
        msg = redact_private_paths(sanitize_snippet(msg.encode(), limit=180))
        if msg and len(self.notes) < 8:
            self.notes.append(msg)

    @property
    def status(self) -> str:
        if self.errors or self.nested_errors:
            return "partial"
        if (self.skipped_too_large or self.skipped_encrypted or self.truncated
                or self.nested_found != self.nested_scanned):
            return "partial"
        return "ok"


class Scanner:
    def __init__(self, args):
        self.args = args
        self.by_member_rows: list[tuple] = []  # archive, chain, depth, term, source, count, snippet
        # (term, source) -> dict(archives=set, members=int, occurrences=int)
        self.agg: dict[tuple[str, str], dict] = {}
        self.by_member_cap_hit = False

    # -- hit bookkeeping ----------------------------------------------------
    def record(self, stats: Stats, chain: str, depth: int, term: str,
               source: str, count: int, snippet: str) -> None:
        key = (term, source)
        a = self.agg.setdefault(key, {"archives": set(), "members": 0, "occurrences": 0})
        a["archives"].add(stats.rel)
        a["members"] += 1
        a["occurrences"] += count
        if len(self.by_member_rows) < self.args.max_by_member_rows:
            self.by_member_rows.append(
                (stats.rel, chain, depth, term, source, count, snippet))
        else:
            self.by_member_cap_hit = True

    def filename_hits(self, stats: Stats, chain: str, depth: int, name: str) -> None:
        low_text = name.lower()
        low = low_text.encode("utf-8", errors="ignore")
        for term, tb in FILENAME_TERM_BYTES:
            if tb in low:
                self.record(stats, chain, depth, term, "filename", 1,
                            sanitize_snippet(name.encode(), limit=160))
        for term, rx in WEAK_FILENAME_RE.items():
            if rx.search(low_text):
                self.record(stats, chain, depth, term, "filename-only-weak", 1,
                            sanitize_snippet(name.encode(), limit=160))

    # -- core streaming scan of one member ----------------------------------
    def scan_stream(self, stats: Stats, chain: str, depth: int, fobj,
                    declared_size: int | None, collect: bool,
                    deadline: float | None = None):
        """Scan one member stream. Returns (buffered_bytes|None, scanned, truncated).

        Occurrences are counted by end-position so chunk-boundary overlaps
        are neither missed nor double-counted.
        """
        counts: dict[str, int] = {}
        snippets: dict[str, str] = {}
        buffer = bytearray() if collect else None
        tail_raw = b""
        tail_low = b""
        scanned = 0
        truncated = False
        while True:
            if deadline is not None and time.monotonic() > deadline:
                truncated = True
                stats.note(f"timeout scanning {chain}")
                break
            remaining_cap = self.args.max_file_bytes - scanned
            read_limit = min(self.args.chunk_bytes, remaining_cap + 1)
            chunk = fobj.read(read_limit)
            if not chunk:
                break
            overflow = len(chunk) > remaining_cap
            if overflow:
                chunk = chunk[:remaining_cap]
                truncated = True
            if not chunk:
                break
            if collect and len(buffer) + len(chunk) <= self.args.max_nested_bytes:
                buffer.extend(chunk)
            elif collect:
                buffer = None  # exceeded nested cap while streaming: stop collecting
                collect = False
            scanned += len(chunk)
            buf_raw = tail_raw + chunk
            buf_low = tail_low + chunk.lower()
            tail_len = len(tail_raw)
            for term, tb in TERM_BYTES:
                pos = 0
                tlen = len(tb)
                while True:
                    i = buf_low.find(tb, pos)
                    if i < 0:
                        break
                    if i + tlen > tail_len:  # ends in the new chunk only
                        counts[term] = counts.get(term, 0) + 1
                        if term not in snippets:
                            lo = max(0, i - 60)
                            hi = min(len(buf_raw), i + tlen + 60)
                            snippets[term] = sanitize_snippet(buf_raw[lo:hi])
                    pos = i + 1
            keep = MAX_TERM_LEN - 1
            tail_raw = buf_raw[-keep:] if len(buf_raw) > keep else buf_raw
            tail_low = buf_low[-keep:] if len(buf_low) > keep else buf_low
            if overflow:
                break
        for term, cnt in counts.items():
            if cnt:
                self.record(stats, chain, depth, term, "content", cnt,
                            snippets.get(term, ""))
        stats.scanned_bytes += scanned
        return (bytes(buffer) if buffer is not None else None), scanned, truncated

    def scan_member(self, stats: Stats, chain: str, depth: int, name: str,
                    fobj, declared_size: int | None,
                    deadline: float | None = None) -> None:
        """Filename hits + content scan + nested expansion for one regular file."""
        self.filename_hits(stats, chain, depth, name)
        if declared_size is not None and declared_size > self.args.max_file_bytes:
            stats.skipped_too_large += 1
            stats.note(f"too large ({declared_size}B), content skipped: {name}")
            return
        collect = (declared_size is not None
                   and declared_size <= self.args.max_nested_bytes
                   and depth < self.args.max_depth)
        try:
            buffered, scanned, truncated = self.scan_stream(
                stats, chain, depth, fobj, declared_size, collect, deadline)
        except Exception as exc:  # per-member failure must not abort the archive
            stats.errors += 1
            stats.note(f"read error in {name}: {exc!r}")
            return
        if truncated:
            stats.truncated += 1
        if scanned is not None:
            stats.scanned_files += 1
        if buffered:
            fmt = detect_magic(buffered[:512])
            if fmt:
                stats.nested_found += 1
                # chain already includes this member's name (callers pass mchain)
                self.expand_buffered(stats, chain, depth + 1, buffered, fmt)

    # -- nested expansion -----------------------------------------------------
    def expand_buffered(self, stats: Stats, chain: str, depth: int,
                        data: bytes, fmt: str) -> None:
        stats.max_depth_seen = max(stats.max_depth_seen, depth)
        try:
            ok = self._expand(stats, chain, depth, data, fmt)
        except Exception as exc:
            stats.nested_errors += 1
            stats.note(f"nested {fmt} error at {chain}: {exc!r}")
            return
        if ok:
            stats.nested_scanned += 1
        else:
            stats.nested_errors += 1
            stats.note(f"nested {fmt} not scanned at {chain}")

    def _expand(self, stats, chain, depth, data, fmt) -> bool:
        bio = io.BytesIO(data)
        if fmt in ("zip", "zip-empty"):
            self.scan_zip(stats, chain, depth, bio)
            return True
        if fmt == "tar":
            self.scan_tar(stats, chain, depth, bio, "r:")
            return True
        if fmt in ("gzip", "xz", "bzip2", "zstd"):
            try:
                self.scan_tar(stats, chain, depth, io.BytesIO(data), "r:*")
                return True
            except (tarfile.TarError, EOFError, OSError, lzma.LZMAError):
                pass
            # Single compressed stream (e.g. lone .gz file): scan decompressed.
            stream = self._decompressor(fmt, io.BytesIO(data))
            if stream is None:
                return False
            self.scan_stream(stats, chain, depth, stream, None,
                             collect=depth < self.args.max_depth)
            return True
        if fmt == "7z":
            with tempfile.TemporaryDirectory(prefix="scan7z-") as td:
                p = Path(td) / "nested.7z"
                p.write_bytes(data)
                return self.scan_7z(stats, chain, depth, p)
        if fmt == "rpm":
            return self.scan_rpm(stats, chain, depth, data)
        return False

    @staticmethod
    def _decompressor(fmt: str, fobj):
        if fmt == "gzip":
            return gzip.GzipFile(fileobj=fobj)
        if fmt == "xz":
            return lzma.LZMAFile(fobj)
        if fmt == "bzip2":
            return bz2.BZ2File(fobj)
        if fmt == "zstd":
            try:
                from compression import zstd
                return zstd.ZstdFile(fobj)
            except Exception:
                return None
        return None

    # -- container scanners ---------------------------------------------------
    def scan_tar(self, stats: Stats, chain: str, depth: int, fileobj, mode: str) -> None:
        with tarfile.open(fileobj=fileobj, mode=mode) as tf:
            for m in tf:
                stats.members_seen += 1
                name = m.name
                mchain = f"{chain}!{name}" if depth else name
                self.filename_hits(stats, mchain, depth, name)
                if m.isdir():
                    stats.dirs += 1
                    continue
                if not m.isreg():
                    stats.other_types += 1
                    stats.skipped_nonregular += 1
                    continue
                stats.regular_files += 1
                f = tf.extractfile(m)
                if f is None:
                    stats.errors += 1
                    stats.note(f"tar extractfile None: {name}")
                    continue
                # filename hits already recorded above; scan content only here.
                collect = (m.size <= self.args.max_nested_bytes
                           and depth < self.args.max_depth)
                try:
                    buffered, _scanned, truncated = self.scan_stream(
                        stats, mchain, depth, f, m.size, collect)
                except Exception as exc:
                    stats.errors += 1
                    stats.note(f"tar read error in {name}: {exc!r}")
                    continue
                if truncated:
                    stats.truncated += 1
                stats.scanned_files += 1
                if buffered:
                    fmt = detect_magic(buffered[:512])
                    if fmt:
                        stats.nested_found += 1
                        self.expand_buffered(stats, f"{mchain}", depth + 1, buffered, fmt)

    def scan_zip(self, stats: Stats, chain: str, depth: int, fileobj) -> None:
        with zipfile.ZipFile(fileobj) as zf:
            for info in zf.infolist():
                stats.members_seen += 1
                name = info.filename
                mchain = f"{chain}!{name}" if depth else name
                if name.endswith("/"):
                    stats.dirs += 1
                    self.filename_hits(stats, mchain, depth, name)
                    continue
                stats.regular_files += 1
                if info.flag_bits & 0x1:
                    stats.skipped_encrypted += 1
                    stats.note(f"encrypted zip member: {name}")
                    self.filename_hits(stats, mchain, depth, name)
                    continue
                try:
                    f = zf.open(info, "r")
                except Exception as exc:
                    stats.errors += 1
                    stats.note(f"zip open error {name}: {exc!r}")
                    continue
                with f:
                    self.scan_member(stats, mchain, depth, name, f, info.file_size)

    def scan_7z(self, stats: Stats, chain: str, depth: int, path: Path) -> bool:
        """7z via listing + batched `7z x -so` streaming, CRC-verified per member."""
        try:
            listing = subprocess.run(
                ["7z", "l", "-slt", "--", str(path)],
                capture_output=True, text=True, timeout=120)
        except Exception as exc:
            stats.errors += 1
            stats.note(f"7z list failed: {exc!r}")
            return False
        if listing.returncode != 0:
            stats.errors += 1
            stats.note("7z list failed (nonzero exit)")
            return False
        entries, cur = [], {}
        seen_sep = False
        for line in listing.stdout.splitlines():
            if line.strip() == "----------":
                seen_sep = True
                continue
            if not seen_sep:
                continue
            if not line.strip():
                if cur:
                    entries.append(cur)
                cur = {}
                continue
            if " = " in line:
                k, v = line.split(" = ", 1)
                cur[k.strip()] = v.strip()
        if cur:
            entries.append(cur)
        # Partition entries. Scannable files are streamed in batches via a
        # single `7z x -so` invocation per batch: 7z emits requested members
        # concatenated in archive (listing) order, so we slice by declared
        # sizes and verify each slice against the listing CRC32. This avoids
        # re-decompressing solid LZMA blocks once per member.
        jobs: list[tuple[str, int, int | None]] = []  # (name, size, expected crc)
        for e in entries:
            name = e.get("Path", "")
            if not name:
                continue
            stats.members_seen += 1
            mchain = f"{chain}!{name}" if depth else name
            attrs = e.get("Attributes", "")
            if e.get("Folder") == "+" or ("D" in attrs and e.get("Size") in (None, "", "0")):
                stats.dirs += 1
                self.filename_hits(stats, mchain, depth, name)
                continue
            stats.regular_files += 1
            self.filename_hits(stats, mchain, depth, name)
            if e.get("Encrypted") == "+":
                stats.skipped_encrypted += 1
                stats.note(f"encrypted 7z member: {name}")
                continue
            try:
                size = int(e.get("Size") or 0)
            except ValueError:
                size = 0
                stats.note(f"7z unparseable size for {name}")
            if size > self.args.max_file_bytes:
                stats.skipped_too_large += 1
                stats.note(f"too large ({size}B), content skipped: {name}")
                continue
            crc_exp = None
            if e.get("CRC"):
                try:
                    crc_exp = int(e["CRC"], 16)
                except ValueError:
                    crc_exp = None
            jobs.append((name, size, crc_exp))
        any_ok = not jobs
        batch_size = 256
        for bstart in range(0, len(jobs), batch_size):
            batch = jobs[bstart:bstart + batch_size]
            proc = subprocess.Popen(
                ["7z", "x", "-so", "--", str(path)] + [n for n, _, _ in batch],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0)
            deadline = time.monotonic() + self.args.per_file_timeout
            failed = False
            done_upto = 0
            for idx, (name, size, crc_exp) in enumerate(batch):
                mchain = f"{chain}!{name}" if depth else name
                reader = SliceReader(proc.stdout, size, deadline)
                collect = (size <= self.args.max_nested_bytes
                           and depth < self.args.max_depth)
                try:
                    buffered, _scanned, truncated = self.scan_stream(
                        stats, mchain, depth, reader, size, collect, deadline)
                except Exception as exc:
                    stats.errors += 1
                    stats.note(f"7z read error in {name}: {exc!r}")
                    failed = True
                    break
                if truncated or reader.remaining != 0:
                    stats.errors += 1
                    stats.note(f"7z truncated/short member {name} trunc={truncated}")
                    failed = True
                    break
                if crc_exp is not None and reader.crc != crc_exp:
                    stats.errors += 1
                    stats.note(f"7z CRC mismatch for {name} (slicing unreliable)")
                    failed = True
                    break
                stats.scanned_files += 1
                any_ok = True
                done_upto = idx + 1
                if buffered:
                    fmt = detect_magic(buffered[:512])
                    if fmt:
                        stats.nested_found += 1
                        self.expand_buffered(stats, mchain, depth + 1, buffered, fmt)
            if failed:
                proc.kill()
                proc.wait()
                # the failing member was already counted; count the rest of the batch
                rest = len(batch) - done_upto - 1
                if rest > 0:
                    stats.errors += rest
                    stats.note(f"7z batch aborted; {rest} members not scanned")
                continue
            extra = 0
            timed_out = False
            while True:
                timeout = deadline - time.monotonic()
                if timeout <= 0:
                    timed_out = True
                    break
                ready, _, _ = select.select([proc.stdout], [], [], timeout)
                if not ready:
                    timed_out = True
                    break
                chunk = proc.stdout.read(65536)
                if not chunk:
                    break
                extra += len(chunk)
            if timed_out:
                proc.kill()
                proc.wait()
                stats.errors += 1
                stats.note("7z batch drain deadline exceeded")
                continue
            timeout = deadline - time.monotonic()
            if timeout <= 0:
                proc.kill()
                proc.wait()
                stats.errors += 1
                stats.note("7z batch exit deadline exceeded")
                continue
            try:
                rc = proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                stats.errors += 1
                stats.note("7z batch exit deadline exceeded")
                continue
            if rc != 0 or extra:
                stats.errors += 1
                stats.note(f"7z batch rc={rc} unexpected_extra_bytes={extra}")
        return any_ok

    # -- RPM (src.rpm: gzip/xz/bz2 cpio payload), pure-Python newc parser -----
    def scan_rpm(self, stats: Stats, chain: str, depth: int, data: bytes) -> bool:
        if len(data) < 96 or data[:4] != b"\xed\xab\xee\xdb":
            stats.errors += 1
            stats.note("rpm: bad lead magic")
            return False
        off = self._rpm_payload_offset(data, stats, chain)
        if off is None:
            return False
        payload = data[off:]
        fmt = detect_magic(payload[:512])
        stream = None
        if fmt == "gzip":
            stream = gzip.GzipFile(fileobj=io.BytesIO(payload))
        elif fmt == "xz":
            stream = lzma.LZMAFile(io.BytesIO(payload))
        elif fmt == "bzip2":
            stream = bz2.BZ2File(io.BytesIO(payload))
        elif payload[:6] in (b"070701", b"070702"):
            stream = io.BytesIO(payload)
        else:
            stats.errors += 1
            stats.note(f"rpm: unsupported payload format {fmt!r} at {chain}")
            return False
        try:
            cpio = stream.read(self.args.max_rpm_decompressed + 1)
        except Exception as exc:
            stats.errors += 1
            stats.note(f"rpm: payload decompress error: {exc!r}")
            return False
        if len(cpio) > self.args.max_rpm_decompressed:
            stats.errors += 1
            stats.note("rpm: decompressed payload exceeds cap")
            return False
        return self._scan_newc_cpio(stats, chain, depth, cpio)

    @staticmethod
    def _rpm_payload_offset(data: bytes, stats: Stats, chain: str) -> int | None:
        # Parse lead (96B) + two headers (magic 8ea det8...), each:
        # 8B magic/ver/res + 4B nindex + 4B hsize, then nindex*16 index + hsize store,
        # padded to 8-byte boundary. Fall back to first compressed-stream magic.
        off = 96
        try:
            for i in range(2):
                if data[off:off + 3] != b"\x8e\xad\xe8":
                    raise ValueError("bad rpm header magic")
                nindex = int.from_bytes(data[off + 8:off + 12], "big")
                hsize = int.from_bytes(data[off + 12:off + 16], "big")
                off += 16 + nindex * 16 + hsize
                if i == 0:  # only the signature header is padded to 8 bytes
                    off = (off + 7) & ~7
            if off < len(data) and detect_magic(data[off:off + 512]):
                return off
            raise ValueError("no payload magic at parsed offset")
        except Exception:
            for magic in (b"\x1f\x8b\x08", b"\xfd7zXZ\x00", b"BZh", b"070701", b"070702"):
                i = data.find(magic, 96)
                if i >= 0:
                    stats.note(f"rpm: payload offset via magic scan at {chain}")
                    return i
            stats.errors += 1
            stats.note("rpm: could not locate payload")
            return None

    def _scan_newc_cpio(self, stats: Stats, chain: str, depth: int, cpio: bytes) -> bool:
        pos = 0
        ok = True
        while pos + 110 <= len(cpio):
            hdr = cpio[pos:pos + 110]
            if hdr[:6] not in (b"070701", b"070702"):
                stats.errors += 1
                stats.note(f"cpio: bad magic at offset {pos} in {chain}")
                return False
            try:
                f = [int(hdr[6 + i * 8:6 + (i + 1) * 8], 16) for i in range(13)]
            except ValueError:
                stats.errors += 1
                stats.note(f"cpio: bad numeric field at offset {pos} in {chain}")
                return False
            mode, filesize, namesize = f[1], f[6], f[11]
            name_start = pos + 110
            name_end = name_start + namesize
            if name_end > len(cpio):
                stats.errors += 1
                stats.note("cpio: truncated name")
                return False
            name = cpio[name_start:name_end - 1].decode("utf-8", errors="ignore") if namesize else ""
            data_start = (name_end + 3) & ~3
            data_end = data_start + filesize
            if data_end > len(cpio):
                stats.errors += 1
                stats.note(f"cpio: truncated data for {name}")
                return False
            pos = (data_end + 3) & ~3
            if name == "TRAILER!!!":
                break
            stats.members_seen += 1
            mchain = f"{chain}!{name}" if depth else name
            if (mode & 0o170000) != 0o100000:
                stats.other_types += 1
                stats.skipped_nonregular += 1
                self.filename_hits(stats, mchain, depth, name)
                continue
            stats.regular_files += 1
            member_data = cpio[data_start:data_end]
            self.scan_member(stats, mchain, depth, name,
                             io.BytesIO(member_data), filesize)
        return ok

    # -- top level --------------------------------------------------------------
    def scan_top(self, root: Path, path: Path) -> Stats:
        rel = path.relative_to(root.parent).as_posix() if root.parent in path.parents else path.name
        # relative to project root: root is e.g. <proj>/18_AV_HawkA_Tizen4.0
        try:
            rel = path.relative_to(path.parent.parent).as_posix()
        except ValueError:
            rel = path.name
        sha = hashlib.sha256()
        size = 0
        head = b""
        with open(path, "rb") as fh:
            while True:
                chunk = fh.read(1024 * 1024)
                if not chunk:
                    break
                if not head:
                    head = chunk[:512]
                sha.update(chunk)
                size += len(chunk)
        fmt = detect_magic(head) or ("tar?" if path.suffix == ".tar" else "unknown")
        stats = Stats(rel, fmt, size, sha.hexdigest())
        try:
            if fmt in ("zip", "zip-empty"):
                with open(path, "rb") as fh:
                    self.scan_zip(stats, "", 0, fh)
                stats.format = "zip"
            elif fmt == "7z":
                self.scan_7z(stats, "", 0, path)
                stats.format = "7z"
            elif fmt == "rpm":
                data = path.read_bytes()
                payload_fmt = None
                off = self._rpm_payload_offset(data, stats, rel)
                if off is not None:
                    payload_fmt = detect_magic(data[off:off + 512])
                self.scan_rpm(stats, "", 0, data)
                stats.format = f"rpm(src cpio {payload_fmt or '?'})"
            elif fmt in ("gzip", "xz", "bzip2", "zstd", "tar"):
                with open(path, "rb") as fh:
                    try:
                        self.scan_tar(stats, "", 0, fh, "r|*")
                    except tarfile.TarError:
                        fh.seek(0)
                        self.scan_tar(stats, "", 0, fh, "r:*")
                stats.format = {"gzip": "tar.gz", "xz": "tar.xz", "bzip2": "tar.bz2",
                                "zstd": "tar.zst", "tar": "tar"}[fmt]
            else:
                stats.errors += 1
                stats.note(f"unknown container format (magic={fmt!r})")
        except Exception as exc:
            stats.errors += 1
            stats.note(f"top-level scan failed: {exc!r}")
        return stats


def display_root(root: Path) -> str:
    """Publication-safe scope label (never an absolute local path)."""
    for base in (PROJECT_ROOT, Path.cwd().resolve()):
        try:
            rel = root.relative_to(base).as_posix()
            if rel and rel != ".":
                return rel
        except ValueError:
            continue
    return root.name


def write_outputs(scanner: Scanner, all_stats: list[Stats], out_dir: Path,
                  args, root_label: str) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    # --- inventory TSV ---
    inv = out_dir / "archive_inventory.tsv"
    with open(inv, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\t".join([
            "archive_rel", "format", "size_bytes", "sha256", "status",
            "members_seen_all_depths", "regular_files", "dirs", "other_types",
            "scanned_files", "scanned_bytes", "skipped_too_large",
            "skipped_nonregular", "skipped_encrypted", "truncated", "errors",
            "nested_found", "nested_scanned", "nested_errors", "max_depth_seen",
            "notes",
        ]) + "\n")
        for s in sorted(all_stats, key=lambda x: x.rel):
            notes = "; ".join(s.notes).replace("\t", " ")
            fh.write("\t".join(map(str, [
                s.rel, s.format, s.size, s.sha256, s.status, s.members_seen,
                s.regular_files, s.dirs, s.other_types, s.scanned_files,
                s.scanned_bytes, s.skipped_too_large, s.skipped_nonregular,
                s.skipped_encrypted, s.truncated, s.errors, s.nested_found,
                s.nested_scanned, s.nested_errors, s.max_depth_seen, notes,
            ])) + "\n")
    # --- per-member hits TSV ---
    hits = out_dir / "pattern_hits_by_member.tsv"
    with open(hits, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("archive_rel\tmember_chain\thit_depth\tterm\tsource\tcount_in_member_scanned_portion\tsnippet\n")
        for row in sorted(scanner.by_member_rows):
            fh.write("\t".join(str(x) for x in row) + "\n")
    # --- archive_scan_summary.md ---
    total_size = sum(s.size for s in all_stats)
    n_ok = sum(1 for s in all_stats if s.status == "ok")
    fmt_counts: dict[str, int] = {}
    for s in all_stats:
        fmt_counts[s.format] = fmt_counts.get(s.format, 0) + 1
    partial = [s for s in all_stats if s.status != "ok"]
    md = []
    md.append("# Archive inventory & targeted pattern scan — summary\n")
    md.append(f"- Generated (UTC): {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
    md.append(f"- Scope: `{root_label}` ({len(all_stats)} top-level archives, {total_size} bytes compressed)")
    md.append("- Script: `tools/scan_archives.py` (offline; Python 3.10+ stdlib + system `7z` CLI "
              "for `.7z` listing/streaming only; optional `compression.zstd` for zstd streams; "
              "rerun to reproduce — hashes/counts are deterministic, only this timestamp changes)")
    md.append(f"- Caps: per-member content ≤ {args.max_file_bytes} B scanned; "
              f"nested archives buffered/expanded only if ≤ {args.max_nested_bytes} B "
              f"and depth ≤ {args.max_depth}; RPM decompressed payload ≤ {args.max_rpm_decompressed} B; "
              f"cooperative per-7z-batch deadline {args.per_file_timeout}s")
    md.append("- Safety/limits: originals are read-only and never modified; no archive member "
              "or vendor code is executed. zip/tar/rpm are parsed in-process; top-level 7z is "
              "listed/streamed in place via `7z l` and `7z x -so` (stdout, no extraction); "
              "nested 7z is staged in a private TemporaryDirectory; RPM payloads are "
              "decompressed into memory up to the cap. The `7z` binary is an external "
              "prerequisite and is not sandboxed; caps/deadline bound resource use but are "
              "not a security sandbox, and only 7z batch streaming is time-bounded.")
    md.append("- Publication outputs: `archive_inventory.tsv` (per-archive coverage/hashes) "
              "and `archive_scan_summary.md` (this file).")
    md.append("- LOCAL-ONLY working file (do NOT publish/commit/share; colleagues should "
              "ignore it): `pattern_hits_by_member.tsv` contains per-member hits plus raw "
              "source snippets/excerpts. Aggregate counts in this summary are sufficient for "
              "publication.\n")
    md.append("## Coverage\n")
    md.append(f"- Archives ok: {n_ok}/{len(all_stats)}; partial: {len(partial)} "
              "(`ok` = all regular members scanned within caps and nested archives resolved; "
              "`partial` = errors, truncation, encrypted/too-large skips, or unresolved nested "
              "archives; nonregular entries such as links/devices are skipped by design)")
    md.append(f"- Formats: " + ", ".join(f"{k}×{v}" for k, v in sorted(fmt_counts.items())))
    agg_tot = lambda attr: sum(getattr(s, attr) for s in all_stats)  # noqa: E731
    md.append(f"- Members seen (all depths): {agg_tot('members_seen')}; "
              f"regular files: {agg_tot('regular_files')}; dirs: {agg_tot('dirs')}; "
              f"other types (links/devices/...): {agg_tot('other_types')}")
    md.append(f"- Files content-scanned: {agg_tot('scanned_files')} "
              f"({agg_tot('scanned_bytes')} bytes scanned)")
    md.append(f"- Skipped: too-large {agg_tot('skipped_too_large')}, "
              f"nonregular {agg_tot('skipped_nonregular')}, encrypted {agg_tot('skipped_encrypted')}, "
              f"truncated {agg_tot('truncated')}, member errors {agg_tot('errors')}")
    md.append(f"- Nested archives: found {agg_tot('nested_found')}, scanned {agg_tot('nested_scanned')}, "
              f"errors {agg_tot('nested_errors')}; max depth seen {max((s.max_depth_seen for s in all_stats), default=0)}")
    if partial:
        md.append("\nPartial archives (see inventory notes; notes are capped at 8 per archive):")
        for s in sorted(partial, key=lambda x: x.rel):
            md.append(f"  - `{s.rel}` [{s.format}]: {'; '.join(s.notes) or 'counted skips only'}")
    md.append("\n## Pattern hits (strong terms; content + filename)\n")
    md.append("| term | source | archives affected | member hits | occurrences in scanned portions |")
    md.append("|---|---|---:|---:|---:|")
    for (term, source), a in sorted(scanner.agg.items()):
        md.append(f"| `{term}` | {source} | {len(a['archives'])} | {a['members']} | {a['occurrences']} |")
    md.append("\nArchives affected per key term:")
    for term in ("spotify", "_spotify-connect", "getcpinfo", "cplist", "cpinfo",
                 "vl350", "vl550", "wah-vl", "hw-q90r", "wam-hka17"):
        archs = sorted(scanner.agg.get((term, "content"), {}).get("archives", set())
                       | scanner.agg.get((term, "filename"), {}).get("archives", set()))
        md.append(f"- `{term}`: " + (", ".join(f"`{a}`" for a in archs) if archs else "none"))
    md.append("\nNotes on terms: `_spotify-connect` ⊂ `spotify` counts; `getcpinfo` ⊂ `cpinfo` counts. "
              "`deezer`/`tunein`/`signinstatus`/`musiccontentsprovider`/`contentprovider` are "
              "Samsung-provider-catalogue context terms. Generic `uic`/`cpm`/`provider`/`samsung` "
              "substrings were not content-searched (false-positive prone); `uic`/`cpm` were "
              "filename-searched only (`filename-only-weak` rows).")
    if scanner.by_member_cap_hit:
        md.append(f"\n> NOTE: `pattern_hits_by_member.tsv` capped at {args.max_by_member_rows} rows; "
                  "aggregate counts above remain complete. Re-run with a higher "
                  "`--max-by-member-rows` if full member detail is needed.")
    md.append("\n## Limitations\n")
    md.append("- Byte-wise ASCII search (case-insensitive). UTF-16LE-encoded strings, "
              "strings split by compression/encryption inside other containers, and "
              "obfuscated/encoded text are not detected. Encrypted members are counted, not decrypted.")
    md.append("- Content beyond per-member caps was not scanned (see inventory "
              "`skipped_too_large`/`truncated` and notes ranges); filename hits were still recorded.")
    md.append("- Occurrence counts cover scanned portions only and de-duplicate chunk-boundary "
              "overlaps by end-position; they are evidence of presence, not exhaustive string counts.")
    md.append("- 7z members are streamed in batches via one `7z x -so` invocation per "
              "256 members, sliced by declared sizes (archive order) and verified against "
              "listing CRC32s (stderr discarded; failures via exit code/size/CRC mismatch). "
              "The per-batch deadline is enforced while waiting on stdout and process exit; "
              "other container scans rely on byte caps, not wall-clock timeouts. "
              "RPM payloads use a pure-Python newc-cpio parser (hardlinked entries with "
              "zero data appear empty). Nested zstd depends on Python's `compression.zstd` "
              "availability.")
    md.append("- Tar member `extractfile` streaming assumes sequential access; "
              "sparse/device/special members are counted as nonregular and not content-scanned.")
    md.append("- Intentionally corrupt/misnamed nested fixtures (e.g. xz `bad-*.xz` test "
              "files, Elementary `mock-*.xcf.gz` images) count as nested errors; their raw "
              "member bytes were still content-scanned at the parent level.")
    md.append("- This scan establishes which strings/filenames are present in these "
              "GPL/source archives. It does not by itself prove a given binary/service "
              "is installed or enabled on the device (see inventory for what was/was not present).")
    (out_dir / "archive_scan_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=None,
                    help=f"directory containing top-level archives "
                         f"(default: <project>/{DEFAULT_ROOT_NAME})")
    ap.add_argument("--out", default=None,
                    help=f"output directory (default: <project>/{DEFAULT_OUT_NAME})")
    ap.add_argument("--only", default=None, help="fnmatch glob on archive filename (testing)")
    ap.add_argument("--max-file-bytes", type=int, default=256 * 1024 * 1024)
    ap.add_argument("--max-nested-bytes", type=int, default=64 * 1024 * 1024)
    ap.add_argument("--max-depth", type=int, default=2)
    ap.add_argument("--max-rpm-decompressed", type=int, default=512 * 1024 * 1024)
    ap.add_argument("--chunk-bytes", type=int, default=262144)
    ap.add_argument("--per-file-timeout", type=int, default=300,
                    help="cooperative deadline per 7z batch (seconds)")
    ap.add_argument("--max-by-member-rows", type=int, default=20000)
    args = ap.parse_args(argv)

    root = ((PROJECT_ROOT / DEFAULT_ROOT_NAME) if args.root is None
            else Path(args.root)).resolve()
    out_dir = ((PROJECT_ROOT / DEFAULT_OUT_NAME) if args.out is None
               else Path(args.out))
    if not root.is_dir():
        print(f"error: --root {root} is not a directory", file=sys.stderr)
        return 2
    root_label = display_root(root)
    paths = sorted(p for p in root.iterdir() if p.is_file())
    if args.only:
        paths = [p for p in paths if fnmatch.fnmatch(p.name, args.only)]
    scanner = Scanner(args)
    all_stats: list[Stats] = []
    for i, p in enumerate(paths, 1):
        t0 = time.monotonic()
        st = scanner.scan_top(root, p)
        all_stats.append(st)
        print(f"[{i}/{len(paths)}] {st.rel} [{st.format}] status={st.status} "
              f"members={st.members_seen} scanned_files={st.scanned_files} "
              f"nested={st.nested_scanned}/{st.nested_found} errors={st.errors} "
              f"({time.monotonic() - t0:.1f}s)", flush=True)
    write_outputs(scanner, all_stats, out_dir, args, root_label)
    print(f"done: {len(all_stats)} archives, {len(scanner.by_member_rows)} by-member hit rows "
          f"(cap_hit={scanner.by_member_cap_hit}) -> {out_dir}/", flush=True)
    print("note: pattern_hits_by_member.tsv is LOCAL-ONLY (contains raw source snippets; "
          "do not publish/commit/share).", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
