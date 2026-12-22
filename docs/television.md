# Direct LG television control

The `tv` command controls a bound physical LG webOS television independently of
its OttPlay page. It can read and change **system volume**, wake or switch off
the television, and open the configured OttPlay application or web address,
or another installed application selected from an administrator-owned allowlist.
The controller connects directly to webOS first. An explicitly configured Home
Assistant integration is a fallback.

The existing player commands retain their meanings. `ott l v 25` changes player
volume, `ott l standby` stops the player, `ott l go` wakes the player, and
`ott l restart` reloads its page. Use `ott l tv volume 25`, `ott l tv off` and
`ott l tv go` for the corresponding physical television operations.

## Commands

`l` and `lg2` below are ordinary saved player aliases. Bind their underlying
device IDs to their respective televisions on the controller.

```sh
ott l tv                       # read television state
ott lg2 tv status              # explicit form
ott l tv volume                # read state, including system volume
ott l tv volume 25             # set system volume to 25%
ott l tv volume +5             # increase system volume by 5 percentage points
ott l tv volume -5             # decrease it by 5 percentage points
ott l tv mute on
ott l tv mute off
ott l tv backlight               # read OLED light level (0..100)
ott l tv backlight 40            # set OLED backlight to 40%
ott l tv backlight +5            # increase OLED backlight by 5 points
ott l tv backlight -5            # decrease OLED backlight by 5 points
ott l tv on                    # wake the TV without launching an app
ott l tv wake                  # alias for tv on
ott l tv off                   # switch off the physical television
ott l tv launch                # open its configured app/URL while it is awake
ott -t 60 l tv go               # wake, wait for direct control, then open OttPlay
ott -t 60 lg2 tv start          # alias for tv go
ott -t 90 lg2 tv go plex        # wake and open the configured Plex app alias
ott lg2 tv launch plex          # open that app on an already-awake TV
ott l tv apps                  # list applications reported by webOS
ott l tv app OTTPlay           # open any installed app by title, ID or alias
ott l tv app cdp-30            # open an app by its exact ID
ott l tv inputs                # list external inputs (HDMI1, ...)
ott l tv input hdmi1           # switch to an external input by label or ID
ott l tv channels              # list system TV channels (ID, number, name)
ott l tv channel               # read the currently tuned system channel
ott l tv program               # read its current programme, if supplied by the TV
ott l tv program CHANNEL_ID    # read only if this is still the current channel
ott l tv tune CHANNEL_ID       # select an opaque ID from tv channels
ott l tv tune-number 100       # explicit regional LG Channels / FAST number
ott -t 60 l tv pair             # accept the connection prompt on this TV
ott l tv --help                # local help; no credentials or connection needed
ott -j l tv status             # validated JSON, including the selected transport
```

Absolute volume values are integers from 0 through 100. Relative changes are
nonzero integers from -100 through +100. Mute uses an explicit `on` or `off`;
there is no ambiguous toggle command. TV operations accept `--timeout` from 1
through 120 seconds, applied separately to each group member. Pairing may need
`-t 60`. For a slow cold boot, use `ott -t 90 lg2 tv go` so readiness and app
launch share a sufficient bounded budget. An accepted app launch does not
confirm playback: after the TV has finished starting, read `ott lg2 tv status`
for physical TV state and `ott lg2` for the player. Do not replay `go` merely
because its receipt was accepted rather than confirmed.

All ordinary player groups work with TV commands:

```sh
ott l,lg2 tv volume 20
ott l,lg2 tv off
ott group set televisions l,lg2
ott -t 60 televisions tv go
```

Each distinct player ID is attempted once, in order. One failure does not stop
the other members. Pair televisions individually: a multi-device `tv pair` is
rejected before sending anything. The CLI does not roll back successful group
members or repeat uncertain requests.

When a television binding exists, the ordinary `ott l` overview prints the TV
commands before querying the player. This help remains visible if the OttPlay
page is disconnected. `ott l tv status` bypasses the page entirely.

## Applications and external inputs

