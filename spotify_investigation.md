# Samsung VL350 native Spotify Connect investigation

**Last updated:** 28 December 2026 (initial report 18 November 2026) \
**Device under test:** Samsung VL350 / `WAH-VL350`  
**Reported firmware:** `VL350WWB-1005.1`  
**Platform reported by device:** Tizen 3.0 (`tizen30`)  
**Protocol version reported by device:** 2.3  
**Scope:** Determine why native Spotify Connect is not visible/usable, and assess whether firmware analysis can identify a way to restore it.

**In this note:** device and local API findings (§1–4); firmware package and MSD/TEE leads (§5–7); SERVICE/USB status (§8); network experiments and limits (§9); scope of work and next steps (§10–11); references.

## Executive summary

The VL350 has not been observed advertising the native Spotify Connect service (`_spotify-connect._tcp`) during normal boots, a verified WAN-blocked boot, or after SmartThings re-provisioning. During Spotify picker checks, the phone sent local discovery queries and another LAN device answered. SmartThings Services showed only TuneIn when checked successfully. An earlier local content-provider catalogue included Spotify, but that catalogue is a separate observation from the app's Services screen and the native Connect receiver.

The speaker exchanged data with Samsung services during normal boot and re-provisioning. Blocking `gpm.samsungqbe.com` for a cold boot, while Samsung time sync and IoT traffic continued to work, did not restore discovery. A later online baseline captured working `lcstg1` and `lcprd1` exchanges after the phone's first unanswered Spotify discovery query and immediately before firmware-update traffic. These results leave cached configuration, another dependency, and a local receiver startup failure open. The captures do not establish when or why the integration stopped working.

Firmware analysis remains blocked at the encrypted MSD11 model header. None of the 161 tested header/key combinations yielded a Tizen OUITH signature. The next priority is to identify the rear SERVICE connector and determine whether a documented interface can expose read-only startup logs.

