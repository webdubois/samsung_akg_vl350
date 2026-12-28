# Contributing to the VL350 / VL550 / soundbar Spotify Connect investigation

This is a public, privacy-first, evidence-only community investigation into native Spotify Connect behaviour on Samsung AKG VL350/VL550 speakers, with comparison reports from selected Samsung soundbars (HW-Q90R, HW-Q80R, HW-Q70R, HW-N950). Useful contributions are redacted observations (working or not), reproducible analysis, and public-safe vendor summaries. This is not a vendor support channel and does not promise a fix.

## Ground rules

- **Everything here is public.** Never post private data, raw logs, raw captures, payload dumps, or source snippets.
- **Separate observation from interpretation.** Include model, firmware build (or `unknown`), region/build when known, observation date/month, first failure date/month if known, and whether a result is point-in-time. Negative, empty, auth-gated, or inconclusive results are useful when labelled as such.
- **Distinguish native from external:** report the unit's built-in Spotify Connect separately from external receivers or bridges (for example Music Assistant, another streamer, TV, or phone). Soundbar comparison reports are welcome whether native Connect works or not; do not generalise soundbar behaviour to VL350/VL550 without evidence.
- **Never share:** speaker IP/MAC, serial, UDN, `user_identifier`, account/device IDs, SSIDs/BSSIDs, certificates, tokens, credentials, personal names/emails, or case/ticket numbers. Use `<SPEAKER_IP>`, `<redacted>`, and unit pseudonyms (Unit A/B). Redact screenshots (account names, emails, network names, QR codes).
- **Read-only and safe:** work only on your own devices and LAN. No firmware modification, repacking, flashing, or downgrading; no credential or authentication bypass; no writes to OCF security/provisioning/ACL resources; no state-changing playback, pairing, or provisioning commands; no connecting equipment to an unidentified rear `SERVICE` connector; no vulnerability exploitation. Stop if a request needs authentication, an interactive/negotiated session, credentials, or any workaround, and record only the redacted outcome.
- **Point-in-time and scoped:** test one awake unit at a time and do not generalise across units, boots, firmware builds, or regions. Presence in a content-provider catalogue is not proof that a Connect receiver is present, enabled, signed in, or supported.
- **License:** contributions are accepted under the repository's CC0-1.0 license (`LICENSE`).

## What stays local

`.gitignore` excludes local evidence and tooling state to reduce accidental staging. **Ignore rules are not a guarantee:** they do not encrypt, delete, redact, or protect local files, and can be bypassed by `git add -f`, archive tools, or other clients. Verify paths with `git check-ignore -v <path>` and inspect staged content before sharing.

| Local-only path / pattern | Why it stays out |
|---|---|
| `18_AV_HawkA_Tizen4.0/`, `vl350-firmware/`, source/firmware archives | Large vendor source and firmware inputs; not part of the public report. |
| `vl350-investigation/` | Live-probe scripts, service XML, and raw captures. |
| `*.pcap`, `*.pcapng`, `*.har`, `*.log`, capture/log/dump folders | Raw captures and logs can contain identifiers and payloads. Share redacted summaries only. |
| `opencode.jsonc`, `.opencode/`, editor folders | Local assistant/editor configuration. |
| `review/pattern_hits_by_member.tsv` | Per-member hits include source snippets. Public aggregates remain `review/archive_scan_summary.md` and `review/archive_inventory.tsv`. |
| `.env*`, keys, certificates, tokens, `__pycache__/`, `.cache/`, `node_modules/`, virtualenvs | Secrets and cache/build artifacts. |

**Intended public files** include `README.md`, `LICENSE`, `FINDINGS.md`, `SOURCE_RELEASE.md`, `spotify_investigation.md`, `CONTRIBUTING.md`, `.github/ISSUE_TEMPLATE/*.yml`, `review/*.md`, `review/archive_inventory.tsv`, and `tools/scan_archives.py`. Do not ignore them.

## How to contribute

Open an issue using the closest form:

- **Device report** — owners of VL350/VL550 speakers or the listed Samsung soundbars (HW-Q90R, HW-Q80R, HW-Q70R, HW-N950) reporting native status today (working or not), observation date/month, first failure if known, firmware or `unknown`, high-level network setup, and whether a positive-control or external receiver worked. Native Connect and external receivers must be reported separately. No logs or captures.
- **Technical investigation** — offline or read-only local findings with safe reproduction steps, a redacted result, and explicit limits.
- **Vendor response** — a public-safe summary of a Samsung, Spotify, retailer, or support statement. No personal data, case numbers, or raw correspondence.

For documentation or tooling changes, open a pull request that states the purpose, links only public evidence, and confirms what was validated offline. Do not attach raw evidence.

## Safe local reproducibility

- **Offline analysis:** clone this repository and keep local source/firmware in the ignored folders above. Never execute vendor code. The optional aggregate scan is read-only against local archives:
  `python3 tools/scan_archives.py --root 18_AV_HawkA_Tizen4.0 --out review`
  It writes `review/pattern_hits_by_member.tsv` locally (ignored); review `git status` and `git diff` before staging any regenerated public aggregate.
- **Read-only LAN checks:** use your own device and the plain-`GET` procedure in [`review/next-test.md`](review/next-test.md), keeping `SPEAKER_IP` local. One awake unit at a time; no `Set*`, pairing, provisioning, playback, or configuration changes. Keep raw responses and captures in ignored local folders. Record only method, HTTP status or error class, boot-relative timing, and a positive-control result if relevant.
- **Before sharing:** replace all identifiers with `<SPEAKER_IP>` / `<redacted>` and unit pseudonyms. Post only the minimal redacted summary. If in doubt, leave it out.

## Safe staging principles (explicit)

1. **Stage by explicit path only:** `git add CONTRIBUTING.md .github/ISSUE_TEMPLATE/device-report.yml` (or `git add -p`). Never use `git add -A`, `git add .`, or `git add -f`.
2. **Inspect before committing:** run `git status --short`, `git diff --cached --name-only`, and `git diff --cached`. Confirm only intended public files are staged and that no identifiers, raw logs/captures, source snippets, secrets, or large binaries appear.
3. **Verify local files stay ignored:** `git check-ignore -v <path>` for local evidence. Ignore rules reduce accidents but are not a guarantee, so always inspect the staged diff. If a local file was staged accidentally, unstage it with `git restore --staged <path>` and recheck `git status --short --ignored`.
4. **Never force-add ignored files** and never stage firmware, source archives, captures, `review/pattern_hits_by_member.tsv`, `opencode.jsonc`, or caches. If a secret was committed or pushed, treat it as a privacy incident: rotate/remove the secret and notify maintainers rather than relying on a later delete.
5. **Do not commit or push on behalf of someone else.** Keep changes small, public, and reviewable.