`tv app NAME` opens any installed application reported by `tv apps`. The
selector matches an exact app ID, an ID or title case-insensitively, or a
title with spaces and punctuation ignored, for example `ott l tv app plex`,
`ott l tv app OTTPlay`, `ott l tv app "Prime Video"`. Configured `app_aliases`
still work for `tv launch` and `tv go`. An ambiguous selector returns
`app_ambiguous`; an unknown one returns `app_not_configured` without launching
anything. The launched app ID is read back: a matching foreground app is
`confirmed`, otherwise the result is `accepted`.

`tv inputs` lists the external inputs reported by the television. `tv input
NAME` switches to one by ID or label, ignoring case and separators, for example
`hdmi1`, `HDMI_1` or `HDMI 1`. Switching is `accepted`; it is not observed.
Home Assistant fallback does not implement app or input selection.

## OLED backlight

`tv backlight` reads and changes the `picture` category `backlight` value
(OLED light) through the webOS settings service. Values are integers from 0
through 100; relative changes are nonzero integers from -100 through +100 and
are clamped to 0..100. The controller first tries a direct
`settings/getSystemSettings` / `settings/setSystemSettings` call. When the
television rejects the direct write because the pairing lacks
`WRITE_SETTINGS`, the controller retries once through
`system.notifications/createAlert` and `system.notifications/closeAlert`,
which makes the television run the same luna
`com.webos.settingsservice/setSystemSettings` call with its own permissions.
The registration manifest includes `READ_SETTINGS`, `WRITE_NOTIFICATION_ALERT`
and `WRITE_NOTIFICATION_TOAST` for these calls. webOS re-evaluates the manifest
on every registration, so existing pairing keys keep working without a new
on-screen prompt. The resulting level is read back and polled briefly: a
matching level is `confirmed`, and a read-back that still differs is `accepted`.
Home Assistant fallback does not implement backlight.

## System tuner and LG Channels

The channel commands control the television's **system TV source**, not an M3U
provider or the OttPlay decoder. `tv channels` lists what that particular TV
reports. Tune using its returned `id`; a displayed channel number is not a
portable identity. The ID may change after a retune or region change, so obtain
a fresh list instead of replaying a stale catalogue.

`tv tune-number NUMBER` is an explicit fallback for regional LG Channels/FAST
services. It sends `channelMode: Terrestrial` and the supplied number, without
inventing a stream URL. Valid numbers have one to eight digits and optionally a
`.` or `-` followed by one to eight digits. The number depends on the TV's region
and installed services; this route does not guarantee that all LG Channels are
listed or playable on every model. `tv tune` accepts a single opaque channel ID,
including IDs containing spaces when shell-quoted.

A successful selection can be `accepted` while tuning is still in progress. Only
an observed matching current channel yields `confirmed`; this does not prove
that a broadcast signal, decoded video or audio is present. Check `tv channel`
after an accepted receipt. The controller never repeats a potentially applied
tune and never substitutes a different channel after failure. Channel commands
use direct webOS control; they are not translated into arbitrary Home Assistant
service calls when direct control is unavailable.

`tv program` requests the **current** system programme. `tv program CHANNEL_ID`
first checks that this channel is currently tuned; it does not select it or
provide a full guide for all channels. Missing programme details remain missing.
Empty channel lists can mean that no broadcast channels were scanned, rather
than that the API is unsupported. No archive, seek, raw tuner/FAST stream URL or
full EPG availability is implied by this interface.

### Channel permission and player integration

Channel access requires the TV pairing permissions `READ_TV_CHANNEL_LIST`,
`CONTROL_INPUT_TV` and `READ_CURRENT_CHANNEL`. Older pairing files remain valid
for their original controls but are not silently promoted. The binding reports
`channel_pairing_required`; run `ott -t 60 NAME tv pair` deliberately and accept
the updated permission request while the TV is visible. Existing TLS certificate
pins remain enforced during re-pairing. The saved credential must record the
expanded permission grant before channel operations are enabled.