VL350 and VL550 owners reported similar losses of Spotify Connect around March 2026. The reports document the symptoms and approximate timing. They do not establish a Samsung or Spotify service change. [Owner reports on Samsung Community](https://eu.community.samsung.com/t5/audio-video/samsung-akg-vl350-550-speakers-disappeared-from-spotify-connect/m-p/14765711/highlight/true)

## 1. Device identification

The active speaker's local information endpoint reported:

- Model: `WAH-VL350`
- Platform: `tizen30`
- Protocol version: `2.3`
- Firmware shown in SmartThings: `VL350WWB-1005.1`

The device exposed Samsung's local UIC/CPM service on TCP port `56001` during the observed session. Network listeners varied between scans and should not be treated as a fixed port map.

## 2. Spotify and content-provider findings

### 2.1 Samsung content-provider catalogue

A SmartThings phone-to-speaker session was captured on the local network. The session negotiates `2_AES_CBC` with `Connection: interactive` and `Key-Size: 128`; no generalisation about encryption of CPM payloads follows from that negotiation alone. In the verified response (frame 207, `2026-11-13T23:04:00.966332Z`), the XML body is directly readable in the TCP payload despite the `Encoding: aes128` header.

The speaker's HTTP response carries `Date: Fri, 13 Nov 2026 23:04:00 GMT` — the same second as the frame timestamp — and declares `Content-Length: 1042`; the actual body is 1042 bytes. It contains a `CpList` catalogue with exactly five complete `<cp>...</cp>` entries:

| Provider ID | Provider name | Reported `signinstatus` |
|---:|---|---:|
| 1 | Spotify | 0 |
| 2 | Deezer | 0 |
| 7 | BugsMusic | 0 |
| 19 | MelOn | 0 |
| 25 | TuneIn | 0 |

The response metadata reported `listtotalcount=25` and `listcount=25` despite only five `<cp>` elements with complete closing tags in the complete 1042-byte body; the discrepancy is in the response itself, not transcript truncation. `signinstatus=0` was observed for both Spotify and TuneIn, but its exact semantics have not been independently established.

This capture (13 November 2026) predates the newer runs in §9 (22–24 November 2026) and should not be read as their result. The frame and HTTP `Date` timestamps alone do not prove the speaker's boot time or clock state, nor the state of any Spotify Connect service at capture.

**Interpretation:** Spotify exists in the speaker's content-provider catalogue. That is evidence of a Spotify-related provider integration, not proof that the Spotify Connect receiver is present, enabled, signed in, functional, or currently supported by Spotify's service.

### 2.2 Spotify Connect discovery

`avahi-browse -rt _spotify-connect._tcp` did not show the VL350 during the observed scan. A third party smart speaker on the same LAN did appear as a positive control, confirming that the discovery command could see at least one Spotify Connect advertiser on the LAN.

In the 55-second discovery capture, Spotify Connect mDNS shows 18 IPv4 and 18 IPv6 query frames and 17 IPv4 and 16 IPv6 response frames. All responses come from a single MAC different from the speaker MAC in frame 207 of the 13 November catalogue capture; the response TXT record `CPath=/spotifyConnect` belongs to that responding control device only. In the same capture the speaker sent 19 UDP packets to BSDP port 15600, 28 ARP packets, and no mDNS. Seeing the multicast queries and the control's responses in the capture does not prove the multicast queries were delivered to, or received by, the speaker.

**Interpretation:** The speaker was not observed advertising `_spotify-connect._tcp` at that time. This does not distinguish between a missing component, a disabled/stopped service, a startup/configuration fault, network-interface behaviour, or a service that only advertises in a particular state.

### 2.3 SSDP / UPnP

M-SEARCH probes were made for `ssdp:all`, root devices, MediaRenderer, AVTransport, ConnectionManager, RenderingControl and Samsung RemoteControlReceiver targets. No response from the active VL350 was observed during those tests.

The speaker did expose Samsung AllShare / UPnP-related resources on other ports during separate scans, including AVTransport and related service descriptions. The AVTransport description includes operations such as Play, Stop, Next, Previous, SetAVTransportURI, GetMediaInfo, GetTransportInfo and GetPositionInfo. No state-changing AVTransport command was used as part of this investigation.

### 2.4 SmartThings and local APIs

The speaker's UIC `MainInfo` response identified `WAH-VL350`, `tizen30` and protocol `2.3`. Feature information included `musiccontentsprovider=1`, `wifidlna=1` and `dmr=1`.

The `GetAvSourceAll` response contained only a virtual TV placeholder rather than a meaningful external source list.

Guessed paths such as `/cpath`, `/zeroconf` and `/spotifyConnect` returned 404 or empty responses. These path guesses are not evidence that the underlying services do not exist.

## 3. OCF / CoAP observations

The speaker exposed OCF CoAP-over-TCP/TLS endpoints during testing. Its TLS certificate identified it as a 2017 NetSpeaker OCF device. TLS 1.2 with ECDSA P-256 and `ECDHE-ECDSA-AES128-GCM-SHA256` was observed; the server sent a TLS `CertificateRequest` during tested handshakes.

An anonymous GET of `/oic/res` returned a CBOR resource directory, including OCF security resources and Samsung audio resources. Direct GET requests to Samsung audio resources such as `audioplayerFeature`, `feature`, `audioplayerErr`, `musicinfo`, `audioplayer`, `audioplayerMetadata` and `versionInfo` returned `4.01 Unauthorized`.

**Interpretation:** Discovery is possible, but the tested client did not possess the identity/authorization required to read the protected resources. The 4.01 responses do not prove that the resources are absent. No writes were attempted against `/oic/sec/doxm`, `/oic/sec/pstat`, `/oic/sec/acl2` or any speaker resource.

## 4. Debug interface observation

A TCP connect scan of port `26101` on the active speaker reported `closed` at the time of the scan. The analysis host did not have the `sdb` command available (`command -v sdb` returned no path).

**Interpretation:** No listener was detected on TCP/26101 during that scan. This does not rule out a disabled debug interface, a different port, a USB service connection, or a physical service interface.

## 5. Official firmware package and file integrity

Samsung's VL350 support page lists:

- File: `WAM-HKA17WWC.zip`
- Description: `Upgrade File (USB type)`
- Version: `1005.1`
- Listed modification date: 12 May 2018
- Listed size: approximately 405.31 MB

The package downloaded for analysis had these local measurements:

| File | Size | SHA-256 |
|---|---:|---|
| `WAM-HKA17WWC.zip` | 424,995,147 bytes | `e084891951a9deee44490282108d5f147ecc55a73dae57a0dc43c13a8ec93436` |
| extracted `image/upgrade.msd` | 424,926,033 bytes | `5a84740be407f8de1e7d49346547234378083df946e019c02802d21013f56340` |

The `.msd` file begins with `MSDU11(`. The unixtract parser identified eight sections and seven 3,608-byte model-header records. The selected header for the package name was `WAM-HKA17WWC`.

### 5.1 Header layout

Each of the seven headers has the same observed layout:

- 8-byte prefix beginning `fb4467ab` (the final four bytes differ per header)
- `Salted__` marker at byte offset 8 within the header record
- 8-byte salt
- 3,584-byte ciphertext region

The seven header record offsets in the `.msd` file were 361, 3,969, 7,577, 11,185, 14,793, 18,401 and 22,009.

### 5.2 Payload sections

The parser reported these sections (offsets are relative to the start of `upgrade.msd`):

| Section | Offset | Size (bytes) | Shannon entropy reported |
|---:|---:|---:|---:|
| 1 | 25,617 | 2,088,976 | 7.9999 bits/byte |
| 2 | 2,114,593 | 2,088,976 | 7.9999 bits/byte |
| 3 | 4,203,569 | 6,415,056 | 8.0000 bits/byte |
| 4 | 10,618,625 | 16 | 4.0000 bits/byte |
| 5 | 10,618,641 | 516,112 | 7.9996 bits/byte |
| 6 | 11,134,753 | 412,749,840 | 8.0000 bits/byte |
| 7 | 423,884,593 | 1,040,400 | 7.9998 bits/byte |
| 8 | 424,924,993 | 1,040 | 7.8049 bits/byte |

All eight section sizes are multiples of 16 bytes. `file` classified two sections as unrelated file types, but those detections are treated as false-positive magic matches because the data has near-maximum entropy. `binwalk` did not identify recognised embedded formats in sections 6 or 8.

**Interpretation:** The measurements are compatible with encrypted or otherwise high-entropy payloads. They do not, on their own, establish the cipher, encryption mode, or whether every section is encrypted. Section 4 is only 16 bytes long, so its entropy estimate is not statistically meaningful as a randomness test.

## 6. MSD11 decryption investigation

The `unixtract` parser loads its named key collections from `src/keys.ukf`. Its MSD11 collection contains 21 named entries, each with one key byte sequence. The MSD11 decoder selects the first byte sequence from each entry.

The original unixtract extraction attempt failed with:

```text
No matching key found!
```

A diagnostic test then tried the 21 MSD11 keys against all seven header records: 147 header/key combinations. It decrypted with no padding removal and searched the plaintext for the Tizen Software Upgrade Tree Binary Format v1.8 and v1.9 signatures anywhere in the output. No match was found.

A second test added two further 2015 AES-128 candidates (`T-HKM` and `T-HKP`) against all seven headers: 14 more combinations. No match was found.

**Total:** 161 tested header/key combinations, with no OUITH signature found.

The public `bugficks/msddecrypt` reference implementation is relevant because it documents the `MSDU11` container, searches each header for `Salted__`, and tests key candidates across headers. Its software AES path uses AES-128-CBC with the raw key bytes and `MD5(salt)` as the IV, without PKCS#7 unpadding. The reference project is described as a Samsung TV Tizen firmware decryptor; compatibility with the VL350's WAM package is not guaranteed. It also contains an optional TrustZone-backed SWU client path. The newer 32-byte AES-256 key derivation in unixtract is not validated by that reference's AES-128 software path.

**Interpretation:** The available key set and the tested derivations have not yielded a valid header. Likely explanations include a package/model-specific key not present in the tested collections, a different SWU/TEE passphrase arrangement, or an unrecognised format/derivation difference. The tests do not establish that the firmware is corrupt.

## 7. TEE / SWU lead

The reference `msddecrypt` source includes an optional TrustZone client using a TEE command named `CMD_SWU_PASSPHRASE`, and reads `/usr/share/org.tizen.tv.swu/itemsAESPassphraseEncrypted.txt`. Its software fallback performs AES-128-CBC as described above.

This is a useful lead, not a confirmed VL350 capability. The reference implementation targets Samsung Tizen TVs; no evidence has yet established that this exact speaker firmware contains the same TEE trusted application, service, encrypted passphrase file, or compatible interface. Confirming it would require legitimate read-only access to the speaker's own operating environment.

## 8. SERVICE connector and USB status

The VL350 manual labels a rear connector `SERVICE` and says it is used by a service engineer to update speaker firmware. Samsung's support page separately labels the downloadable firmware package as an `Upgrade File (USB type)`.

The SERVICE connector has **not** yet been tested from Linux. Its physical connector type, pinout, electrical interface and USB enumeration behaviour are unverified. The official wording does not establish that the SERVICE connector is a standard USB device port. Do not infer Micro-USB from the name `SERVICE`, and do not connect an unknown connector to a PC before identifying it physically.

## 9. Network experiments, 22–24 November 2026

Captures were taken on the LAN bridge and filtered for the speaker's MAC address plus LAN mDNS. The same VL350 was observed at boot and while the phone opened SmartThings Services or the Spotify device picker. Spotify discovery was attributed by source MAC. During the later runs, Music Assistant announced a Spotify Connect service from its own host and provided a positive control for local mDNS visibility. Raw captures remain local and private.

| Experiment | Verified result | Interpretation |
|---|---|---|
| Online cold boot and WAN restored | SmartThings Services showed only TuneIn. Spotify's picker did not show the VL350. The online capture showed successful Samsung time, CDN, IoT, and `gpm` exchanges. The initial WAN-restored run was observed in the apps only. | The speaker had internet connectivity and the phone could discover other Connect devices. |
| First attempted full WAN block | SmartThings showed the VL350 as offline and the diagnostic was abandoned. The packet capture still showed successful public HTTP and TLS exchanges from the speaker, including Samsung IoT. | Excluded as a WAN-isolation test. The first zone-based firewall rule did not match the observed traffic. |
| Verified full WAN block | A temporary rule in the router's forwarding path dropped WAN-bound packets from the speaker. During the 5 minute 53 second capture, no new public TCP connection completed and no public NTP reply was observed. The VL350 reset inbound packets on public TCP flows whose handshakes did not appear in the capture. The phone could still exchange local SmartThings traffic on TCP 56001. The phone's Spotify discovery queries got no response from the VL350. | Removing access to all cloud services did not restore local discovery. This also blocked time sync, so the run cannot isolate a single dependency. |
| SmartThings re-provisioning | The speaker was removed and added again over Wi-Fi with WAN available. The capture showed a new DHCP lease, a successful Samsung CDN check, and encrypted exchanges with `ocfclientcon-shard-eu02-euwest1.samsungiotcloud.com`. Services showed only TuneIn. A separate Spotify picker capture showed queries and a Music Assistant reply, with no VL350 reply. | Re-provisioning did not restore discovery during either observation window. A 2 minute 18 second gap between captures leaves any transient announcement in that interval unobserved. |
| `gpm.samsungqbe.com` reachable, blocked, and restored | The speaker exchanged TLS application data with `gpm` in both online controls. In the blocked boot, a speaker-only DNS override returned `NXDOMAIN` for that hostname. Samsung time sync still returned HTTP 200 and Samsung IoT still exchanged TLS application data. Spotify was absent in both apps throughout and the VL350 sent no Connect advertisement. | A successful live `gpm` response on each boot is unnecessary for the speaker to remain silent. An initial IP-only attempt was excluded because DNS returned different addresses and the speaker reached the endpoint. The temporary rules and resolver were removed after testing. |
| Extended online `lc` baseline | The capture covered 8 minutes 14 seconds after DHCP. Services showed only TuneIn, and the Spotify picker did not show the VL350. At +4:18 the phone began querying for Spotify Connect. At +5:03 the speaker received encrypted responses from `lcstg1.samsungcloudsolution.net` and `lcprd1.samsungcloudsolution.net`. It then contacted Samsung OTN hosts and, about six seconds after the first `lc` lookup, fetched `OUITHeaders.dat` for the VL350 update package over HTTP. | Discovery was already absent before those `lc` exchanges on this boot. Earlier captures showed variable timing, including one `lcstg1` query within two seconds of DHCP. The subsequent SmartThings firmware screen reported no available updates and offered no manual check button. The capture does not establish what triggered the check. No `lc` block was run. |

### 9.1 Visible payloads and limits

- The plaintext Samsung `/openapi/timesync` response contained timestamp data. The CDN's `/Public/network/files/check.xml` returned `<rsp>ok</rsp>`. Neither visible body contained a Spotify flag.
- The firmware CDN returned `OUITHeaders.dat` over HTTP with an encrypted body beginning `Salted__`. This confirmed an update-header fetch, without revealing its contents.
- The `gpm`, `lc`, and Samsung IoT application exchanges were encrypted. The IoT server requested a client certificate, and the speaker supplied one. The captures establish reachability and ordering, but do not reveal the server's application decisions.
- The speaker contacted Deezer and RadioTime around some SmartThings Services interactions even though the app displayed only TuneIn. Outbound requests alone cannot establish the visible catalogue or prove that an individual provider is usable.

## 10. Scope of work performed

- No firmware image has been modified, repacked or flashed.
- A speaker was re-provisioned in SmartThings. The VL350 manual documents Wi-Fi setup using the rear CONNECT button and describes the RESET button as a power cycle. A full factory reset has not been verified.
- No direct writes were made to OCF ownership, provisioning, security or ACL resources. The speaker was re-registered through SmartThings.
- No `SetAVTransportURI` or other disruptive playback command has been issued.
- No successful shell or SDB session has been established.
- The USB/service connector has not yet been connected to a host PC.
- No native Spotify Connect fix has been demonstrated.

## 11. Recommended next steps

Living prioritised backlog, consolidating this section with
[`review/next-test.md`](review/next-test.md) and
[`review/discovery.md`](review/discovery.md) /
[`review/hardware.md`](review/hardware.md), with outcomes/decision logic
and privacy/safety rules for each item: **[`review/deferred-investigations.md`](review/deferred-investigations.md)**
(all items deferred until device access and their stated gates).

1. **Identify the SERVICE connector and the speaker's hardware revision.** Compare the physical connector with the manual and available service documentation. Establish the electrical interface before connecting equipment.
2. **Check for a documented read-only diagnostic interface.** If supported, capture startup logs and look for evidence that the native Spotify receiver starts, exits, or is skipped. A documented USB device interface can first be checked with host enumeration and driver binding.
3. **If read-only system access is available, inspect the receiver and its configuration.** Record the service state and any startup errors before changing settings. The SWU and TEE leads remain separate firmware-analysis questions.
4. **Use the extended online capture as the baseline if testing the `lc` pair.** Block only those hostnames for the test speaker, leave time sync and Samsung IoT reachable, and verify the intervention in the capture. Compare the speaker's mDNS behavior before and after the usual update-check window. A discovery change would justify narrowing the test to an individual endpoint.
5. **Seek vendor confirmation or a working comparison unit if available.** A confirmed working VL350 or VL550 would provide a reference boot and discovery trace. A vendor answer about whether the embedded integration was retired would clarify the feasibility of native restoration.

## References

- [Samsung UK VL350 support page — firmware and manuals](https://www.samsung.com/uk/support/model/VL350/XE/). It lists `WAM-HKA17WWC.zip`, USB-type upgrade file version `1005.1`, and the VL350 manuals.
- [Samsung VL350 user manual, rear-panel SERVICE jack description](https://manualsdump.com/en/manuals/samsung-vl350-xe-vl550-xe-vl351-xe-vl551-xe/369169/10). Third-party manual mirror; the manual describes the SERVICE jack as for firmware updates by a service engineer.
- [bugficks/msddecrypt repository](https://github.com/bugficks/msddecrypt) — Samsung TV Tizen MSD firmware decryptor reference.
- [bugficks `msddecrypt.py`](https://raw.githubusercontent.com/bugficks/msddecrypt/master/src/msddecrypt.py) — header/key iteration and OUITH signature search.
- [bugficks `swu.py`](https://raw.githubusercontent.com/bugficks/msddecrypt/master/src/samygo/swu.py) — TrustZone client, `CMD_SWU_PASSPHRASE` and software AES fallback.
