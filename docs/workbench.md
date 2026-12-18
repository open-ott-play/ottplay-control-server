# Read-only diagnostic workbench

For [controller request correlation and authenticated credential roles](request-audit.md),
use the separately versioned `audit` feature. Its controller-only mode sends no
player RPC; optional `--activity` requires a new native producer and is not
available in Native0.4.30.

The workbench collects one player's web observations and, when bound, its separate
Android maintenance agent. It does not start playback, reload a player, change
settings, capture the screen, or run arbitrary commands. Install the
[reviewed CLI source revision](cli.md#choose-the-cli-source-revision) using the
macOS/Linux or Windows instructions; stable CLI v0.1.0 does not include these
commands. Keep all `cli/*.py` modules from the same revision together.

## Quick start

Use an existing registered player alias (`a1` below) and the same private CLI
configuration as ordinary controls. If using the direct source invocation,
replace `ott` with `python3 "$ott_script"` on macOS/Linux or `py -3 $ottScript`
on Windows. A new setup first needs [configuration and pairing](cli.md#configure-the-administrator-client).
The player and controller need the inspection protocol for web observations;
CLI installation alone does not add that support. The `--lane native` examples
additionally require a separately installed and bound
[Android maintenance agent](../native/android-agent/README.md#bootstrap).

Choose a new output directory for each bundle or test; the parent must already
exist. These examples leave playback unchanged and can be run individually:

```sh
ott a1 doctor --json                                   # identity, capabilities and readiness
ott a1 debug --json                                    # runtime, events and native metrics; alias dbg
ott l debug --native-playback                          # supported native backend: phase, measured counters, event ages
ott l_ debug --preparation                             # advertised preparation cause and retry state; no media work
ott l_ debug --preparation -j                          # the same passive observation as validated JSON
ott t3 debug --local-source                            # assigned/attached Local identity and endpoint match
ott --json tt debug --local-source                     # independent passive observations for the group
ott --json a1 inspect --view ui,media
ott a1 inspect --view media --lane web --json
ott a1 inspect --lane native --json
ott a1 bundle --out ./a1-case
ott a1 diag --out ./a1-diagnostics                 # redacted status, timeline and native evidence
ott a1 diag --summary ./a1-diagnostics             # print a readable summary offline
ott a1 test list
ott a1 test run health --report ./a1-health
ott -t 45 a1 test run media-progress --lane web --duration 5 --report ./a1-progress --json
ott -t 45 a1 test run media-progress --lane native --duration 5 --report ./a1-native-progress --json
ott report verify ./a1-progress --json
ott a1,t1 watch --duration 30 --interval 5 --json        # finite group observation
ott server debug --json                                # controller process and stored queue counts
```

`doctor`, `inspect` and `debug` explain what could be observed; `health` tests management
responsiveness; `media-progress` checks an already playing decoder; `diag` captures one
redacted report of the player's safe status, typed command and playback timeline, and the
separately advertised passive native evidence, without changing playback. `diag --summary`
reads a saved report without credentials or a controller. Neither
scenario proves a visible picture or audible sound. See [lanes](#observations-and-lanes),
[scenario verdicts](#fixed-scenarios), [bundle contents and exit codes](#bundles-and-machine-output),
[offline verification](#verify-saved-evidence-offline) and
[troubleshooting](#troubleshooting) before interpreting a result.
The [monitoring runbook](monitoring-runbook.md) combines group observations,
saved evidence and deliberate repair without an automatic restart loop.

`-j`/`--json` works before the player name or after a workbench command. Global
`-t`/`--timeout` and `-c`/`--config` still precede the player name. Commands use
the existing CLI connection, aliases and credentials; no second registration is
needed. The workbench does not print those credentials or the server URL.

`ott a1` lists diagnostic commands supported by the connected player's advertised
inspection sections, alongside its controls. `ott a1 test list` always lists the
local scenarios; that list does not claim the player supports their observations.

For retained favorites uncertainty, `ott a1 fav recovery` and
`ott a1 fav recovery inspect OPERATION_UUID` are separate read-only ledger
commands. Players containing the standby-recovery fix can answer them without
waking playback, subject to normal authorization and player policy. Acknowledgement
and new transfers still require an awake, unlocked player. See the
[recovery compatibility and update guidance](cli.md#acknowledge-a-retained-uncertain-operation)
before treating a missing capability as a transport failure.

## Runtime debug snapshots

### Playback preparation and retries

`ott PLAYER debug --preparation` reads one existing preparation snapshot from a
player advertising `playback_preparation_diagnostics: {"version": 1}`. It helps
explain a failure before playback starts or a retry after a live stream ends:

```sh
ott -t 20 l_ debug --preparation
ott -j l_ debug --preparation
ott -j t1,t2 debug --preparation
```

The report contains the preparation phase, attempt generation, last preparation
failure, a closed cause code, and retry state. `retry.pending: true` includes the
observed failure count and remaining delay in milliseconds (0–30000); zero means
the delay has elapsed, not that another attempt has started. With no pending
retry, both numbers are `null`. A missing cause or generation remains unknown.
`pending: false` does not explain why retrying stopped, and an admitted attempt
does not prove a visible picture or audible sound.

The CLI first reads fresh capabilities, then sends exactly
`playback_preparation_diagnostics` with version 1 and that player runtime. Both
reads share the original timeout. It validates the closed response before
printing it, including runtime identity and numeric bounds. It does not probe
media, re-inspect a source, replay a request, start a retry, reload a player, or
change playback. No title, URL, source identifier or free-form error is exported.
Normal `debug`, status and bundle commands do not request this snapshot.
The [synthetic v1 contract](../contracts/playback-preparation-diagnostics-v1.json)
lists every permitted phase, cause and error code. Scoped command operators need
both `capabilities` and `playback_preparation_diagnostics` permissions for the
target player; the latter permission grants this passive action only.

This command requires a matching updated CLI, controller and player. Installing
the CLI alone does not add the player capability or update a running controller.
An older player produces an unsupported observation after capabilities only.
An older controller may reject the action; update the controller through the
normal deployment process. A `runtime_mismatch` result means the page changed:
no snapshot is attributed to the old runtime. `policy_denied` means the player's
current local policy rejected the observation. Neither case triggers a retry or
a fallback command. Unknown/unavailable observations return exit code 3; invalid
arguments return 1. `--preparation` is exclusive with `--engine`, `--provider`,
`--native-playback`, `--local-source` and `--out`.

### Local source identity

`ott PLAYER debug --local-source` reads a separately advertised, versioned
`local_source_diagnostics` projection. It helps distinguish a selected catalogue
item from the source actually assigned to the video element. An updated player
is required; installing the CLI alone does not enable this observation.

The capability becomes available after normal Local playback preparation loads
the optional Local feature. Before registration, the command reports unsupported;
it does not load that feature itself. Ordinary status and capability requests
never fetch diagnostic assets. A failed optional load does not delay direct
Local playback. Cached source identities can still be unavailable after a
library change, even when the diagnostic capability is present.

The command first reads capabilities, then the existing `status` endpoint within
one shared timeout. It validates the projection against that runtime. It does not
retry a rejected read or fall back to playback commands. Group aliases and comma
lists use the same independent, concurrent dispatch as other workbench commands.

The report keeps these observations separate:

- **Attached:** the video element's `currentSrc`, which may still be empty while
  the assigned source is loading.
- **Assigned:** the video element's `src`; catalogue selection is not substituted
  for either value.
- **Endpoint:** `match`, `mismatch`, or `unknown` for a Local route. A mismatch
  can identify a stale endpoint after a native restart. Unknown means the current
  endpoint could not be observed; it must not be treated as a mismatch.
- **Identity:** opaque item/source IDs only when the current endpoint and an
  exact cached mapping establish them. Missing IDs remain unavailable.
- **Media error:** the numerical HTML media error code, when observed.
- **Codec hints:** passive `canPlayType` results for fixed H.264 and HEVC MIME
  strings. `maybe` and `probably` are browser hints, not proof that the selected
  file will decode. An empty browser result means unsupported; unavailable
  observations remain distinct.

The fixed MIME strings are `video/mp4; codecs="avc1.42E01E, mp4a.40.2"`
and `video/mp4; codecs="hvc1.1.6.L93.B0, mp4a.40.2"`. The
[version-1 contract](../contracts/local-source-diagnostics-v1.json) records the
exact fields, bounded identifiers and consistency rules.

The producer compares the video element and playback identity before and after
the native observation. If they change, the report marks the snapshot
inconsistent and removes source identities. The CLI returns exit code 3 for that
unknown result. Use ordinary `debug --engine` or `test run media-progress` to
observe decoding separately; source identity alone is not playback confirmation.

No URL, endpoint token, media path, filename, or free-form browser error message
is returned. The observation reads existing state only: it does not initialize a
Local server, scan folders, open media, prepare a compatibility stream, or start
FFmpeg. It uses an optional capability and optional `status` field, preserving
the existing strict debug versions 1–3 and older status consumers.

`--local-source` is exclusive with `--engine`, `--provider`, and
`--native-playback`. JSON output uses the distinct `local-source-v1` evaluator;
it is not an ordinary debug snapshot or a saved workbench bundle.

### Runtime and engine snapshots

For `Unsupported source` or `Failed to load` before decoder attachment, use
[`ott PLAYER doctor --provider`](provider-diagnostics.md). It combines a safe
provider lookup trace with media/engine observations. The initial producer
covers Torrent/Stremio; `debug --provider` is the same combined report.

For a temporary event timeline and a notification A–B–A experiment, use
[`ott PLAYER perf`](performance-capture.md). It is a separate opt-in capture;
ordinary debug reads and bundles do not start that capture.

`ott a1 debug` (alias `dbg`) reads the player's bounded runtime snapshot. It
collects event-loop delay, available browser memory counters, connectivity and
focus, command backlog/failure counters, media counters, and a bounded ring of
typed lifecycle/error events. Missing metrics mean unavailable, never zero.
Events have sequence numbers and elapsed times, without messages, URLs, stack
traces, filenames, DOM content or console text. The command does not enable a HUD,
start a capture, change playback, or probe a media source.

The snapshot can include a native producer for Capacitor Android/iOS or Tauri.
Its explicit state is `available`, `unsupported`, `unavailable`, `timeout`, or
`invalid`; only `available` carries data. Android PSS, iOS physical footprint and
process RSS are different metrics. Tauri process memory excludes its separate
WebView processes. Native `uptimeMs` is the producer's age, not a claim about
process creation time. Native package versions are separate from the loaded JS
build identity in `doctor`.

`debug` defaults to `--lane web` and supports only that lane: the native producer
is read through the running player, not the independent Android maintenance
agent. Use existing `doctor --lane native` or `android status` for that agent.
If the player JS or its command channel is blocked, `debug` can also time out;
successful inspection does not establish that a physical display is working.

For the native playback backend, use
[`debug --native-playback`](native-playback-diagnostics.md). This separately
advertised inspection reports per-load measurements and monotonic event ages.
Unavailable measurements print `NOT OBSERVED`; submitted units and position
events never count as displayed frames. It uses the existing player connection,
not the Android maintenance-agent binding. Ordinary debug and bundle requests
retain their current formats and do not add this inspection automatically.

Support is advertised separately as `controls.debug: {"version":1}`. The existing
`inspect.sections` list remains unchanged so earlier CLIs keep accepting player
capabilities. The new CLI sends no debug request to a player without the
capability. An older controller reports `unsupported_controller`, without retry
or a fallback to playback commands. `ott a1 play debug` still searches that title.

Use `ott a1 debug --engine --json` to request the attached playback engine with
debug schema version 2, version 3 with `debug_attempts: {"version":3}`, or
version 4 with the additional `debug_attempt_errors: {"version":4}` marker.
These require an updated controller and the
separate `debug_versions: [1, 2]` capability. Each HTML media lane
then includes `engine`: `hls.js`, `shaka`, `html5`, or null when no current attached
engine can be observed. This describes actual ownership, not the selected player
preference, decoded frames, or physical display output. The CLI rejects unknown
values and does not downgrade the request if the controller or player lacks
support. Ordinary `debug` retains the exact version 1 schema. Bundles negotiate
the strongest advertised version as described below.

Version 3 adds nullable `attempt` and `lastAttempt` objects. Their counters are
`attachment`, `engineStarts`, `fatalErrors`, `nativeFallbacks`, and `streamRetries`.
The retired attempt also identifies its `handleId`, nullable `generation`, and
reason (`ended`, `disposed`, or `suspended`). Null means unavailable, not zero.
Compare counters only within the same runtime, lane, generation, handle, and
attachment; replacing an engine or stream can reset them. A rejected version 3
request is reported without retrying or silently downgrading. The legacy
`debug_versions` array stays unchanged so older controllers/CLIs can keep using
their supported schemas.

### Retained playback errors (debug v4)

```sh
ott t2 debug --engine --json
ott t2 bundle --out ./t2-diagnostics
ott report verify ./t2-diagnostics --json
```

Version 4 adds a closed `errors` object to each available current and retired
attempt: `firstFatal`, `latest`, `observed`, and `dropped`. The first fatal slot
survives retries and engine fallback within that attachment; the latest slot
can describe a later nonfatal error. Each slot identifies the engine at the
error, a fixed error type/detail, fatality, a sequence, optional elapsed time,
optional HTTP status, and optional HTML media error code. It never includes
URLs, headers, response bodies, messages, stacks, or arbitrary engine objects.
Unknown source strings become `other`; unavailable measurements remain null.
V4 also preserves the retired reason `failed`; v3 continues to report that
reason as `disposed` for compatibility.

These observations help distinguish manifest, transport, demux and buffer
failures. An error category alone does not establish the root cause or prove
that frames were displayed. No saved error does not prove error-free playback.
Compare evidence only within its runtime, lane, handle, generation and
attachment. A new attachment can replace the retained attempt. The snapshot
remains bounded to 16 KiB and two lanes; this read starts no continuous capture.
The exact fields, codebook, limits and examples are in
[`runtime-debug-v4.json`](../contracts/runtime-debug-v4.json).

All previous capability markers and v1–v3 responses remain unchanged. V4 is
requested only when the exact new marker and its v3 prerequisites are present.
A rejected or timed-out request is reported without a lower-version retry.
Older players keep their supported version; older clients can keep using v3.
The separate native `playback_failure_versions` protocol is unchanged.
For a controlled reproduction with a live HLS engine, the existing
[HLS policy capture](performance-capture.md#hls-buffer-policy-and-retry-evidence)
can collect safe error events before v4 is installed; it cannot recover past
uncaptured errors.

Bundles without provider diagnostics use evaluator `workbench-v4` and keep exactly `manifest.json` and
`result.json`. They request debug v4 when `debug_attempt_errors: {"version":4}` and its
v3 prerequisites are advertised, otherwise v3 with both
`debug_versions: [1, 2]` and `debug_attempts: {"version":3}`, otherwise v2 with
`debug_versions: [1, 2]`, or v1 with the base debug capability. A rejected request
stays unknown; it is not retried with a lower version. The result contains
separate `debug_observations`; a native-only bundle has an empty array.
For bundles containing web observations, snapshot collection can use up to
three quarters of the total timeout and debug gets the remaining time. Each
snapshot keeps its own runtime and request receipts; snapshots are not assumed
simultaneous. Debug data does not promote the bundle verdict or prove an
operation's effect. Provider-capable bundles use `workbench-v5` with a separate
`provider_observations` field and explicit runtime correlation; collection
failure preserves the other observations. See [provider diagnostics](provider-diagnostics.md).
The verifier accepts legacy and `workbench-v2/v3/v4/v5`
reports. Historical v3 bundles retain debug v1; v4 verification also checks
that the saved debug version matches the advertised capabilities. Old verifiers
reject the new evaluator instead of silently skipping its evidence.

`ott server debug` is a single administrator read of the controller's own
process, queue, result-storage and diagnostics-service counters. Sections are
sampled independently (`consistent:false`). Stored counts may include expired
entries until normal request handling cleans them up; this read does not expire
or mutate them. It contains no device IDs, tokens, queued payloads or server URL.
See the [API schema](api.md#controller-debug-snapshot).

## Request receipts and operation lookup

Use global `--receipt` to obtain a command's request ID without changing its
ordinary stdout, for example `ott --receipt a1 restart` for a requested player
restart. Unlike workbench reads, that command changes the player. It emits a JSON line on
stderr such as `{"action":"restart","request_id":"0123456789abcdef0123456789abcdef","status":"ok"}`.
Then inspect the emitted ID (replace the example below with that exact value):

```sh
ott a1 operation 0123456789abcdef0123456789abcdef --json
# For an operation submitted through the independent Android agent:
ott a1 operation 0123456789abcdef0123456789abcdef --lane native --json
```

The default lookup lane is web. `ok` records the RPC's
reply, not a completed restart or playback outcome. If the POST reply is lost,
the line contains `request_id:null` and `status:"unknown"`; do not repeat the
command to obtain an ID. Multi-request commands produce multiple receipt lines.
Only action, ID, and status are included; params, response data, credentials, and
server URLs are omitted. Existing stderr diagnostics may appear alongside JSON.

Failed ordinary group commands can additionally retain safe RPC metadata in
the result row's `request`: actual `action`, nullable `request_id`, `stage`,
`reason`, and an optional `transport_category`. For example, an outer
`action: "local_media"` with `request.action: "capabilities"` identifies a failed
capability read, not a playback failure. See the [group result example and
field values](cli.md#group-results-and-interruption). Keep `--receipt` when the
IDs of earlier successful RPCs also matter; the row describes only its failure.

Ordinary groups run sequentially. In the Local example, an explicit `-t 30`
gives each target its own 30-second capability-and-command budget; three
timeouts plus a quick fourth response can take about 92 seconds. It does not
cancel an accepted request or change the server's TTL.
To read a retained controller receipt without resubmitting its command, use
authenticated `GET /api/requests` with `device_id` and `id` as described in the
[request/response API](api.md#requestresponse-extension-protocol-1); controller
results expire 60 seconds after receipt. `operation` sends a separate inspection
RPC to the player's journal for supported mutating actions, can return `unknown`,
and does not look up read-only `capabilities` requests. Inspect the player's state
before deciding to repeat a mutation. A timeout, `controller_unavailable`, or a
transport category does not establish that the app exited or playback stopped.

## Observations and lanes

`doctor` reads capabilities, build identity and a bounded snapshot. `inspect`
selects the web `ui`, `media`, or both sections, retaining identity, capability
reasons and collection metadata. The snapshot reports application panes, focus,
CSS visibility, media generation, backend handle and decoder state. Unknown
fields are omitted and malformed observations are rejected. Source identities
reported by the device are labelled `runtime_reported`; they are not independent
verification that a release artifact was installed.

`sourceRevision` is partial/unavailable for a dirty checkout or a source archive
without Git metadata. `buildId` hashes the compiled input before build-identity
substitution and minification. It identifies that input; it is not the digest
of the final distributed bytes or a release attestation.

`--lane web` observes the player only. `--lane native` uses the separately
provisioned `native_devices` binding, the same binding used by
`ott a1 android status`. `--lane auto`, the default, observes both within one
timeout budget. An offline web page cannot consume the entire native budget.
An unbound native agent appears as `not_bound`; an invalid or shared binding is
not used. Native results remain a separate shape, never a fabricated web snapshot.
Here, `native` specifically means that independent Android agent. A packaged
Tauri player uses the web inspection lane; installing a native desktop app does
not create an Android binding or enable `--lane native`.

New players advertise the optional `inspect` capability. If that capability or
the requested section is absent, the workbench reports `unsupported` without
sending an inspection probe. A new player connected to an older controller can
advertise the capability while the controller rejects the action; that becomes
`unsupported_controller`. Native observations remain available independently.
There is no automatic retry of the POST or fallback to a repair. Successful and
negative inspection responses must match the requested runtime and section;
malformed or mismatched envelopes are `invalid_response`.

Updated native agents expose the same web runtime, media generation and main
handle as the web inspection hook when that hook provides a consistent identity.
`media_identity_available` stays false for older builds or missing handles.
Native event runtime is compared with the preceding native health runtime:
`runtime_correlation` is `matched`, `mismatch`, or `unavailable`. This correlates
native observations, not every historical event with the current web media.
Free-text titles, queue contents, source strings and unknown event codes are not
exported. Optional decoder counters and scoped Android surface/audio evidence
remain separate from physical display or audible-output verification.

`operation REQUEST_ID` reads one exact 32-character lowercase hexadecimal request
ID from the current web runtime's bounded operation history. The lookup itself
gets a different request ID. It never repeats the original effect. The player
holds at most 128 request IDs in memory. A retained receipt reports `expired`
after ten minutes; eviction or reload loses the history. An absent receipt is
`unknown`, not proof that the operation never ran. Never replay a mutation
automatically after losing its response.

`accepted` means an after-ACK effect was queued; it does not establish that the
effect is still pending. A disconnect, server rejection or ACK deadline can
discard the effect without updating that receipt. `invoked` means the handler
ran; it can still decline the effect if policy or ownership changed.
`handler_completed` means the handler returned, including an effect callback run
after its ACK; it does not establish the effect's outcome. The current journal
never emits `observed`: that state and its `media_progress`/`runtime_changed`
evidence are reserved for future independently verified outcomes. Use the separate
`media-progress` scenario to observe decoder movement; even that does not
confirm presentation on the physical screen.

The runtime in an inspection response fences that response. It does not make
legacy protocol-1 mutations exclusively routed to that runtime, nor establish a
new authoritative device binding. `operation ID --lane native` reads the updated native agent's durable history
through health, without replaying the command. Up to 64 metadata-only receipts
are retained for 24 hours across web reloads and agent restarts. They retain the
original executor runtime. `handler_completed` is handler return, never proof
of the physical result; an interrupted claim is `unknown`. Older agents return
unknown with `history_available: false`. The default operation lane remains web.
See the [native agent](../native/android-agent/README.md) for exact evidence limits.

## Fixed scenarios

`health` checks that the requested observation lanes respond consistently, and
that a bound native agent reports a responsive WebView. An absent optional native
binding does not fail web-only health. An unreachable lane is `unknown`, while an
observed unresponsive WebView is `fail`. This is a management/collection check;
passing it does not certify active playback or the physical screen.

`media-progress` takes two observations separated by `--duration` (1–30 seconds).
The global timeout must leave time for both collections. PASS requires the same
web runtime, non-null media generation, main backend handle and media kind, fresh
consistent samples, a playing/ready decoder, and advancing position without a
large discontinuity. A changed identity, missing observation or paused media is
`unknown`, not a claimed stall. Capture clocks must be positive, collection times
known, and samples free of `invalid_sample`. Device clock intervals must agree
with the host's monotonic collection windows, with one second of tolerance for
coarse clocks. The host interval also bounds plausible position movement, so a
forward clock jump cannot turn a large seek into a pass. Reports include those
host interval bounds in `sample_interval_seconds`. A backward position jump is
`unknown`; a stable playing decoder with unchanged position fails the scenario.
Native counters alone cannot pass this test.

`--lane native` uses the Android agent's two health observations instead. PASS
requires the same agent runtime, boot ID, app PID, web runtime, media generation,
main handle and media kind. Both samples must report a responsive WebView, ready
player and playing decoder, with advancing position. Device capture and uptime
intervals must agree with the host's monotonic collection windows. Missing
identity or a process restart is `unknown`; increasing frame counters alone is
insufficient. Older agents without this evidence remain supported for inspection
but cannot pass this scenario. `--lane auto` continues to evaluate web progress;
it does not silently substitute a native result when web evidence is missing.

The scenario only observes. It does not prevent user input or reserve a device;
it cannot exclude every seek or transient action between its two samples. Its
evidence level is `decoder_progress_only`. Visibility, sound, hardware surfaces
and the physical display require additional evidence. `physical_display_verified`
remains false for these observations.

There are no custom scripts, arbitrary predicates, eval, shell actions or automatic
restoration in this runner. Mutating scenarios and exclusive device leases require
the later operation/ownership protocol.

## Bundles and machine output

Every live collection result contains a version, command, device ID, times, verdict,
`read_only`, observation lanes, request IDs when available, and hashes of the local
CLI/workbench files. A request receipt means its response was received; it does
not prove decoder recovery or a completed reboot. Missing replies remain unknown.

`bundle --out DIR` and `test run ... --report DIR` require a **new** directory
inside an existing parent directory. Existing directories and symlinked ancestors
are refused. On POSIX, directories are created with mode 0700 and files with 0600.
Files are published atomically without replacing existing names. An export is
complete only when `manifest.json` exists and its declared size/SHA-256 matches
`result.json`. A failure can leave incomplete evidence; choose a new directory
instead of overwriting it.

An export failure preserves the collected `verdict`, `reason` and observations.
The command adds `report_error.reason` to its JSON output, prints `Report error:`
in text mode and exits `1`, even if the scenario verdict is `pass`, `fail` or
`unknown`. `output_exists` means the destination already exists;
`report_write_failed` covers filesystem failures without exposing paths or raw
exception messages. `unsafe_output_path` and `report_too_large` identify explicit
writer checks. `report_directory` is present only after a successful export.
These output fields do not change the saved evidence format.
Output remains bounded: if the result exceeds 256 KiB, the existing size guard
returns a compact `error` / `report_too_large` result instead of the observations.

On macOS, `/tmp` is normally a symlink to `/private/tmp`, so an export under
`/tmp` is refused by the same no-symlink rule. Use an explicitly chosen real
parent and a new directory, for example
`--report /private/tmp/a1-progress-new`. The writer never resolves symlinks or
overwrites an earlier export automatically.

The bundle currently contains the projected observations and, for a bound native
agent, bounded event codes. It does not contain historical web logs, screenshots,
private source maps, provider URLs, settings or arbitrary exception text. Local
tool hashes identify the collector; they are not release attestations.

Exit codes: `0` = observations collected or scenario PASS; `1` = invalid command
or export failure; `2` = scenario FAIL; `3` = unavailable/insufficient evidence.
An export failure takes precedence over the scenario's exit code; check both
`report_error` and `verdict` to distinguish delivery from diagnostic results.
For `doctor`, `inspect`, and `bundle`, exit 0 can include an unavailable lane:
check each observation's `status` and `reason`. JSON is the authoritative result.

## Verify saved evidence offline

```sh
ott report verify ./a1-progress
ott report verify ./a1-native-progress --json
ott --json report verify ./a1-case
```

Verification works without CLI configuration, credentials, a controller or a
running player. Workbench reports contain `manifest.json` and `result.json`;
performance exports additionally contain their declared request journal files.
Keep unrelated files outside the export directory. The verifier rejects
incomplete file exports, extra files, size or hash mismatches, symlinks,
special files, duplicate JSON keys and unsupported report formats. It never
executes commands found in a report, contacts a device or repeats an operation.
On Windows, use a local drive path; UNC shares and device paths are rejected.

For `health` and `media-progress`, it validates the saved observations and
recomputes the result using the supported evaluator. A recorded PASS is not
accepted when the observations disagree. Exit codes retain their meaning:
`0` for a valid collection or PASS, `2` for FAIL, `3` for insufficient evidence,
and `1` for an invalid export or inconsistent result. Read the JSON verdict as
well as the integrity field; intact files can still contain invalid evidence.

Provider reports and provider-capable bundles use `workbench-v5`; other new
bundle reports use `workbench-v4`. Bundles negotiate
debug v4 (retained safe errors), v3 (engine and attempts), v2 (engine) or v1 according to the player's
advertised capabilities. This does not start a performance capture. Test reports
use `workbench-v2`; older v2/v3/v4 bundles remain supported. Reports without that
field use the supported legacy web evaluator; old native-only progress reports
are not reinterpreted as passing native tests. Unknown evaluators are rejected.
Keep all `cli/*.py` modules from the same revision together when updating.

`ott report verify ./capture-directory --json` also supports bounded
[performance exports](performance-capture.md#bounded-export), including HLS v2.
It revalidates their sessions, events, request journal and completeness. A valid
partial capture remains a valid report but returns exit `3` for insufficient
evidence; a complete capture returns exit `0`, without certifying playback. The
notification A–B–A trial format is not accepted by this export evaluator.
Plain `watch --json` output is not a manifest-backed report and is not accepted
by `report verify`.

A matching SHA-256 proves that the files agree with their manifest. It does not
prove their origin: anyone who can change both can recalculate the hash. The
result therefore reports `authenticated: false`. Neither verification nor
decoder progress certifies the physical screen or audible sound.

## Troubleshooting

- Missing workbench commands or Python modules: follow the
  [pinned installation/update steps](cli.md#choose-the-cli-source-revision), verify
  the checkout SHA and use its direct Python invocation. An older `ott` may still
  be first on PATH; keep all `cli/*.py` modules from the same revision together.
- `unsupported`: the player does not advertise the requested inspection section.
  Check the target UUID/build with ordinary `caps`/`status`, then update the
  [installation that target actually runs](cli.md#update-the-installation-used-by-the-target-player).
- `unsupported_controller`: update the controller/player to a revision with the
  read-only inspection protocol. Existing Android maintenance observations can
  still be obtained with `--lane native`.
- `not_bound`: expected when there is no Android agent. Use `--lane web` for a
  web/Tauri-only setup. If native observations are needed on the supported Android
  device, [provision a separate agent](../native/android-agent/README.md#bootstrap),
  then use `ott a1 android bind a1-native`. Never share the web player's queue/token.
- `controller_unavailable` or `controller_http_error`: controller transport or
  HTTP failure; this does not establish that the player is offline.
- `request_pending_timeout`: the controller accepted the request, but no completed
  player response arrived within the budget. `receipt_missing` means the saved
  request receipt is missing or expired. Neither permits replaying a mutation.
- `unauthorized` or `rate_limited`: check the configured access scope or reduce
  request frequency. Restarting the player does not repair these conditions.
- `invalid_response`: an incompatible, oversized or malformed controller reply
  or player snapshot; the raw response is not copied into a bundle.
- `media_identity_changed_or_unavailable`: playback changed during collection, or
  the adapter cannot identify its backend handle. Do not infer a frozen screen.
- `output_exists`: keep the previous evidence and select a new output directory.
- `insufficient_timeout`: increase `ott -t SECONDS ...` or shorten `--duration`.
- Offline verification exits `1`: check that the original `manifest.json`,
  `result.json` and, for perf exports, the declared request journal files are
  present and unmodified, with no unrelated files in the directory. Read
  [verification requirements](#verify-saved-evidence-offline); do not edit a verdict
  or regenerate its hash to turn failed evidence into a pass.
- Scenario exits `2` or `3`: inspect its JSON `verdict`, `reason` and lane statuses.
  A FAIL or unknown result does not automatically trigger a restart, replay or
  configuration change; decide what to do from the evidence and existing authorization.

See [CLI installation](cli.md), [scoped diagnostic sessions](diagnostics-cli.md),
and the [Android maintenance agent](../native/android-agent/README.md).