The administrator-only CLI endpoint remains `/api/televisions`. An administrator
can separately opt a bound player's own token into **channel-only** access:

```json
{
  "televisions": [
    {
      "device_id": "living-room-player",
      "host": "192.168.1.50",
      "client_key_file": "/var/lib/ottplay-control/private/televisions/living-room.json",
      "player_channel_control": true
    }
  ]
}
```

Merge this field into the existing binding; retain its TLS, launch and network
configuration. It defaults to `false`. The dedicated
`POST /api/television-channels` endpoint authenticates that player's Bearer token,
derives its TV binding from the token, and rejects caller-selected `device_id`.
Only `channels`, `channel_current`, `channel_program` and `channel_select` are
allowed. It cannot pair a TV, change volume/power, launch arbitrary apps or access
another television. No administrator token or SSAP client key belongs in player
storage. This opt-in and TV pairing grant are separate requirements.

### Additional players on the same TV

Keep the existing canonical `device_id` when a web player and native player use
the same physical television. Add the native player identity to
`channel_player_ids` on that one binding:

```json
{
  "device_id": "living-room-web-player",
  "channel_player_ids": ["living-room-native-player"],
  "player_channel_control": true,
  "host": "192.168.1.50",
  "client_key_file": "/var/lib/ottplay-control/private/televisions/living-room.json"
}
```

This is an excerpt from the existing `televisions` array. Retain its existing
TLS pin, launch, wake and fallback configuration. Do not create another TV entry,
duplicate the endpoint, copy its pairing key or move the canonical identity just
to connect a second presentation.

Each additional identity is channel-only. Its administrator TV commands permit
`channels`, `channel`, `program`, `tune`, `tune-number` and explicit `pair`;
status, volume, power, apps and launch remain available only through the
canonical identity. An alias's ordinary paired player token still needs
`player_channel_control: true` and can only use the four channel actions at
`/api/television-channels`; it cannot pair. Administrator pairing through either
identity updates the same canonical key after TV consent.

All identities share one physical-TV command lock, saved key and TLS pin. IDs
must be unique across canonical bindings and channel aliases. There may be at
most 16 additional identities per TV and 64 TV identities in total. Static
configuration requires each ID to be a configured device; with a durable device
registry, that identity still must be admitted and authenticate normally before
it can use the route. Revocation is not bypassed by an alias.

System playback is a handoff: the television owns its video, audio and controls.
An OttPlay strict kiosk must not use this route, because the system application's
navigation is outside the player's kiosk/PIN enforcement. Existing OttPlay
playback and its bookmark must be released/preserved before the handoff;
returning to OttPlay is separate from confirming system tuning. An overlay HUD
or embedding the tuner stream in the native decoder is not supplied by this
controller feature.

## Controller configuration

Configure `televisions` in the **controller's private configuration**, not in
the local CLI alias file. Use the device ID shown by `ott devices` for each
alias. Television control requires the controller's administrator credential:
the CLI's `server_config` must reference a private file containing its
`admin_token`. Player tokens and scoped `operator_token` credentials cannot
use this physical-device control lane. See [CLI configuration](cli.md) for
credential setup; never put the token in a command argument.

The following addresses and IDs are examples:

```json
{
  "televisions": [
    {
      "device_id": "living-room-player",
      "host": "192.168.1.50",
      "port": 3001,
      "tls": true,
      "client_key_file": "/var/lib/ottplay-control/private/televisions/living-room.json",
      "mac": "02:12:34:56:78:90",
      "broadcast": "192.168.1.255",
      "wol_port": 9,
      "launch_url": "https://player.ottplay.here.now/",
      "app_aliases": {
        "plex": "cdp-30"
      },
      "fallback": {
        "url": "http://homeassistant.local:8123",
        "token_file": "/var/lib/ottplay-control/private/televisions/home-assistant-token",
        "entity_id": "media_player.lg_living_room",
        "wol_retry": false
      }
    }
  ]
}
```

