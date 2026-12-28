# Archive inventory & targeted pattern scan — summary

- Generated (UTC): 2026-12-28T13:46:08+00:00
- Scope: `18_AV_HawkA_Tizen4.0` (105 top-level archives, 620231725 bytes compressed)
- Script: `tools/scan_archives.py` (offline; Python 3.10+ stdlib + system `7z` CLI for `.7z` listing/streaming only; optional `compression.zstd` for zstd streams; rerun to reproduce — hashes/counts are deterministic, only this timestamp changes)
- Caps: per-member content ≤ 268435456 B scanned; nested archives buffered/expanded only if ≤ 67108864 B and depth ≤ 2; RPM decompressed payload ≤ 536870912 B; cooperative per-7z-batch deadline 300s
- Safety/limits: originals are read-only and never modified; no archive member or vendor code is executed. zip/tar/rpm are parsed in-process; top-level 7z is listed/streamed in place via `7z l` and `7z x -so` (stdout, no extraction); nested 7z is staged in a private TemporaryDirectory; RPM payloads are decompressed into memory up to the cap. The `7z` binary is an external prerequisite and is not sandboxed; caps/deadline bound resource use but are not a security sandbox, and only 7z batch streaming is time-bounded.
- Publication outputs: `archive_inventory.tsv` (per-archive coverage/hashes) and `archive_scan_summary.md` (this file).
- LOCAL-ONLY working file (do NOT publish/commit/share; colleagues should ignore it): `pattern_hits_by_member.tsv` contains per-member hits plus raw source snippets/excerpts. Aggregate counts in this summary are sufficient for publication.

## Coverage

- Archives ok: 103/105; partial: 2 (`ok` = all regular members scanned within caps and nested archives resolved; `partial` = errors, truncation, encrypted/too-large skips, or unresolved nested archives; nonregular entries such as links/devices are skipped by design)
- Formats: 7z×2, rpm(src cpio gzip)×3, tar×7, tar.gz×67, zip×26
- Members seen (all depths): 174810; regular files: 158529; dirs: 12689; other types (links/devices/...): 3592
- Files content-scanned: 158529 (2325089195 bytes scanned)
- Skipped: too-large 0, nonregular 3592, encrypted 0, truncated 0, member errors 0
- Nested archives: found 459, scanned 418, errors 41; max depth seen 2

