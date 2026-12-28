# Next test — optional user-run read-only WAM comparison

**Scope.** Optional, user-run only, on your own LAN. This note was prepared
without contacting any device. Test **one awake unit at a time** and leave
the other unit untouched. Plain `GET` requests only: no `Set*` methods, no
playback, pairing, provisioning, or configuration changes.

## Commands (port 56001, as observed on VL350)

Keep the speaker address local — do not share it, or any MAC, `user_identifier`,
UDN, serial, or other ID from responses (replace with
`<SPEAKER_IP>`/`<redacted>` before sharing anything):

```sh
export SPEAKER_IP='<your-speaker-ip>'   # local only, do not share

# Control: plain GET, expect a normal readable response if this path works
curl --noproxy '*' -G --connect-timeout 3 --max-time 5 -sS \
  "http://$SPEAKER_IP:56001/UIC" \
  --data-urlencode 'cmd=<name>GetMainInfo</name>'

# Spotify, then TuneIn, content-provider info (one request at a time)
curl --noproxy '*' -G --connect-timeout 3 --max-time 5 -sS \
  "http://$SPEAKER_IP:56001/CPM" \
  --data-urlencode 'cmd=<name>GetCpInfo</name><p type="str" name="cpname" val="Spotify"/>'

curl --noproxy '*' -G --connect-timeout 3 --max-time 5 -sS \
  "http://$SPEAKER_IP:56001/CPM" \
  --data-urlencode 'cmd=<name>GetCpInfo</name><p type="str" name="cpname" val="TuneIn"/>'

# Optional, only if the plain GETs above worked: catalogue list
curl --noproxy '*' -G --connect-timeout 3 --max-time 5 -sS \
  "http://$SPEAKER_IP:56001/CPM" \
  --data-urlencode 'cmd=<name>GetCpList</name><p type="dec" name="liststartindex" val="0"/><p type="dec" name="listcount" val="20"/>'
```

**Source and caveat.** `GetCpInfo`/`GetCpList` are methods 10/11 in
[bacl/WAM_API_DOC `API_Methods.md`](https://github.com/bacl/WAM_API_DOC/blob/master/API_Methods.md)
(the doc's examples use `/CPM` on port 55001 for other WAM models). They are
**not proven on VL350** — path, port, parameters, and responses may differ.

**Stop conditions.** If any request needs authentication, an interactive/
negotiated session, credentials, or a workaround of any kind, stop there:
record only the redacted outcome (method, HTTP status, timeout/error class)
and do not retry with alternate protocols or headers.

## How to interpret the results

- `GetMainInfo` succeeding only shows the plain-GET path answered at that
  moment. It proves nothing about a Spotify Connect receiver.
- `GetCpInfo`/`GetCpList` results describe the content-provider catalogue
  view only. Presence of Spotify, and any `signinstatus` value (whose
  semantics are unestablished), is not proof the Connect receiver is present,
  enabled, signed in, functional, or currently supported.
- Empty, error, auth, or interactive responses are inconclusive for that
  method — they may reflect model/path/port differences, the unit not being
  awake/on-LAN, or an auth-gated endpoint. Record them as such, not as
  evidence for or against receiver support.
- Results are point-in-time for one awake unit. Do not generalise to the
  other unit, another boot, firmware build, or region without a separate,
  sequential run.

## Recommended follow-up evidence

1. **Same-LAN capture with a working control:** capture `_spotify-connect._tcp`
   mDNS on the same LAN while the tested unit is awake, with a known-working
   Connect device answering as positive control. Note the known limit: seeing
   queries and control responses in a capture does not by itself prove the
   multicast queries were delivered to, or received by, the speaker.
2. **Documented startup logs:** obtain logs only via a documented interface
   or vendor log-export route. Do not guess at or connect to an unidentified
   SERVICE connector.
3. **Current-requirements benchmark:** Spotify's current
   [technical requirements](https://developer.spotify.com/business/documentation/commercial-hardware/implementation/requirements/technical)
   state the ZeroConf discovery mechanism must always be active whenever the
   target device is running. That is a current partner requirement — a useful
   benchmark for a healthy present-day integration, not proof of what the
   legacy VL350 integration was required or able to do, nor of why it is
   silent now.

## Vendor ask (template)

> For this exact model, firmware build, and region/build `ZF`: does this
> unit's build include Spotify Connect receiver support, and if so which
> receiver/eSDK version? Has that support been retired or disabled (firmware
> or server-side), and if so when? Is there a documented log-export /
> diagnostic capture route I can use to provide startup logs? If the receiver
> should advertise while awake, what documented condition or user action
> controls that?