Add a separate binding for `lg2` with its own device ID, address, MAC and pairing
file. The controller must be able to reach each TV; reserve its address in DHCP.
Prefer TLS on port 3001. Port 3000 with `tls: false` is only for televisions that
need an explicitly configured unencrypted LAN connection.

`broadcast` is the IPv4 destination of the UDP Wake-on-LAN packet. A subnet's
directed broadcast address is appropriate when the network forwards it;
routers may filter directed broadcasts across subnets. The TV's own unicast
IPv4 address can also work across a routed network when the router retains a
usable neighbor mapping for the sleeping TV. This depends on the router and
TV network interface; unicast wake is not guaranteed. Test wake from the
controller's actual network location, including its container or pod.

Use either `launch_url` for the hosted player or `app_id` for an installed app,
never both. Discover actual app IDs with `tv apps`; the CLI does not accept
arbitrary launch addresses or arbitrary webOS commands. `launch` does not wake
a sleeping TV. `go` combines wake and launch. Opening an app is separate from
confirming that OttPlay connected or that its video decoder started playing.

Optional `app_aliases` maps up to 16 short names to installed application IDs.
Names begin with a lowercase letter and contain only lowercase letters,
digits, `_` or `-`, up to 32 characters. Use the TV's actual ID from `tv apps`;
the example `plex: cdp-30` is not a universal ID for every platform. The CLI
normalizes an entered alias to lowercase. `tv launch plex` and `tv go plex`
select that named target for one request; a later unqualified `tv go` still
opens the original `app_id` or `launch_url`. Aliases also work when only named
targets are configured, but then an unqualified launch has no default.

Unknown names are rejected before wake or launch, and an alias may only be used
with `launch`, `go` or its `start` spelling. The same selected app is used if
the command needs the HA fallback. Opening native Plex confirms only the app
launch; selecting a library and confirming playback requires Plex Companion
or the existing HA Plex integration. Ordinary `ott NAME plex ...` commands
continue to control Plex playback inside OttPlay.

Pairing saves a private JSON credential containing `client_key` and the
`certificate_sha256` identity. Keep its directory private and writable by the
controller, and keep the file at mode 0600 on persistent storage on Unix.
On Windows, pairing creates a protected file ACL for the current user, SYSTEM
and Administrators; imported key and token files must have an equally restricted
ACL. Unix-style `chmod` alone does not establish privacy on Windows. A previously
provisioned plain client-key file is also supported with an explicit
`certificate_sha256` pin in the binding. Do not place keys, HA tokens or private
configuration in source control, command arguments, screenshots or logs.

### Containers and Kubernetes

Pairing keys and fallback token files must be **regular files at mode 0600**,
readable by the controller. Symlinked files and group/world-readable files are
rejected. A projected Kubernetes Secret is therefore unsuitable as the direct
`client_key_file` or fallback `token_file`: its entries are symlinks, and the
chart's default Secret permissions are 0440. The server's main configuration
can still use its normal read-only Secret mount.

The image runs as UID/GID 65532 with a read-only root filesystem. Use the
chart's `journalExistingClaim` setting to mount an existing persistent volume
at `/var/lib/ottplay-control`; the same claim can hold journal, registry and
television data in separate paths. Preserve the existing claim and deployment
scheduling when updating. Provision `/var/lib/ottplay-control/private/televisions`
as a writable private directory for UID 65532. A new pairing creates its key
there automatically; provision an imported key or fallback token as a regular
0600 file owned by that UID.

For imported credentials, a temporary provisioning Job can mount the source
Secret and the existing claim, copy only the intended files while running as
UID 65532 with `umask 077`, and apply mode 0600 to the copies. Do not overwrite
an existing pairing key, print credential contents, or place credentials in
command arguments. The runtime image contains no shell or `tar`, so ordinary
`kubectl cp` into its container does not work. Remove the provisioning Job
after verification; retain the persistent claim. Verify ownership and mode
again after a rollout: recursive volume permission changes can otherwise add
group access that the credential reader rejects.

For Docker Compose, use the existing `compose.journal.yml` writable-state
overlay and provision its host directory for UID 65532 before startup. See the
[deployment guide](deployment.md) for the base Compose and Helm commands.