Partial archives (see inventory notes; notes are capped at 8 per archive):
  - `18_AV_HawkA_Tizen4.0/Elementary.tar.gz` [tar.gz]: nested gzip error at TIZEN_3.0/[MAIN2017]/[PROD2017_Prj]/[FET]/[IMPORT]/platform/upstream/elementary/data/themes/orig/mock-15.xcf.gz: BadGzipFile("Not a gzipped file (b'c\\x94')"); nested gzip error at TIZEN_3.0/[MAIN2017]/[PROD2017_Prj]/[FET]/[IMPORT]/platform/upstream/elementary/data/themes/orig/mock-18.xcf.gz: BadGzipFile("Not a gzipped file (b'}\\xe0')"); nested gzip error at TIZEN_3.0/[MAIN2017]/[PROD2017_Prj]/[FET]/[IMPORT]/platform/upstream/elementary/data/themes/orig/mock-01.xcf.gz: BadGzipFile("Not a gzipped file (b'k\\xa9')")
  - `18_AV_HawkA_Tizen4.0/xz.tar.gz` [tar.gz]: nested xz error at TIZEN_3.0/[MAIN2017]/[BASE2017_Prj]/[INT]/platform/upstream/xz/tests/files/bad-1-block_header-4.xz: LZMAError('Corrupt input data'); nested xz error at TIZEN_3.0/[MAIN2017]/[BASE2017_Prj]/[INT]/platform/upstream/xz/tests/files/bad-1-stream_flags-1.xz: LZMAError('Corrupt input data'); nested xz error at TIZEN_3.0/[MAIN2017]/[BASE2017_Prj]/[INT]/platform/upstream/xz/tests/files/bad-2-index-2.xz: LZMAError('Corrupt input data'); nested xz error at TIZEN_3.0/[MAIN2017]/[BASE2017_Prj]/[INT]/platform/upstream/xz/tests/files/bad-1-block_header-6.xz: LZMAError('Corrupt input data'); nested xz error at TIZEN_3.0/[MAIN2017]/[BASE2017_Prj]/[INT]/platform/upstream/xz/tests/files/bad-0-empty-truncated.xz: EOFError('Compressed file ended before the end-of-stream mar; nested xz error at TIZEN_3.0/[MAIN2017]/[BASE2017_Prj]/[INT]/platform/upstream/xz/tests/files/bad-1-stream_flags-3.xz: LZMAError('Corrupt input data'); nested xz error at TIZEN_3.0/[MAIN2017]/[BASE2017_Prj]/[INT]/platform/upstream/xz/tests/files/bad-1-lzma2-8.xz: LZMAError('Corrupt input data'); nested xz error at TIZEN_3.0/[MAIN2017]/[BASE2017_Prj]/[INT]/platform/upstream/xz/tests/files/bad-1-lzma2-1.xz: LZMAError('Corrupt input data')

## Pattern hits (strong terms; content + filename)

| term | source | archives affected | member hits | occurrences in scanned portions |
|---|---|---:|---:|---:|
| `cpinfo` | content | 10 | 32 | 157 |
| `cplist` | content | 3 | 4 | 10 |
| `cpm` | filename-only-weak | 1 | 33 | 33 |
| `getcpinfo` | content | 4 | 4 | 11 |
| `tunein` | content | 1 | 1 | 1 |
| `uic` | filename-only-weak | 1 | 2 | 2 |

Archives affected per key term:
- `spotify`: none
- `_spotify-connect`: none
- `getcpinfo`: `18_AV_HawkA_Tizen4.0/clutter.zip`, `18_AV_HawkA_Tizen4.0/glib.tar.gz`, `18_AV_HawkA_Tizen4.0/pkg-config.tar.gz`, `18_AV_HawkA_Tizen4.0/vim.tar.gz`
- `cplist`: `18_AV_HawkA_Tizen4.0/libwebsockets.tar.gz`, `18_AV_HawkA_Tizen4.0/linux-4.1.10.tgz`, `18_AV_HawkA_Tizen4.0/vim.tar.gz`
- `cpinfo`: `18_AV_HawkA_Tizen4.0/clutter.zip`, `18_AV_HawkA_Tizen4.0/connman.zip`, `18_AV_HawkA_Tizen4.0/dnsmasq.zip`, `18_AV_HawkA_Tizen4.0/glib.tar.gz`, `18_AV_HawkA_Tizen4.0/iproute2.zip`, `18_AV_HawkA_Tizen4.0/linaro-glibc.tgz`, `18_AV_HawkA_Tizen4.0/linux-4.1.10.tgz`, `18_AV_HawkA_Tizen4.0/pkg-config.tar.gz`, `18_AV_HawkA_Tizen4.0/vim.tar.gz`, `18_AV_HawkA_Tizen4.0/wlan_KO.tar.gz`
- `vl350`: none
- `vl550`: none
- `wah-vl`: none
- `hw-q90r`: none
- `wam-hka17`: none

Notes on terms: `_spotify-connect` ⊂ `spotify` counts; `getcpinfo` ⊂ `cpinfo` counts. `deezer`/`tunein`/`signinstatus`/`musiccontentsprovider`/`contentprovider` are Samsung-provider-catalogue context terms. Generic `uic`/`cpm`/`provider`/`samsung` substrings were not content-searched (false-positive prone); `uic`/`cpm` were filename-searched only (`filename-only-weak` rows).

## Limitations

- Byte-wise ASCII search (case-insensitive). UTF-16LE-encoded strings, strings split by compression/encryption inside other containers, and obfuscated/encoded text are not detected. Encrypted members are counted, not decrypted.
- Content beyond per-member caps was not scanned (see inventory `skipped_too_large`/`truncated` and notes ranges); filename hits were still recorded.
- Occurrence counts cover scanned portions only and de-duplicate chunk-boundary overlaps by end-position; they are evidence of presence, not exhaustive string counts.
- 7z members are streamed in batches via one `7z x -so` invocation per 256 members, sliced by declared sizes (archive order) and verified against listing CRC32s (stderr discarded; failures via exit code/size/CRC mismatch). The per-batch deadline is enforced while waiting on stdout and process exit; other container scans rely on byte caps, not wall-clock timeouts. RPM payloads use a pure-Python newc-cpio parser (hardlinked entries with zero data appear empty). Nested zstd depends on Python's `compression.zstd` availability.
- Tar member `extractfile` streaming assumes sequential access; sparse/device/special members are counted as nonregular and not content-scanned.
- Intentionally corrupt/misnamed nested fixtures (e.g. xz `bad-*.xz` test files, Elementary `mock-*.xcf.gz` images) count as nested errors; their raw member bytes were still content-scanned at the parent level.
- This scan establishes which strings/filenames are present in these GPL/source archives. It does not by itself prove a given binary/service is installed or enabled on the device (see inventory for what was/was not present).
