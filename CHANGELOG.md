# Changelog

## [0.1.15] - Unreleased

### Changed

- chore(deps): update github actions and reusable workflows (#385)

### Upgrade

TODO(release-owner)

### Security

TODO(release-owner)

## [0.1.14] - 2026-12-20

### Changed

- Re-render the vendored toolkit pin in waves from 519b64d2 to cb4d137b (#376, #377, #378, #379, #381, #382, #383, #384).
- Stop an ignore wildcard from hiding real documents (#380).

No player, controller or wire behaviour changes in this patch: the published bytes differ from 0.1.13 only in the vendored CI files listed above.

### Upgrade

Install the 0.1.14 assets the same way 0.1.13 was installed. No configuration field, checkpoint, ledger or wire contract changed, so an existing installation keeps working without migration and can stay on 0.1.13 until a release that changes behaviour is available.

### Security

No advisory is addressed and no dependency pin moves in this patch; the reviewed release-publisher, signer and SBOM settings are the ones 0.1.13 shipped.

## [0.1.13]

### Added

- Add `ott PLAYER diag [--out DIRECTORY]` and `ott PLAYER diag --summary DIRECTORY`:
  one read-only, redacted report of negotiated capabilities, the player's safe status,
  a bounded typed command/playback timeline, and separately advertised passive native
  playback, preparation, local source and provider observations. `--summary` reads a
  saved report without credentials or a controller; typing `--out` writes private
  evidence without overwriting an existing directory.
- Add explicit `random --receipt [SEARCH]` for negotiated native catalog random
  version 2. Draw on the player from a complete category/search receipt, retain
  legacy safe-random semantics, and never replay or substitute a failed selection.
- Support native Edem and named-operator profile metadata without collapsing
  provider brands; accept dotted/slash catalog provider IDs and resolve
  advertised Edem aliases in combined provider/playback commands.
- Accept native Edem embedded-portal portable Favorites while preserving exact
  provider, playlist/category subprofile and attested locator identity.
- Show canonical typed-setting values when a player's schema supplies no aliases,
  and cover native subtitle mode/language conditional saves and conflict handling.
- Add negotiated native Edem/operator configuration for explicit profile slots,
  with private file inputs, read-only comparison, one-use conditional saves,
  closed credential-free replies and no legacy fallback or automatic replay.
  Named presets can include these explicit native slots in ordinary loads and
  plan/apply/resume/verify without exposing credentials in output or checkpoints.

- Report current playback automatically when a player connects or changes media.
  Show reported media in live CLI status and add `state` / `history` reads from
  the controller, with explicit age, stale and ambiguous-runtime indicators.
  Keep bounded history in memory by default or in a private persistent store.
- Add explicit `load PRESET --settings-only` for ordinary and grouped loads,
  including plan/apply/resume/verify. It preserves saved favorites, reports that
  they were skipped and binds resumable checkpoints to settings-only intent.
  Unflagged loads still refuse to silently omit a selected favorites companion.
- Add explicit favorites uncertainty inspection and acknowledgement with a
  separate recovery permission, exact record/ledger confirmation and retained
  original outcomes. Check recovery support before new mutating transfers;
  lost acknowledgements are observed without repeating writes.
- Store portable favorites companions in existing named CLI presets. Validate,
  export, import, diff and restore bounded documents with private backups and
  guarded local replacement. Whole-scope merge combines distinct scopes,
  deduplicates identical scopes and blocks conflicting content; replacement is
  explicit. Group collection reads every complete snapshot before one local write.
- Add explicit current-Plex favorites binding, collect, load, diff, clear and
  status commands in source. The first adapter covers the currently verified,
  paired Plex source and requires compatible player/controller/CLI versions.
  Ordinary preset loading with a favorites companion remains gated until complete
  settings-plus-favorites delivery is integrated.
- Retain target-bound favorites operation evidence and reconcile uncertain
  outcomes without replaying writes. When full storage qualification is unavailable,
  status can make a bounded read using fresh runtime metadata; incomplete scope
  or binding proof remains unknown and exits unsuccessfully, even if the player
  claims completion.
- Require negotiated session-only Local play/shuffle in the CLI, including the
  `offline` alias and groups. Remote playback stays in memory without replacing
  saved provider/profile/startup state, order, seed, cursor, resume or exports;
  explicit UI choices and source bindings remain persistent. The separate
  session capability and acknowledgement preserve legacy schemas, and unsupported
  controllers/players fail before a Local mutation without a legacy fallback.
- Negotiate progressive Local play/shuffle with the controller and each player.
  Report a playable prefix as a partial count while scanning continues, retain
  complete-scan responses for older clients, and keep playback confirmation
  separate from command acceptance.
- Explicit version 3 HLS policy captures (`perf start --hls-policy-details`),
  separating mutable statistics, observed error actions, fragment/part flags
  and initial/current buffer policy. Preserve version 1/2 captures and add
  strict controller, CLI and offline report validation without inferring
  network retries or buffer-cap causes.
- Finite read-only `watch` for one player or an explicit comma-separated group,
  with per-device budgets, runtime/media identity checks and separate controller,
  observation and decoder-progress evidence. `ott -j devices` provides a
  validated machine-readable inventory.
- Offline verification of bounded performance exports (v1/v2), including
  request journals and capture completeness. Diagnostic bundles negotiate the
  strongest supported debug schema while retaining old report compatibility.
- A monitoring and repair runbook with single-player/group examples, evidence
  collection, platform limits and interpretation of uncertain outcomes.
- Negotiate capped Plex library queues with updated players. Libraries larger
  than 500 items can start their first 500 items, with an explicit CLI warning;
  shuffle applies to that selected set. Existing clients retain their previous
  behavior, and incomplete or invalid library responses remain errors.
- One persistent notification switch per player, controlled with
  `ott t1 notifications on|off|status` or an explicit group such as
  `ott t1,t2,t3,t4 notifications off`. The switch covers text and notification
  media together, preserves primary playback and discards missed events.
- Private motion snapshots from the existing Home Assistant
  `cisco_motion_snapshot_requested` event. Explicit camera mappings, bounded
  single-frame capture and short-lived device/session grants keep camera
  credentials and images out of public hosting and command journals. Older
  players continue to receive text, and unavailable cameras fall back to text.
- Select playback after switching any configured provider: `ott t4 provider m3u 1`,
  `provider m3u random` (`R` / `r`) or `provider m3u РЕН`. Wait for the target
  catalogue, prefer complete title matches, and dispatch one source-bound play request.
- Switch providers on an explicit group with `ott t1,t2,t3,t4 provider m3u`
  (or `prov`). Validate target names before sending changes, coalesce duplicate
  device IDs, and report each acknowledgement or failure without retrying.
- Explicit media pages with `ott PLAYER s --limit N [--offset N] [TEXT]`,
  totals and next-page commands. Complete listings and title selection remain
  complete, skip unnecessary category pages, and wait within their deadline
  when read submissions are rejected because retained request results fill the queue.
- Capability-gated media categories in `ott`: list with `categories`/`cats`,
  browse with `category`/`cat`, and select opaque category/video IDs. Updated
  Plex and standalone VPortal players supply category-scoped, paginated
  catalogues; legacy players retain their existing channel commands.
- Bind media title playback to a runtime/source/catalogue snapshot and stable
  video ID. Reject stale pages and incomplete name searches without retrying
  playback. Browsing preserves the active playback category and explicit queue.
- Validate category requests and receipts in the controller, including scoped
  operator permissions, pagination bounds and read-only inspection access.
- OTT Home 0.2.0 adds a visible, persistent boot-start opt-in for dedicated
  Android tablets whose firmware does not offer a third-party Home picker.
  Existing default-Home behavior is preserved, fresh installs remain opt-out,
  and blocked launches are recorded without claiming playback recovery.
- Document repeatable Plex strict-kiosk setup, local connectivity checks,
  separate boot/wake acceptance and rollback in English and Russian.

### Fixed

- Make player and restart help available offline. Keep timely capabilities when
  optional multi-view recovery cannot be verified, and distinguish status and
  multi-view read failures from uncertain writes.
- Let the CLI check for a legacy controller's receipt when a slow enqueue leaves
  less time than the usual initial polling delay, without submitting again.
- Keep a receipt GET waiting for its own result when another command completes
  on the same player, within the original wait deadline.
- Explain confirmed player standby before favorites transfers with an explicit
  wake command, without automatic wake or retry; recovery reads remain available.
- Preserve bounded newer operation names when reading version-1 command journals,
  so a compatible rollback baseline can retain their audit and deduplication
  records. Unknown operations report an uncertain outcome without replaying or
  expanding command permissions; older operator configuration remains required.
- Preserve safe RPC action, request ID, stage and reason in failed group-command
  rows, with a bounded transport category when available. Distinguish a failed
  capability read from the outer command without replaying uncertain requests.
- Distinguish controller transport/HTTP failures, pending request timeouts,
  missing receipts, authorization and rate limits instead of attributing every
  timeout to the player. Mutations are still submitted only once.
- Print performance export completeness and partial reasons; keep the local
  output directory path out of newly saved portable evidence.
- Preserve workbench diagnostic verdicts when report export fails. Return a
  separate `report_error` and exit code 1 while retaining the observations;
  continue refusing symlinked output paths and existing destinations.
- Reject player aliases that conflict with top-level CLI commands before writing
  configuration or provisioning credentials. Preserve recovery of an unfinished
  registration under its original name and journal. Existing mappings remain
  intact; register another alias for the same device UUID to control it normally.
- Guide unbound Local videos profile imports through loading the profile before
  connecting and binding sources, then reloading it after scanning completes.

### Upgrade

- Install the complete `cli/`
  directory from one reviewed revision; keep the existing private configuration
  and recovery evidence. Use the reviewed signed source pinned in the
  [CLI installation guide](docs/cli.md#choose-the-cli-source-revision).
  The earlier source `7185de57559e89438bc7d6a6d436fffd8d6c91ff` matched merge
  `66b87a3ff3e8edd50dabce67b2017170c09bb058` used for controller beta27; it predates
  explicit uncertainty recovery. Source examples do not establish that matching
  CLI, controller and player components are installed.

### Security

- `diag` exports only redacted safe fields: credential-shaped keys are omitted and long text is bounded. It uses the ordinary read-only capabilities and status requests and adds no new credential, permission or playback mutation.

## [0.1.12]

### Fixed

- Keep process liveness independent of registry publication. Return readiness
  503 immediately while publication is active or pending, retaining the existing
  recovery check and ordinary API admission rules.
- Report the actual controller HTTP status and distinguish failed capability
  discovery from a rejected Plex library request. A routing failure no longer
  implies the player needs an update; uncertain requests are not repeated.

### Upgrade

- Install the complete CLI directory from one reviewed package, preserving the
  existing private configuration and saved profiles. No profile migration is
  required. Check controller API availability separately from player playback;
  this release does not establish recovery from a node-wide outage.

### Security

- Health probes retain their existing unauthenticated, closed status responses.
  Authentication, device admission and revocation barriers for ordinary API
  operations are unchanged. Readiness remains unavailable while the registry
  requires recovery or publication admission is busy.

## [0.1.11] - 2026-11-04

### Added

- Add `ott PLAYER shutdown` for an explicitly bound Android ADB target or an
  existing controller-managed television. Include read-only status, identity-bound
  ADB setup, single-device unbinding and parallel player groups. Supported projector
  firmware can complete its specifically recognized system power-off confirmation.
- Add capability-gated Local roots, folder paging, expanded scanning and selection
  through opaque handles. Explicit Connect persists a source binding; Play and
  Shuffle remain temporary. Existing source-name and path commands are preserved.
- Negotiate Plex queue state v2 for larger restored queues and independently
  negotiate queue repeat controls. Keep public queue creation capped at 500 items
  and preserve v1 preview and legacy response contracts.
- Add managed Plex server list and temporary selection protocols with fresh
  runtime-bound capabilities and receiver-specific contexts. Players that do not
  advertise managed server selection continue to refuse these commands safely.
- Add bounded native CLI acceptance helpers and a runbook with exact supported
  commands, private evidence, deadlines and process-group cleanup.

### Fixed

- Preserve genuine Favorites operation receipts across custom transports so a
  later refusal cannot conceal an earlier uncertain write.
- Preserve Local display labels containing spaces, dots and path punctuation.
  Align stored Stalker comparisons with native MAC whitespace and bounded names.
- Explain an unavailable controller command journal before a resumable preset
  attempt sends any commands. Preserve non-503 errors and existing checkpoints.
- Clean newly created acceptance staging after pre-launch errors or interruption.
  Retain post-launch evidence, and classify managed selection refusals as uncertain
  when the CLI receipt cannot distinguish an uncertain activation outcome.
- Reconcile a lost release-create response only through bounded checks of that
  invocation's matching empty draft, without replaying the create request. Recheck
  the tag and automatic release source immediately before publication; changed
  source leaves the draft unpublished. Run quality/security checks even when
  release preparation fails, and validate source-bound changelog sections in CI.

### Upgrade

- Install the complete `cli/` directory from one reviewed revision, including
  `device_power.py`; updating the controller alone does not update the CLI. Preserve
  private configuration, device bindings, checkpoints and recovery evidence.
- Update the controller and use a player advertising each requested extension.
  This controller/CLI release does not install or enable those capabilities in
  existing native players; consult the command runbooks for player requirements.
- Configure ADB shutdown explicitly and verify the target with `shutdown status`.
  Firmware may deny power-off; accepted or disconnected does not mean power-off
  is confirmed. A powered-off projector may require its physical remote to wake.

### Security

- Keep device identity checks, separate managed list/select permissions, bounded
  raw request/response validation and exact runtime/context/handle correlation.
  Missing support fails closed. Ambiguous mutations are not automatically retried.
- Shutdown never substitutes a power toggle, forced reboot or privilege escalation.
  An explicit ADB failure does not silently switch to another television transport.
  Unknown or changed system dialogs are left for manual confirmation.
- Keep credentials and uncertain-operation journals in private evidence. Release
  recovery preserves immutable tags, source/plan binding and the allocation ledger;
  it does not overwrite releases or reset publication counters.

## [0.1.10] - 2026-11-03

### Fixed

- Describe an unconfirmed Local source as `availability not confirmed`, because
  a native filesystem check may be unfinished rather than proving the source
  unavailable. Keep the JSON `available` boolean unchanged.
- Explain that `operation_in_progress` can mean a busy Local operation or an
  unfinished source check. Keep diagnostic details private and preserve the
  existing rule that Local requests are not repeated automatically.

### Upgrade

- Update the CLI to receive the revised human-readable diagnostics. JSON output,
  request schemas and controller/player compatibility are unchanged; this change
  does not require a server deployment or storage migration.

### Security

- Keep private paths and raw player errors out of ordinary source listings and
  error messages. These wording changes preserve source validation and the
  existing no-retry behavior for Local requests.

## [0.1.9] - 2026-11-03

### Added

- Add `ott PLAYER debug --local-source` for passive inspection of assigned and
  attached Local media sources, including explicit player groups. Negotiate the
  versioned capability and bind the bounded status projection to that runtime.
- Distinguish attached and assigned source identity, endpoint agreement, media
  error codes and H.264/HEVC capability hints. Inconsistent or unsupported
  observations remain unknown instead of reporting successful playback.

### Upgrade

- Update the CLI to use the new command with a compatible player. Existing
  status, overview and debug commands retain their behavior, and the controller
  continues to relay optional status metadata without requiring an upgrade.
- The command reads capabilities and status only. Codec hints are not a decode
  test; it does not load media, switch sources or confirm picture and sound.

### Security

- Reject malformed, oversized or mismatched diagnostic blocks. Export only the
  documented fields and opaque source IDs, keeping raw status, URLs, paths and
  credentials out of this diagnostic report.

## [0.1.8] - 2026-11-03

### Fixed

- Allow a saved preset to initialize an empty player only after all 15 profile
  slots have been checked. Partially populated stores still require an active
  profile, and settings writes retain their acknowledgement and final-state checks.
- Preserve the native player's optional Local folder name and availability in
  kiosk status. Validate the bounded metadata, omit private paths and grants,
  and keep older player responses and strict-mode acknowledgement checks working.
- Retry eligible transient GitHub GET failures with bounded whole-response reads.
  Distinguish HTTP headers from binary payload text without copying the partial
  body. Discard failed fragments, and reject successful validation jobs copied
  from an earlier release attempt before publishing or promoting a release.

### Upgrade

Update the CLI to display optional Local folder status. The player must already
support that response; this update adds no remote disk browser or folder picker.
The Local folder guide distinguishes temporary playback from saved profiles and
lists the limits of USB and strict-kiosk acceptance. Existing paired credentials,
permission scopes and deployment configuration are unchanged.

### Security

Folder status projects only validated name and availability fields; filesystem
paths and grants are not returned by the CLI. Release read recovery does not retry
writes or authorization, certificate, missing-resource or rate-limit failures.
Source publication does not imply live controller or physical-player acceptance.

## [0.1.7] - 2026-11-02

### Added

- Negotiate relative seeking in TV archives with `ott PLAYER +1m`, `-10s` and
  signed `seek` commands. Validate broadcast timestamps and retention bounds
  against the request; preserve the existing VOD protocol and channel offsets.
  Compatible players preserve pause, stay within retained history and reopen
  the archive at the requested time without silently switching to live TV.
- Document archive capability checks, conditional playback examples, readable
  local timestamps and numeric Unix timestamps in JSON output.

- Run player-group commands concurrently with isolated clients and output,
  ordered JSON results and cancellation that stops further requests. One slow
  player no longer serializes the whole group.
- Add bounded indexer `doctor` / `diagnose` checks, progress on stderr and
  capability-gated Jackett child discovery and request-scoped selection. A
  diagnostic search requires explicit `--query`; diagnostics do not prepare
  media or start playback.
- Add `debug --native-playback` for a capability-gated, read-only snapshot of
  the native pipeline. Report unavailable measurements separately from zero;
  submitted units and position events do not prove displayed frames or sound.
- Add current-playback `tracks` listing and audio/subtitle selection, including
  explicit subtitle Off, with separate list/select permissions and fresh
  runtime, playback, source and catalog bindings. The controller and CLI
  protocol require a compatible player; native producer integration remains
  pending. See the [track-selection guide](docs/media-tracks.md).

### Fixed

- Allow atomic Home Assistant token-file replacement during Windows credential
  polling. Readers retain read-only, non-inheritable handles and token validation;
  a held-open-reader regression covers the previous sharing violation.

- Accept the controller's optional bounded receipt wait hint in Favorites
  requests, restoring capability discovery, describe and export with current
  servers while preserving strict validation and one-time command submission.

- Display native M3U and VPortal profile lists with no active slot while
  keeping profile changes and preset preflight checks strict. Use the player
  settings schema for interface text-scale limits instead of a fixed range.

- Keep retained `state` and `history` request timeouts within the original
  budget when floating-point subtraction rounds the remaining time upward.
  A deterministic regression test covers the Windows CI failure.

- Preserve request IDs and transport evidence when native diagnostic replies
  are malformed, so an uncertain result can be inspected without replaying it.
- Accept native volume acknowledgements that report a requested value without
  claiming observed volume. Validate Plex, Xtream and Stalker source profiles,
  and distinguish native LG pairing from manual shared/web connection settings.
- Read media-track contract fixtures explicitly as UTF-8 on Windows. Use the
  available Intel macOS runner for native CLI checks; separate Darwin ARM64
  builds do not establish ARM64 runtime acceptance.

### Upgrade

- Update the controller, the participating player and all 38 Python modules in
  the local CLI together. Archive seeking requires the player's
  `playback_seek_archive_relative` capability; older components retain their
  existing VOD behavior. See the [CLI installation and seek guide](docs/cli.md).
- Install the complete `cli/` directory from one reviewed revision, including
  `media_tracks.py`. Native diagnostics, child-indexer selection and media tracks
  require their own advertised player capabilities; installing this release
  alone does not enable those implementations on existing players.
- Preserve device registrations, controller configuration and player profiles.
  No configuration or persistent-state migration is required for this release.
  A command acknowledgement reports dispatch, not observed decoder progress.

### Security

- Keep restricted operators scoped to `capabilities` and
  `playback.seek_relative`. Archive seeking uses the existing permission;
  it does not grant new controls or bypass standby, kiosk or parental checks.
- Grant `media_tracks.list` and `media_tracks.select` only where needed.
  Selection is limited to current playback, must not change saved language or
  Plex preferences, and rejects stale or non-selectable tracks without fallback.
- Cross-timeline and malformed receipts are rejected. Uncertain or expired
  playback changes are not automatically repeated; check current player state
  before issuing another change.

## [0.1.6] - 2026-10-24

### Changes

- Add administrator-bound native LG television control through `ott l tv` and
  player groups: system volume/mute, power, app launch, wake-and-launch, app
  discovery and explicit pairing. Prefer pinned-TLS webOS and Wake-on-LAN;
  optionally fall back to the verified native Home Assistant webOS entity.
  Commands work while the player page is disconnected and distinguish observed
  results from submitted or uncertain changes without blindly replaying commands.
  Install all 37 CLI modules and configure private persistent TV credentials;
  see `docs/television.md` for setup, network wake limits and examples.
- Repeat direct television Wake-on-LAN packets at a bounded 10-second cadence
  during `tv on`/`tv go` readiness waits, covering standby interfaces that miss
  an initial packet. Add opt-in `fallback.wol_retry` for native HA turn-on
  automations verified to use only idempotent WOL or discrete PowerOn actions;
  keep it disabled for toggles or other non-idempotent actions. Retries remain
  inside the original deadline and stop on wake/cancellation/completion; app
  launch runs at most once and per-TV command serialization is unchanged.
- Add administrator-configured television app aliases for `tv go plex` and
  `tv launch plex`, preserving the default OttPlay target. Provide the optional
  `coco` and `cocop` Bash shortcuts for ordered TV wake, application readiness,
  one shuffled library request and fresh playback confirmation in OttPlay or
  native Plex. Both shortcuts share a lock and bounded execution time.
  Native Plex uses a pinned server/client through the server proxy and rejects
  embedded Companion errors even inside HTTP 200. Its own authorization and
  Remote Watch Pass prompts remain effective; OttPlay is an explicit alternative.
- Add capability-gated Local folder commands: `ott t1 local sources`,
  `local shuffle Movies`, and `local shuffle /Volumes/data/Movies/`. Play or
  shuffle the selected folder's complete eligible list, up to 50,000 items,
  or connect a folder without starting playback. Named presets can deliver
  Local folder bindings alongside provider settings. Native paths refer to
  the target player; browsers retain their local permission requirements.
  Accept literal colons in folder names and bound repeated preset reads;
  preserve `offline` as a compatibility alias and wire provider ID.
- Extend explicit player lists to player commands beyond provider switching:
  `ott t1,t2,t3,t4 R`, volume, playback, lifecycle, settings, Plex, presets,
  diagnostics and supported Android operations. Resolve and deduplicate targets
  before execution, validate local arguments and output destinations, preserve
  each command's capability checks and report individual outcomes without retries.
  Explicit exports and checkpoints receive separate per-player paths;
  interruption stops remaining commands. Android binding remains one-to-one.
- Confirm kiosk policy changes when offline playback is screen-suspended while
  the kiosk policy is waiting or off. Keep enabled/disabled and strict-state
  checks, and accept media startup grace for older channel-backed Plex/VPortal
  queues as well as explicit media queues.
- Resolve Android updates from stable releases that preserve their promoted RC
  manifest, verifying both publications against the same source, frozen plan
  and APK digests before selecting the stable download URL.
- Add optional durable device registration with administrator approval for
  unknown pairing requests, generation-bound revocation/rotation, explicit
  static-configuration reconciliation and receipt-based recovery. `ott registry`
  manages identities; `ott remove NAME` revokes before removing its local alias,
  while `ott unalias NAME` is purely local. Credential export requires an explicit
  private output file or `--show-secret`; `ott pair NAME` retains its connection
  settings display.
- Add the bounded, allowlisted hosted device transport for polling, responses,
  diagnostics and notification media. Explicit trusted HTTPS aliases let hosted
  pairing retain its selected address while native discovery keeps the canonical
  endpoint. Removing an alias permanently retires its old approved claims.
- Add typed player-setting discovery and revision-bound reads/writes, including
  `ott PLAYER setting bufSize 3`, dedicated VPortal preset migration, paged Plex
  folder selection and grouped setting changes. Receipts distinguish verified
  persistence from immediate, next-stream and post-acknowledgement application.
- Make `R`, `r` and `random` select through the player's complete, source-bound
  catalogue. Prefer eligible channel numbers 1–1000 with 80% probability and
  higher numbers with 20%; use the available pool when the other is empty.
  Explicit inclusive ranges remain uniformly sampled.
- Keep random channel eligibility on the player and apply the configured
  source and access restrictions consistently.
  Partial or ambiguous channel names use the same policy; unique exact names,
  numbers and IDs retain manual playback behavior.
- Refresh destination capabilities after a provider switch, so random playback
  works across playlist and paged media providers without downloading their
  complete channel lists. Validate the selected channel and never retry a
  rejected or uncertain playback mutation automatically.

### Upgrade

- Install all 13 Python files from the same `cli/` revision together, including
  `player_settings.py`, `device_registry.py`, `playlist_search.py` and
  `programme_search.py`. Enable the registry only after
  explicit private PVC initialization and validation with the verified new
  image; preserve the live workload's scheduling constraints for `local-path`.
  Keep one writer and retain the private registry across pod restarts. See the
  [registry rollout and recovery runbook](docs/device-registry.md).
- Update the controller first, then participating players and the local `ott`
  CLI. Random selection requires the version-1 `random` capability and fails
  explicitly on older players; existing manual playback requests remain
  compatible. Keep device registrations and local player profiles.
- The CLI now uses All for random playback regardless of the displayed media
  category. Use `ott PLAYER random FROM TO` to choose an explicit number range.

### Security

- Registry administration remains administrator-only; read-only and scoped
  integration credentials gain no registration or setting-write permissions.
  Unknown pairing creates no device access until approval is durably saved.
  Rotation and revocation preserve tombstones and historical credential hashes;
  rollback must keep a registry-compatible image or deliberately migrate active
  identities and scopes without reviving old static credentials.
- Hosted transport accepts only fixed same-process device routes and preserves
  their authentication, response, size and rate policies. It cannot address
  arbitrary hosts or invoke administrator routes. Settings preserve local
  restrictions, redact secret values and reject stale runtime/source revisions.
- Eligibility is evaluated on the player and checked again before admission.
  Catalogue/runtime fences and local access restrictions remain
  authoritative. Random selection does not export private access settings
  or grant permission to bypass local restrictions.
- Reject malformed selectors and unexpected acknowledgement fields, including
  out-of-range or unsafe numbers, before reporting a successful dispatch.

## [0.1.5] - 2026-10-20

### Added

- Add an optional Home Assistant WebSocket bridge with long-lived token-file
  authentication, explicit event and entity rules, reconnect handling, cooldowns
  and bounded notification delivery to recently active connected players.
- Expose integration health and delivery counters through `ott ha status`.
  Notification delivery is separate from the remote command queue and does not
  wake players. Expired or inactive-session messages are discarded; there is no
  persistent notification backlog or confirmation that a person saw a banner.
- Share one hardened USB ADB container across an explicit Android registry,
  with persistent authorized keys, serialized maintenance and per-device boot
  recovery state. Protect shared forwarding ports from cross-device rebinding
  and use verified unique serials so ADB restarts cannot retarget commands.
- Provide Synology/systemd installation, SSH commands and a legacy-path redirect.
  Unknown identities and duplicate serials remain blocked; normal screen sleep
  does not trigger automatic wake or playback recovery.
- Provide a maintained ADB/Python transport image, English/Russian guides and
  architecture diagrams. Bound container memory and swap, disable inherited
  health checks and stream APK staging to avoid a second full in-memory copy.
- Confine USB screenshots to private capture directories, persist recovery
  checkpoints durably and support both legacy and modern Android process lists.

- Local videos (`offline`) profile save/load and portable export/import in the
  CLI, with capability-aware examples in `ott PLAYER`, strict request/reply
  validation and independent operator scopes. Exports use private, atomic new
  files and never include videos, absolute filesystem paths or device access grants.
  Same-installation bindings may be reused; other devices require local binding.

### Changed

- Include capability-advertised Capacitor update commands in bare player help
  and label their RPC receipts as `app_update`. Accept case-insensitive update
  subcommands while preserving APK URLs and hashes. Installer acceptance remains
  separate from confirmed installation.
- Show `standby` and `go` in player controls. `go` wakes the player using the
  existing lifecycle operation; `stop`, `start` and `wake` remain compatible
  aliases. Document acknowledgement, remote connectivity and reserved channel
  names without claiming an accepted request proves completed playback changes.
- Validate and display optional player standby/background activity snapshots,
  distinguishing pending or unsupported cancellation from reported suspension.
  Native Android agent commands accept the same standby/go aliases.
- Remove VPortal from M3U setup entries, profile output and exact settings
  comparisons. Legacy `vportal` strings in named setups are accepted but never
  sent to players. Standalone VPortal profile commands remain available;
  direct VPortal updates require the VPortal provider. Existing device values
  are preserved. Update the controller, CLI and player together.

### Fixed

- Preserve the `.apk` suffix on files staged for Android USB installation,
  including API 22 devices. ADB can recognize the package before transfer;
  unique private staging and cleanup remain unchanged.
- Include the six Android USB runtime scripts in the deployment archive and
  test the unpacked entry points independently of a source checkout.
- Share strict recovery-checkpoint validation between legacy and shared USB
  supervisors; malformed counters and boot IDs fail safely before recovery.
  Unlabelled containers occupying the configured name are refused cleanly.
- Bound USB file pulls to one regular file of at most 128 MiB with a kernel
  file-size limit, and clean up only temporary files owned by that transaction.
- Advertise only supported diagnostic lanes for `debug` and `operation`.

### Upgrade

- Update this controller, the local `ott` CLI and participating players together
  for Home Assistant banners. Keep existing device registrations, place the
  long-lived token in a private file outside source and release directories,
  and configure its absolute `token_file` path. Select explicit event types,
  entity IDs and target devices in the private server configuration before
  enabling the integration; follow the [setup guide](docs/home-assistant.md).
  Restart the controller after configuration changes. Player remote control
  must be enabled, and inactive players do not replay events on wake.
- The deployment archive includes the Android USB manager source and transport
  image recipe. Install all manager modules from the same release, preserve
  existing authorized ADB keys, and disable old per-tablet recovery services
  before enabling the shared service. Device registration and USB-host setup
  remain explicit local operations; publication does not reconfigure tablets.
- Update the controller, CLI and a matching Local videos-capable player together
  for `profile_save`, `profile_export` and `profile_import`. Existing profile
  selectors and M3U/VPortal settings remain compatible. Import into an inactive
  profile slot; saving or importing configuration does not start playback.
- On another installation, load the imported profile to open local recovery,
  connect and bind its sources locally, then load it again. Publishing this
  controller release does not update or deploy players.

### Security

- Keep the Home Assistant token on the controller; it is never sent to players.
  Deliver only bounded, configured plain-text notification fields, not raw
  events, HTML or executable actions. Keep the token file and server configuration
  private, and filter event rules and templates for the people who can see each
  target screen.
- Portable profiles accept only bounded, allowlisted configuration fields.
  Filesystem handles, bookmarks, native references and access grants stay on the
  originating installation. A profile's binding identifier does not grant access
  to another device's files.
- Keep exports private: source labels and selected relative filenames may expose
  personal information. Device-scoped authorization and player capabilities
  remain enforced; automated checks do not establish physical-player acceptance.

## [0.1.4] - 2026-10-18

### Changed

- Add the optional OTT Home Android launcher companion and ADB setup guide. Target Android API 24 for modern installation while retaining minimum API 22. Update pinned CI tooling and declare code owners.

### Upgrade

Controller protocols and persistent formats are unchanged. Installing the optional launcher and selecting a Home application remain explicit device operations.

### Security

The companion requests only the normal boot permission; it performs no network or file-sharing operations. Target-device acceptance remains necessary.

## [0.1.3] - 2026-10-17

### Changed

- Use the Go 1.27.2 toolchain consistently for host validation, release binaries,
  Android-agent tests and fuzzing, matching the existing container builder.
  This fixes the upstream fuzz-coordinator deadline race (golang/go#75804)
  while preserving the Go 1.26 language baseline.

- Support explicitly requested debug version 2 attached-engine observations via
  `ott PLAYER debug --engine`, with strict engine enums and request-version
  binding. Preserve version 1 requests and payloads for existing players and CLIs.

- Document project governance, confidential conduct reporting, maintenance continuity limits and reviewed OpenSSF evidence.
- Add an optional stronger Python TLS profile that preserves CA/hostname verification and cannot lower host security settings; test exact weak-key boundaries before credentials are sent.

- Keep response-route authorization and dispatch on the same normalized path;
  trailing-slash variants cannot submit command envelopes with device credentials.
- Round durable journal deadlines upward to retain idempotency through the
  precise queue expiry, including fractional-second boundaries.

- Add exact device/action-scoped ordinary command operators, an optional private
  bounded outcome journal with idempotency keys, and crash recovery that retains
  unknown outcomes without replaying commands.
- Add `load PRESET plan|apply|resume|verify` with private checkpoints and exact
  player-side settings comparison, while preserving plain `load PRESET`.
- Add explicit `handoff SOURCE TARGET` for same-source live/archive playback,
  transferring stable references rather than stream URLs or credentials.
- Add English/Russian reliable-control guides, localized README and wiki index,
  and an accessible SVG explaining command, checkpoint and source ownership.

### Upgrade

Update the controller and CLI together. Reliable preset application and playback
handoff require the matching player capabilities; older players and the previously
published FOSS stable must not be assumed to implement them. Keep plain preset
loading for older players. Configure scoped operators and the optional outcome
journal explicitly, with private storage and a retained backup of configuration.
Controller publication does not deploy the player, maintenance agent or cluster.
Keep the previous binary and configuration for rollback, and inspect unresolved
outcomes before retrying commands after a restart.

### Security

Authorization and dispatch use the same normalized response path. Journal
persistence is bounded and private; unknown outcomes remain unknown after a crash
and are not replayed automatically. Handoff transfers stable references rather
than stream credentials. The optional strict Python TLS profile retains CA and
hostname checks and stronger host settings. Offline and paired synthetic checks
do not establish physical-player, provider or production-cluster acceptance.

## [0.1.2]

### Changes

- Qualify this release with a bounded RC fuzz campaign, offline target execution,
  and deterministic seed replay checks. Bind release evidence to the exact source
  and toolkit revision, validate seed corpora, and retain engine execution counts
  and diagnostic artifacts. Document the fuzzing scope, resource limits, and the
  distinction between synthetic checks and target acceptance.

- Correct kiosk status output for Plex queues and armed strict mode, and retain
  optional media startup-grace and screen-suspension metadata in CLI receipts.
  The Android agent now starts its 120-second watchdog grace when it first
  observes a lock, rather than counting time before the lock was observed, and
  gives recovery a separate deadline after completing a health read.

- Add a local signed-update preparation and HTTPS verification tool for the
  Android maintenance agent. Native status now reports fresh installed agent,
  APK and touch-helper hashes, APK version and enabled state, so delivery can
  be checked independently of an accepted command receipt. Agent-only delivery
  does not require launching an intentionally disabled player.

- Add signed coordinated APK/touch-helper bundles with exact embedded-helper
  matching, bounded archive validation, saved rollback pairs and pending
  transaction recovery. Installation requires an enabled, foreground player;
  it never changes HOME selection or updates the broker/startup supervisor.
  Host tests cover failure paths; a physical rollout is a separate acceptance
  step, and APK data migrations must remain compatible with rollback.
  Standalone APK updates also require an enabled, foreground app and an
  unchanged embedded helper. Failed pair recovery keeps read-only diagnostics
  and signed agent repair available while blocking further app mutations.

### Upgrade

The controller, CLI, hosted player and Android maintenance agent are separate
installations. Updating one does not replace the others. Follow the native
agent's signed-update and rollout instructions; a command acknowledgement is
not proof that the new binary is running or that playback recovered.

Keep the previous immutable release for rollback. Test the exact RC package on
the intended target before accepting a stable promotion.

### Security

Fuzz targets and deterministic preflight commands run offline on synthetic
inputs. Setup and dependency installation may use the runner network. The
campaign rejects missing or invalid seed corpora and incomplete execution
evidence. These checks do not establish untested hardware, integrations,
credentials, or deployment behavior.

## [0.1.1]

### Changes

- Add bounded native Go fuzz qualification for public release candidates, with
  source-bound evidence, synthetic seeds and documented reproduction. PRs, betas
  and nightlies retain ordinary tests without mutation campaigns.

- Add `stop` / `start` aliases for acknowledged standby / wake. Status shows
  these controls when supported and distinguishes full-player `restart` from
  `restart stream`, including explicit and short aliases. Stop keeps remote
  control online; start follows the player's startup settings. Kiosk/settings
  restrictions and uncertain-response handling are unchanged.

- Show provider selection in the status command's available controls, including
  `provider m3u` / `prov m3u` and provider listing. M3U and VPortal status also
  show numbered profile commands, including when the catalog has no channels.
  Kiosk status explains blocked switching while preserving read-only listings.
  These hints add no remote requests and preserve player policy checks.

- Add `fav add [NAME]`, `fav`, `fav play ID_OR_NAME` and `fav remove ID_OR_NAME`
  with long favorite/favourite aliases. The target player captures its current
  item and profile, stores a durable reference and restores that profile before
  resolving playback. The controller validates bounded, runtime-bound metadata;
  the CLI requires the optional `favorites` capability and never repeats an
  uncertain request. Existing provider, kiosk and parental checks still apply.

- Add `plex libraries`, `plex library [--shuffle] [--preview] NAME` and
  `plex shuffle NAME`. The player resolves a complete movie/show library using
  its own saved Plex connection, then reuses the existing queue. Explicit
  `id:NUMBER` selection avoids ambiguous names. Capability checks, bounded
  results and runtime-bound errors preserve older queue commands and prevent
  partial or automatically repeated playback requests.

- Explain when `restart stream` has no current stream to restart, including
  responses from older players. Keep unsupported-player errors distinct, omit
  arbitrary player error text, and never retry or reload automatically.

- Add read-only `debug`/`dbg` player snapshots with bounded runtime, media,
  lifecycle and native metrics, using a separate capability compatible with
  existing inspection clients. Bundles retain two files and verify debug
  observations under `workbench-v3`; legacy reports remain verifiable.
- Add administrator-only `GET /api/debug` and `ott server debug` for independently
  sampled process, stored queue/result and diagnostics-service counters. Reads
  do not expire queued state or expose device IDs and payloads.

- Update strict-kiosk help and examples for local timeline seeking within a
  VPortal/Plex episode on supported players; older players keep a read-only footer.

- Add explicit `aspect` readback and `aspect fit|fill` controls, including the
  full names `Fit to screen` and `Fill screen`. The CLI checks support before
  sending runtime-bound requests and reports saved-setting readback;
  Fill preserves proportions and crops the edges. The existing `key aspect`
  input remains separate. Changes execute only after acknowledgement and
  remain subject to player kiosk, PIN and protected-input restrictions.

- Android native diagnostics now expose shared web media identity when available,
  native runtime/OS boot markers, and bounded app-surface/audio evidence.
  A private 64-entry, 24-hour operation history survives reloads and agent
  restarts; `android operation ID` reads receipts without replaying effects.
  Physical display/audio and successful recovery are not inferred from counters
  or handler completion. Existing separate native binding and V1 requests remain.

- Direct HTTPS validates all supplied certificate keys before listening and
  serves the checked key pair without reloading it from disk.
- The 0.1.1 development line adds bounded remote screenshot requests, strict
  kiosk controls, shared playlist/EPG resolution and ordered Plex queues with
  a read-only preview. The separate Android maintenance agent supports native
  maintenance operations, including KitKat devices.
- Add `doctor`, `inspect`, `operation`, private evidence bundles and fixed
  `health`/`media-progress` scenarios. Optional JSON request receipts expose the
  request ID without changing ordinary command output. Inspection validates
  runtime, section and operation binding; progress checks reject incompatible
  identities and invalid capture-clock observations.
- Release publication now reads this version's reviewed notes from the exact
  source commit and verifies them before writing publication evidence or
  advancing the durable publication counter.

- Version updates preserve quoted TOML keys containing `=` or `#`, including
  unrelated keys, without changing comments or surrounding file layout.

- Release notes accept optional closing hashes in Markdown headings while
  continuing to reject duplicate version sections.

- The localhost HTTPS diagnostics test fixture explicitly requires TLS 1.2 or
  newer while retaining certificate and redirect validation coverage.

### Upgrade

Current-item favorites require a matching CLI, controller and player advertising
`favorites`. Entries remain in the target player's persistent storage and are
not transferred by a controller upgrade or shared between device installations.

Plex library commands require a CLI, controller and player implementing the new
`plex_library` capability. Existing `plex_queue` support alone is insufficient;
an unsupported player receives no library command. Local presets and saved
credentials are unchanged. Existing parental, kiosk and repeat policies apply.

Aspect commands require a matching updated CLI, controller and player. An older
player without the capability receives no aspect mutation. The player's existing
storage scope remains authoritative: the current live channel, or the shared
media setting for VOD. Read `aspect` after a change; an accepted request does not
by itself confirm application or persistent storage.

If using `--tls-cert` and `--tls-key`, replace any certificate chain containing
RSA keys below 2048 bits or ECDSA keys below 224 bits before upgrading. Ed25519 is
also supported; other key types are rejected. A reverse proxy still needs its
own TLS policy.

Retain server configuration, private CLI presets and pairing credentials. Update
the player alongside the controller when adopting new remote commands; capability
checks still determine which commands a device supports. Queues remain ephemeral
and single-replica. Test the chosen binary/container and target player before
replacing a running installation; this change does not deploy it.

Keep all seven CLI Python files from the same revision together. The workbench
commands are not part of stable CLI v0.1.0 and require a player advertising the
corresponding inspection capabilities. Separately bound Android maintenance
observations remain a distinct lane. Evidence exports require a new directory;
keep previous exports and choose another location after an incomplete export.

### Security

Go healthcheck and Android maintenance-agent HTTPS requests now reject
undersized keys throughout verified peer chains, including the trust anchor,
before sending an HTTP request. Existing trust and hostname checks still apply,
and resumed connections receive the same key check. Replace affected controller,
reverse-proxy or CA certificates before upgrading these clients.

The direct HTTPS listener now rejects undersized keys in the supplied leaf,
intermediate and included root certificates before accepting connections.
Client certificate verification and HTTP-client trust policies are unchanged.

Keep the controller behind the documented HTTPS/authentication boundary and treat
screenshots, diagnostic responses and saved provider tokens as private data.
Confidential vulnerability reporting is documented in SECURITY.md. This release
tooling update rejects missing or incomplete notes before publication state changes;
it does not announce a new application CVE.

Inspection and scenarios do not repair, start playback or capture a screen.
Existing credentials and device policy remain authoritative. Exported observations
exclude credentials, provider URLs, screenshots and raw exceptions; POSIX exports
use private directory/file permissions. Missing replies remain unknown and are
not automatically retried as mutations. Neither a request receipt nor advancing
decoder time proves physical presentation.