### First connection and pairing

1. Turn the TV on and permit network/mobile-device control in its settings.
2. Configure the correct host and writable private pairing-file path.
3. Run `ott -t 60 l tv pair` and accept the pairing request on that television.
4. Run `ott l tv status`, then verify system volume with a small explicit change.
5. Configure the app or URL and test `ott l tv launch`.
6. Enable network wake on the TV, configure its MAC and the appropriate LAN
   broadcast address, then test a complete off/on cycle while the TV is visible.

Pairing is explicit; ordinary operations do not wait for or complete interactive
pairing. A revoked key may still cause the TV to display a connection prompt;
run `tv pair` deliberately to complete registration.

### A changed certificate or replaced TV

`tv pair` preserves an existing certificate pin. Repeating it cannot override
a mismatch. First verify the physical television, its address, and the reason
for the changed identity. Do not disable TLS to suppress the error.

After that verification, stop new TV operations, move only that television's
old pairing file to a private recovery location outside its active key path,
and remove its obsolete `certificate_sha256` override from the binding if one
was configured. Validate the configuration and restart the controller when
the binding changed. With the TV visible, run `ott -t 60 l tv pair` to save a
new key and certificate identity, then check `ott l tv status`. Preserve the
other television's credentials and do not clear the whole private directory.

### Home Assistant fallback

The fallback uses a fixed native LG `media_player` entity and a long-lived token
read from the private `token_file`. Use the entity owned by Home Assistant's LG
webOS integration, **not an OttPlay proxy media-player entity**, which could
route the request back to this controller. Verify the selected entity's device
and integration in Home Assistant.

This control fallback is separate from the notification/event bridge. Enabling
or disabling notification banners does not select the TV control transport.
The output identifies `direct webOS`, `Wake-on-LAN`, or `Home Assistant
fallback`, so a successful fallback cannot be mistaken for a direct connection.

Fallback does not replay a potentially applied webOS command. If a command may
already have reached the television, the controller reports uncertainty instead
of repeating it through Home Assistant. This matters especially for relative
volume changes. Inspect `tv status` before issuing another change.

### Bounded wake retries

A television can miss the first wake packet just after shutdown while its
standby network interface is settling. Use one bounded request such as
`ott -t 90 lg2 tv go`. Direct Wake-on-LAN packets may repeat no more often than every 10 seconds
while the TV has not yet been observed awake, within that same request's
deadline. The controller stops the wake loop on an awake observation,
cancellation or completion; `go` launches the configured app at most once.

Home Assistant wake retries are **disabled by default** because its native
TV turn-on automation may run arbitrary actions. Enable `fallback.wol_retry`
only after verifying that the selected entity's entire wake automation uses
idempotent actions: Wake-on-LAN or a discrete `PowerOn` command that cannot
turn an already-awake television off. A power-toggle command or any other
non-idempotent automation must keep `wol_retry: false`.

After upgrading the controller, add `"wol_retry": true` to the existing TV
binding's `fallback` object, preserve its URL/token/entity settings, then
validate and restart the controller.

With this opt-in, the HA native `turn_on` request may repeat no more often than every 10 seconds
until the TV is observed awake or the original deadline/cancellation ends the
operation. For an RF ESPHome wake relay, each request can invoke its finite
three-packet burst; the controller owns the longer readiness wait. This does
not repeat a failed or ambiguous HA service request. It does not enable retries for volume, mute, power-off or app launch, and does not
create a background wake task after the request returns.

Commands for one television remain serialized: `tv off` does not interrupt an
in-progress `tv go`. Cancel the running request before sending another command
when you need to stop waiting. If a request ends with an uncertain result,
inspect TV state before issuing a new mutation.

## Results and monitoring

- **confirmed**: the returned evidence confirms the reported result. System
  volume and mute confirmation includes their observed value.
- **accepted**: the request was submitted, but its final effect has not been
  observed. A Wake-on-LAN packet or app-launch acknowledgement alone is not
  proof that a TV woke or that playback started.
- **uncertain**: the outcome could not be established. The CLI returns a failure
  status and does not replay the mutation.

Use `ott -j l tv status` for automation and `ott l` for the player overview.
The television and player are different observations: a TV may be on while
OttPlay is closed, or OttPlay may be in standby while the TV remains on.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| No television is bound | Check that the binding uses the device ID behind the selected alias, then reload the controller configuration through the normal deployment process. |
| Direct connection unavailable | Verify the TV address, network-control setting and the controller-to-TV route. Test while the TV is awake. |
| Pairing is required | Run `tv pair` with the TV visible and accept its prompt. Verify that the credential directory is writable and persistent. |
| Certificate mismatch | Follow the changed-certificate procedure above. `tv pair` intentionally does not overwrite a saved pin. |
| Credential is invalid in Kubernetes | Use a regular 0600 file owned by UID 65532 on the private writable claim, not a projected Secret symlink; check permissions after rollout. |
| Wake packet accepted but TV stays off | Check its network-wake settings, MAC and broadcast subnet. Some TV/network combinations do not keep Wi-Fi reachable in standby. |
| Wake fails immediately after shutdown | Allow the standby interface to settle. Use one longer bounded `tv go` request; enable HA `wol_retry` only for a verified idempotent wake automation as described above. |
| Controller runs in Kubernetes or another subnet | Ensure the controller can reach webOS and send the wake packet to the TV's LAN. UDP broadcasts generally do not cross routed/container networks automatically; a working HA fallback may provide the LAN-side wake path. |
| HA fallback cannot wake the TV | Test the native LG entity directly in HA and configure its own wake support. Fallback cannot create an unavailable power-on capability. |
| Volume cannot be changed | Confirm system audio is controllable in the selected output mode. A fixed-level optical output or external receiver may need its own volume control. |
| App was accepted but player is disconnected | Check the configured app/URL and TV screen. `tv launch` does not prove that the page loaded or remote control connected. |
| Command timed out | Read `tv status` before repeating it. Increase the next operation's bounded timeout when pairing or waking; do not blindly replay a relative volume change. |

See also [CLI commands](cli.md), [player lifecycle controls](cli.md#restarting-playback-or-the-player)
and the separate [Home Assistant notification bridge](home-assistant.md).

### Optional US LG Channels catalogue

Set `"lg_channels_country": "US"` on the administrator-owned television binding
alongside its existing player/host/key configuration. This initial implementation
supports only US; omit the field to keep the TV-reported tuner list unchanged.
It grants no new pairing or player permissions.

`ott l tv channels` then appends the public regional LG Channels metadata, for
example `lgfast:US:120`. These rows are labelled `LG Channels (US catalogue)`:
they describe the US service lineup, **not channels verified as enabled on this
particular TV**. Select a returned ID with `ott l tv tune lgfast:US:120`.
The controller validates catalogue membership and hands the number to webOS.
Only observing the matching physical channel number/mode confirms the tune;
acceptance alone is not confirmation, and uncertain mutations are never replayed.
The response preserves an observed physical ID separately as `physical_id`.
Programme requests use actual current-TV EPG, never a fabricated listing.

The controller fetches metadata from the fixed official endpoint
`https://api.lgchannels.com/api/v1.0/channellist?deviceType=All`, also used by
[LG's US channel list](https://www.lg.com/us/lg-channels), with US/en headers.
No caller-supplied URL or channel logo is fetched. Requests have a four-second
budget; wire bodies and decoded/inflated bodies are capped at 2 MiB and lists at
2,000 unique numeric entries. The shared cache lasts six hours, coalesces parallel
refreshes and throttles failed refreshes for one minute. A failed refresh retains
tuner rows; cached regional rows remain explicitly stale metadata with a warning.
The CLI displays warnings. Older native clients can use the opaque IDs unchanged
and retain tuner rows, though they may not display the additional warning field.
No media URLs, stream extraction, DRM handling or service availability guarantees
are provided by this catalogue.
