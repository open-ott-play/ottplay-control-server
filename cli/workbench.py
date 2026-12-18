"""Passive player observations and explicitly requested, bounded capture controls."""
import argparse
import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import re
import time

COMMANDS = frozenset(("doctor", "inspect", "operation", "bundle", "diag", "test", "debug", "dbg"))
SAFE_INTEGER = 9007199254740991
MAX_REPORT_BYTES = 256 * 1024
DIAG_STATUS_FIELDS = ("uuid", "ready", "channels", "provider", "player", "preplay",
                      "playback_failure", "command_activity", "video_evidence",
                      "performance", "catalog", "provider_context", "row_guide")
DIAG_SECTIONS = (
    ("native_playback", lambda caps: caps.get("native_playback_diagnostics") == {"version": 1}),
    ("preparation", lambda caps: caps.get("playback_preparation_diagnostics") == {"version": 1}),
    ("local_source", lambda caps: caps.get("local_source_diagnostics") == {"version": 1}),
    ("provider", lambda caps: "provider_diagnostics" in caps),
)
TOKEN = re.compile(r"[A-Za-z0-9_.-]{1,96}\Z")
REQUEST = re.compile(r"[0-9a-f]{32}\Z")
PHASES = "idle loading playing paused stopped ended error unknown".split()
OWNERS = "list about dialog editor picker unknown".split()
PANES = OWNERS + ["pin", "launch", "osd"]
REASONS = "producer_unavailable producer_failed invalid_sample state_changed_during_snapshot build_identity_partial document_hidden document_unfocused owned_overlay_open video_element_missing video_css_hidden video_zero_rect decoder_not_ready decoder_paused decoder_ended decoder_error physical_display_unverified".split()
CAPABILITIES = "screenshot diagnostics input restart_stream reload_player restart_app exit_app reboot_device standby wake".split()
CAP_REASONS = "ready not_implemented producer_unavailable remote_disconnected source_selection_required busy no_active_media current_state_unsupported policy_restricted".split()
NATIVE_EVENTS = frozenset("result_ack_failed effect_claim_failed effect_failed operation_history_reset receipt_write_failed journal_write_failed result_write_failed poll_failed invalid_poll watchdog_recover watchdog_restart_app bundle_recovery_failed".split())
NATIVE_PLAYBACK_PHASES = "idle resolving opening buffering playing paused seeking stopping error standby unknown".split()
NATIVE_PLAYBACK_COUNTERS = "video_demuxed_units audio_demuxed_units video_submitted_units audio_submitted_units video_position_events video_displayed_reports video_displayed_frames video_decoded_frames audio_decoded_frames audio_presented_frames".split()
NATIVE_PLAYBACK_UNMEASURED = "video_demuxed_units audio_demuxed_units video_decoded_frames audio_decoded_frames audio_presented_frames".split()
NATIVE_PLAYBACK_AGES = "video_submission audio_submission video_position_event video_displayed_report".split()
NATIVE_PLAYBACK_STAGES = "admitted waiting_catalog resolving_source".split()
NATIVE_PLAYBACK_ERRORS = "media_source playback_interrupted tv_pipeline load_timeout release_timeout resolve_failed unspecified".split()
COMPANION_ERROR = re.compile(
    r"(?:companion_(?:access_denied|endpoint_invalid|transport_unavailable|not_configured|timeout|request_failed|source_invalid|selection_invalid|receipt_invalid|too_many_files|no_playable_files|torrent_unavailable|unavailable)"
    r"|torznab_(?:invalid_(?:source|link|query|category|xml|page)|local_only|search_unavailable|source_(?:missing|changed|limit)|reference_missing|busy|cancelled|timeout|network_error|http_error|response_limit|xml_limit|api_error|store_(?:unavailable|busy|limit))"
    r"|busy|cleanup_pending|cache_(?:limit|unavailable)|service_stopped|session_(?:missing|stopped|busy|limit)|stream_(?:limit|timeout)"
    r"|webseed_(?:unavailable|timeout|invalid_range|hash_mismatch|network_denied)|invalid_(?:request|source|file|metadata|tracker)|tracker_limit|file_(?:selection_required|limit)"
    r"|engine_unavailable|metadata_(?:failed|timeout|limit)|no_files|torrent_failed|initialization_timeout|range_failed"
    r"|plugin_(?:invalid_manifest|invalid_script|not_found|invalid_input|invalid_output|busy|cancelled|timed_out|execution_failed|network_denied|network_failed|network_limit))"
)


class InvalidData(Exception):
    pass


class ObservationError(Exception):
    def __init__(self, reason):
        self.reason = reason


def encoded(value):
    return (json.dumps(value, ensure_ascii=True, allow_nan=False, indent=2) + "\n").encode("utf-8")


def check(condition):
    if not condition:
        raise InvalidData()


def number(low=0, high=SAFE_INTEGER, integral=False):
    def validate(value):
        check(type(value) in (int, float) and math.isfinite(value) and low <= value <= high)
        check(not integral or type(value) is int)
        return value
    return validate


def boolean(value):
    check(type(value) is bool)
    return value


def enum(values):
    def validate(value):
        check(isinstance(value, str) and value in values)
        return value
    return validate


def token(value):
    check(isinstance(value, str) and TOKEN.fullmatch(value))
    return value


def version_label(value):
    check(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_.+\-]{1,64}", value))
    return value


def revision(value):
    check(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}", value))
    return value


def nullable(rule):
    return lambda value: None if value is None else project(value, rule)


def array(rule, limit):
    def validate(value):
        check(isinstance(value, list) and len(value) <= limit)
        return [project(item, rule) for item in value]
    return validate


def project(value, rule):
    if isinstance(rule, dict):
        check(isinstance(value, dict) and all(key in value for key in rule))
        return {key: project(value[key], validator) for key, validator in rule.items()}
    return rule(value)


def exact(value, rule):
    check(isinstance(value, dict) and set(value) == set(rule))
    return project(value, rule)


DEBUG_NUMBERS = "uptimeMs loopSamples loopDelayMs loopMaxDelayMs loopLongDelays jsHeapUsedBytes jsHeapTotalBytes jsHeapLimitBytes hardwareConcurrency deviceMemoryGiB errorCount rejectionCount controlPendingRequests controlPendingResponses controlConsecutiveFailures".split()
DEBUG_BOOLS = "online focused visible secureContext controlActive".split()
MEDIA_NUMBERS = "positionSeconds durationSeconds bufferAheadSeconds videoWidth videoHeight totalFrames decodedFrames droppedFrames corruptedFrames readyState networkState mediaErrorCode volume".split()
MEDIA_BOOLS = "paused ended muted seeking".split()
NATIVE_NUMBERS = "uptimeMs systemUptimeMs residentBytes pssBytes footprintBytes heapUsedBytes heapLimitBytes systemAvailableBytes systemTotalBytes thermalState logicalProcessors nativeHlsSessions nativeHlsBytes nativeHlsErrors epgChannels epgProgrammes epgMappings epgShifts requestsTotal requestsActive requestsFailed".split()
NATIVE_BOOLS = "lowMemory foreground lowPower".split()
DEBUG_EVENTS = "started resumed suspended visible hidden online offline focus blur error unhandled_rejection loop_delay media_error media_waiting media_stalled media_playing media_ended".split()


def debug_metrics(numbers, bools, limits=None):
    def validate(value):
        check(isinstance(value, dict) and all(key in numbers or key in bools for key in value))
        return {key: (boolean(item) if key in bools else number(high=(limits or {}).get(key, SAFE_INTEGER))(item))
                for key, item in value.items()}
    return validate


def debug_native(value):
    check(isinstance(value, dict) and set(value) == {"state", "data"})
    state = enum("available unsupported unavailable timeout invalid".split())(value["state"])
    if state != "available":
        check(value["data"] is None)
        return {"state": state, "data": None}
    return {"state": state, "data": exact(value["data"], {
        "version": number(1, 1, True), "platform": enum("android ios tauri server".split()),
        "appVersion": nullable(version_label), "osVersion": nullable(version_label),
        "webviewVersion": nullable(version_label), "metrics": debug_metrics(NATIVE_NUMBERS, NATIVE_BOOLS)})}


# Stable closed codes shared with performance capture's HLS policy vocabulary.
DEBUG_ERROR_DETAILS = (
    "manifest_load_error manifest_load_timeout level_load_error level_load_timeout level_empty_error "
    "frag_load_error frag_load_timeout frag_parsing_error buffer_append_error buffer_stalled_error "
    "buffer_nudge_on_stall buffer_seek_over_hole other buffer_full_error internal_exception "
    "buffer_append_no_progress buffer_add_codec_error"
).split()


def strongest_debug_version(caps):
    """Select once from validated capabilities; never retry a rejected version."""
    if caps.get("debug_attempt_errors") == {"version": 4}:
        return 4
    if caps.get("debug_attempts") == {"version": 3}:
        return 3
    return 2 if caps.get("debug_versions") == [1, 2] else 1


def debug_attempt_errors(value):
    error = {"sequence": number(1, SAFE_INTEGER, True), "elapsedMs": nullable(number()),
             "engine": enum(["hls.js", "html5", "shaka", "unknown"]),
             "type": enum(["network", "media", "mux", "key_system", "manifest", "other"]),
             "detail": enum(DEBUG_ERROR_DETAILS), "fatal": boolean,
             "httpStatus": nullable(number(100, 599, True)), "mediaErrorCode": nullable(number(1, 4, True))}
    result = exact(value, {"firstFatal": nullable(lambda row: exact(row, error)),
                           "latest": nullable(lambda row: exact(row, error)),
                           "observed": number(integral=True), "dropped": number(integral=True)})
    first, latest = result["firstFatal"], result["latest"]
    check(result["dropped"] <= result["observed"])
    check(result["observed"] != 0 or first is None and latest is None)
    check(first is None or first["fatal"] and latest is not None and first["sequence"] <= latest["sequence"])
    if first is not None and first["sequence"] == latest["sequence"] < SAFE_INTEGER:
        check(first == latest)
    for row in (first, latest):
        check(row is None or row["sequence"] <= result["observed"])
    return result


def debug_metadata(raw, runtime, version=1):
    check(type(version) is int and version in (1, 2, 3, 4))
    lane = {"lane": enum(["main", "pip"]), "generation": nullable(number(integral=True)),
            "handleId": nullable(number(integral=True)),
            "metrics": debug_metrics(MEDIA_NUMBERS, MEDIA_BOOLS, {"volume": 1, "readyState": 4, "networkState": 3, "mediaErrorCode": 4})}
    if version >= 2:
        lane["engine"] = nullable(enum(["hls.js", "shaka", "html5"]))
    if version >= 3:
        attempt = {key: number(integral=True) for key in
                   ("attachment", "engineStarts", "fatalErrors", "nativeFallbacks", "streamRetries")}
        if version == 4:
            attempt["errors"] = debug_attempt_errors
        lane["attempt"] = nullable(lambda value: exact(value, attempt))
        retired = dict(attempt, handleId=number(integral=True), generation=nullable(number(integral=True)),
                       reason=enum(["ended", "disposed", "suspended"] + (["failed"] if version == 4 else [])))
        lane["lastAttempt"] = nullable(lambda value: exact(value, retired))
    result = exact(inspection_data(raw, runtime, "debug", version), {
        "version": number(version, version, True), "runtime": token, "capturedAt": number(integral=True),
        "platform": enum("browser webos capacitor-android capacitor-ios tauri unknown".split()),
        "metrics": debug_metrics(DEBUG_NUMBERS, DEBUG_BOOLS),
        "media": array(lambda value: exact(value, lane), 2),
        "events": array(lambda value: exact(value, {
            "sequence": number(1, SAFE_INTEGER, True), "elapsedMs": number(), "code": enum(DEBUG_EVENTS)}), 32),
        "eventsDropped": number(integral=True), "native": debug_native,
    })
    check(result["runtime"] == runtime)
    check(len({row["lane"] for row in result["media"]}) == len(result["media"]))
    sequence = [row["sequence"] for row in result["events"]]
    check(all(a < b for a, b in zip(sequence, sequence[1:])))
    return result


RECT = {"x": number(-32768, 32768, True), "y": number(-32768, 32768, True),
        "width": number(0, 32768, True), "height": number(0, 32768, True)}
VIDEO = {"exists": boolean, "cssVisible": nullable(boolean), "rect": nullable(RECT),
         "paused": nullable(boolean), "ended": nullable(boolean),
         "readyState": nullable(number(0, 4, True)), "networkState": nullable(number(0, 3, True)),
         "videoWidth": nullable(number(0, 32768, True)), "videoHeight": nullable(number(0, 32768, True))}
LANE = {"lane": enum(["main", "pip"]), "handleId": nullable(number(integral=True)),
        "phase": enum(PHASES), "position": nullable(number(0, 315576000)),
        "duration": nullable(number(0, 315576000)), "video": VIDEO}
SNAPSHOT = {
    "version": number(1, 1, True), "runtime": token, "capturedAt": number(integral=True),
    "collectionMs": nullable(number(0, 60000)), "consistent": boolean,
    "build": {"version": version_label, "sourceRevision": nullable(revision), "buildId": nullable(token),
              "identity": enum(["embedded", "partial"])},
    "ui": {"documentVisibility": enum(["visible", "hidden", "unknown"]), "documentFocused": nullable(boolean),
           "owner": nullable({"kind": enum(OWNERS), "id": number(integral=True)}),
           "revision": nullable(number(integral=True)),
           "panes": array({"kind": enum(PANES), "exists": boolean, "cssVisible": nullable(boolean), "rect": nullable(RECT)}, 8),
           "focus": enum(PANES + ["player", "body", "other"])},
    "media": {"generation": nullable(number(integral=True)), "kind": enum(["live", "archive", "vod", "none", "unknown"]),
              "phase": enum(PHASES), "lanes": array(LANE, 2), "displayEvidence": enum(["unavailable"])},
    "capabilities": array({"name": enum(CAPABILITIES), "state": enum(["available", "unavailable", "unknown"]),
                           "reason": enum(CAP_REASONS)}, 10),
    "reasons": array(enum(REASONS), 16),
}


def inspection_data(raw, runtime, section, version=1):
    check(type(version) is int and (version == 1 or version in (2, 3, 4) and section == "debug"))
    check(isinstance(raw, dict) and raw.get("version") == version and type(raw.get("version")) is int)
    check(set(raw) == {"version", "runtime", "section", "error" if "error" in raw else "data"})
    limit = 4096 if section == "native_playback" else 32768
    check(len(json.dumps(raw, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")) <= limit)
    check(raw.get("runtime") == runtime and raw.get("section") == section)
    if "error" in raw:
        reason = raw["error"]
        check(reason in ("invalid_request", "runtime_mismatch", "unsupported", "unavailable"))
        raise ObservationError(reason)
    data = raw.get("data")
    # Measure the wire-shaped object, including unknown fields, before projection.
    check(len(json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")) <= (16384 if section == "debug" else 8192))
    return data


def native_playback_metadata(raw, runtime):
    """Project one passive, epoch-scoped native sample; never infer missing measurements."""
    token(runtime)
    sample = inspection_data(raw, runtime, "native_playback")
    measured = nullable(number(integral=True))
    result = exact(sample, {
        "version": number(1, 1, True), "scope": enum(["native_load"]),
        "native_epoch": nullable(number(1, 4294967295, True)),
        "phase": enum(NATIVE_PLAYBACK_PHASES),
        "counters": lambda value: exact(value, {key: measured for key in NATIVE_PLAYBACK_COUNTERS}),
        "ages_ms": lambda value: exact(value, {key: measured for key in NATIVE_PLAYBACK_AGES}),
        "pending_command": nullable(lambda value: exact(value, {
            "stage": enum(NATIVE_PLAYBACK_STAGES), "age_ms": measured})),
        "last_error": nullable(lambda value: exact(value, {"code": enum(NATIVE_PLAYBACK_ERRORS)})),
    })
    check(all(result["counters"][key] is None for key in NATIVE_PLAYBACK_UNMEASURED))
    if result["native_epoch"] is None:
        check(all(value is None for value in result["counters"].values()))
        check(all(value is None for value in result["ages_ms"].values()))
    check(result["last_error"] is None or result["phase"] == "error")
    return result


def print_preparation_summary(data):
    def observed(value):
        return "not reported" if value is None else str(value)

    print("Playback preparation: " + data["phase"] + "; attempt generation: " + observed(data["attempt_generation"]))
    print("  Last failure: " + observed(data["last_failure"]) + "; cause: " + observed(data["cause"]))
    retry = data["retry"]
    if retry["pending"]:
        print("  Retry: pending; failures: " + str(retry["failures"]) + "; retry after: " + str(retry["retry_after_ms"]) + " ms")
    else:
        print("  Retry: no pending retry reported; stop reason is not reported.")


def print_native_playback_summary(data, runtime):
    def measured(value, unit=""):
        return "NOT OBSERVED" if value is None else str(value) + (" " + unit if unit else "")

    print("Native playback runtime: " + runtime)
    print("  Phase: " + data["phase"] + "; native load epoch: " + measured(data["native_epoch"]))
    labels = (
        ("video_demuxed_units", "Video demuxed", "units"),
        ("audio_demuxed_units", "Audio demuxed", "units"),
        ("video_submitted_units", "Video submitted", "units"),
        ("audio_submitted_units", "Audio submitted", "units"),
        ("video_position_events", "Video position callbacks", "events"),
        ("video_displayed_reports", "Displayed callbacks", "reports"),
        ("video_displayed_frames", "Displayed interval sum", "frames"),
        ("video_decoded_frames", "Video decoded", "frames"),
        ("audio_decoded_frames", "Audio decoded", "frames"),
        ("audio_presented_frames", "Audio presented", "frames"),
    )
    for key, label, unit in labels:
        print("  " + label + ": " + measured(data["counters"][key], unit))
    for key, label in (("video_submission", "Video submission"), ("audio_submission", "Audio submission"),
                       ("video_position_event", "Video position callback"), ("video_displayed_report", "Displayed callback")):
        print("  " + label + " age: " + measured(data["ages_ms"][key], "ms"))
    pending = data["pending_command"]
    print("  Pending command: " + (pending["stage"] if pending is not None else "none reported"))
    print("  Pending command age: " + measured(pending["age_ms"] if pending is not None else None, "ms"))
    error = data["last_error"]
    print("  Current error: " + (error["code"] if error is not None else "none reported"))
    print("  Runtime-reported measurements; physical display and audio remain unverified.")


def local_source_metadata(raw, runtime):
    """Read only the optional, bounded status projection; never expose raw status."""
    check(isinstance(raw, dict) and isinstance(runtime, str)
          and re.fullmatch(r"[a-z0-9-]{1,64}", runtime) is not None)
    data = raw.get("local_source_diagnostics")
    try:
        size = len(json.dumps(data, ensure_ascii=False, allow_nan=False,
                              separators=(",", ":")).encode("utf-8"))
    except (TypeError, ValueError, RecursionError, UnicodeEncodeError):
        raise InvalidData() from None
    check(size <= 4096)

    def opaque_id(value):
        check(isinstance(value, str) and REQUEST.fullmatch(value) is not None)
        return value

    def descriptor(value):
        row = exact(value, {
            "kind": enum(["empty", "direct", "compatibility", "blob", "other", "unavailable"]),
            "itemId": nullable(opaque_id), "sourceId": nullable(opaque_id),
            "endpointMatch": enum(["match", "mismatch", "unknown", "not_applicable"]),
        })
        local = row["kind"] in ("direct", "compatibility")
        if local:
            check(row["endpointMatch"] != "not_applicable")
        else:
            check(row["endpointMatch"] == ("unknown" if row["kind"] == "unavailable" else "not_applicable"))
        if not local or row["endpointMatch"] != "match":
            check(row["itemId"] is None and row["sourceId"] is None)
        check(row["sourceId"] is None or row["itemId"] is not None)
        return row

    result = exact(data, {
        "version": number(1, 1, True), "runtime": enum([runtime]),
        "capturedAt": number(integral=True), "consistent": boolean,
        "generation": nullable(number(integral=True)), "handleId": nullable(number(integral=True)),
        "currentSource": descriptor, "requestedSource": descriptor,
        "mediaErrorCode": nullable(number(1, 4, True)),
        "codecs": lambda value: exact(value, {
            "h264": nullable(enum(["", "maybe", "probably"])),
            "hevc": nullable(enum(["", "maybe", "probably"])),
        }),
    })
    if not result["consistent"]:
        check(all(result[key]["kind"] == "unavailable" for key in ("currentSource", "requestedSource")))
        check(all(result[key] is None for key in ("generation", "handleId", "mediaErrorCode")))
        check(all(value is None for value in result["codecs"].values()))
    return result


def print_local_source_summary(data):
    print("Local source runtime: " + data["runtime"])
    print("  Snapshot: " + ("consistent" if data["consistent"] else "changed while sampling; identity unavailable"))
    for key, label in (("currentSource", "Attached"), ("requestedSource", "Assigned")):
        source = data[key]
        print("  " + label + ": " + source["kind"] + "; endpoint " + source["endpointMatch"])
        print("    Item: " + (source["itemId"] or "NOT OBSERVED")
              + "; source: " + (source["sourceId"] or "NOT OBSERVED"))
    print("  Media error code: " + (str(data["mediaErrorCode"]) if data["mediaErrorCode"] is not None else "NOT OBSERVED"))
    for key, label in (("h264", "H.264"), ("hevc", "HEVC")):
        hint = data["codecs"][key]
        print("  " + label + " capability hint: " + ("NOT OBSERVED" if hint is None else hint or "unsupported"))
    print("  Capability hints do not confirm that this file can play. No media was fetched.")


def snapshot_metadata(raw, runtime, section):
    data = inspection_data(raw, runtime, section)
    result = project(data, SNAPSHOT)
    check(result["runtime"] == runtime)
    check(len({row["lane"] for row in result["media"]["lanes"]}) == len(result["media"]["lanes"]))
    check(len({row["name"] for row in result["capabilities"]}) == len(result["capabilities"]))
    return result


def companion_metadata(raw):
    def error_code(value):
        check(isinstance(value, str) and (value == "" or COMPANION_ERROR.fullmatch(value)))
        return value
    return exact(raw, {
        "active": boolean,
        "state": enum(["metadata", "select", "preparing", "ready", "error", "unknown"]),
        "error": error_code, "downloaded": nullable(number(integral=True)),
        "total": nullable(number(integral=True)),
    })


def provider_metadata(raw, runtime):
    """Validate the producer's public DTO, never the enclosing status payload."""
    try:
        check(len(json.dumps(raw, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")) <= 16384)
        integer = number(integral=True)
        catalog = {
            "view": enum(["channels", "categories", "streams"]), "loadedCount": integer,
            "nextCursor": nullable(integer), "busy": boolean, "autoPages": boolean,
            "selectedIndex": nullable(integer),
        }
        lookup = {
            "id": integer, "ageMs": integer,
            "state": enum(["pending", "ready", "empty", "failed", "unsupported", "cancelled"]),
            "movieIdKind": enum(["imdb", "tmdb", "custom", "unknown"]),
            "addonCount": number(0, 8, True), "failedAddons": number(0, 8, True),
            "skippedAddons": number(0, 8, True), "unsupportedCount": integer, "playableCount": integer,
        }
        request = {
            "id": integer, "lookupId": integer, "addonIndex": number(0, 7, True),
            "stage": enum(["manifest", "stream"]),
            "outcome": enum(["pending", "ok", "http_error", "transport_error", "timeout", "invalid_response", "cancelled"]),
            "httpStatus": nullable(number(100, 599, True)), "ageMs": integer,
            "durationMs": nullable(integer), "responseBytes": nullable(integer),
        }
        fields = {
            "version": number(1, 1, True), "runtime": token, "capturedAt": integer,
            "available": boolean, "provider": nullable(enum(["torrent"])),
            "catalog": nullable(lambda value: exact(value, catalog)),
            "lookup": nullable(lambda value: exact(value, lookup)),
            "requests": array(lambda value: exact(value, request), 16), "requestsDropped": integer,
        }
        if isinstance(raw, dict) and "companion" in raw:
            fields["companion"] = nullable(companion_metadata)
        result = exact(raw, fields)
        check(result["runtime"] == runtime)
        if not result["available"]:
            check(result["provider"] is None and result["catalog"] is None and result["lookup"] is None
                  and result["requests"] == [] and result["requestsDropped"] == 0
                  and result.get("companion") is None)
        else:
            check(result["provider"] == "torrent")
        if result["lookup"] is None:
            check(not result["requests"] and result["requestsDropped"] == 0)
        else:
            check(all(row["lookupId"] == result["lookup"]["id"] for row in result["requests"]))
            check(all(row["addonIndex"] < result["lookup"]["addonCount"] for row in result["requests"]))
        ids = [row["id"] for row in result["requests"]]
        check(all(left < right for left, right in zip(ids, ids[1:])))
        return result
    except (ValueError, TypeError, KeyError, UnicodeError, OverflowError, RecursionError):
        raise InvalidData() from None


def provider_status_metadata(raw, caps):
    """Keep provider v1 independent of the optional sibling wire envelope."""
    check(isinstance(raw, dict) and isinstance(raw.get("diagnostics"), dict))
    diagnostics = raw["diagnostics"]
    provider = diagnostics.get("provider")
    runtime = caps["player"]["runtime"]
    if "companion" not in diagnostics:
        return provider_metadata(provider, runtime)
    # Never revive a nested legacy sample when the sibling exists but fails.
    if isinstance(provider, dict):
        provider = {key: value for key, value in provider.items() if key != "companion"}
    result = provider_metadata(provider, runtime)
    result["companion"] = None
    if not result["available"] or caps.get("companion_diagnostics") != {"version": 1}:
        return result
    try:
        raw_companion = diagnostics["companion"]
        check(len(json.dumps(raw_companion, ensure_ascii=False, allow_nan=False,
                             separators=(",", ":")).encode("utf-8")) <= 2048)
        companion = exact(raw_companion, {
            "version": number(1, 1, True), "runtime": token,
            "capturedAt": number(integral=True), "session": nullable(companion_metadata),
        })
        check(companion["runtime"] == runtime)
        result["companion"] = companion["session"]
    except (InvalidData, ValueError, TypeError, KeyError, UnicodeError, OverflowError, RecursionError):
        pass
    return result


def provider_verdict(observations):
    return "observed" if any(row.get("status") == "observed" and row["data"]["available"]
                             for row in observations) else "unknown"


def provider_correlation(observations, provider_observations, debug_observations):
    groups = [observations, provider_observations, debug_observations]
    runtimes = [[row["runtime"] for row in group if row.get("lane") == "web"
                 and row.get("status") == "observed"] for group in groups]
    if not all(runtimes):
        return "unavailable"
    return "matched" if len({runtime for group in runtimes for runtime in group}) == 1 else "mixed"


def operation_metadata(raw, runtime, operation_id):
    result = project(inspection_data(raw, runtime, "operation"), {
        "operation_id": enum([operation_id]),
        "state": enum("unknown accepted invoked observed rejected unsupported expired".split()),
        "action": nullable(enum("command play provider profile profile_settings provider_settings player_settings player_settings_patch plex_folders kiosk restart lifecycle input playback aspect play_catalog play_archive_catalog vportal vportal_search vportal_random plex_queue plex_library local_media favorites vportal_queue maintenance torrent_catalog torrent_indexer".split())),
        "evidence": {"kind": enum("none handler_completed media_progress runtime_changed".split()),
                     "generation": nullable(number(integral=True)), "position": nullable(number(0, 315576000))},
    })
    evidence = result["evidence"]
    check(result["state"] != "observed" or evidence["kind"] in ("media_progress", "runtime_changed"))
    check(evidence["kind"] != "media_progress" or evidence["generation"] is not None and evidence["position"] is not None)
    return result


def native_metadata(api, raw, operation, expected_runtime=None):
    try:
        data = api.android_metadata(raw, "maintenance", {"operation": operation})
    except api.Error:
        raise InvalidData() from None
    if operation == "logs":
        # The legacy native projector permits null optional values. Log entries
        # used as workbench evidence must still have typed event/time fields.
        for row in data["events"]:
            check(isinstance(row, dict) and isinstance(row.get("event"), str))
            number()(row.get("time"))
        runtimes = [data.get("runtime")] + [row.get("runtime") for row in data["events"]]
        available = isinstance(expected_runtime, str) and all(isinstance(value, str) and value for value in runtimes)
        correlation = ("matched" if all(value == expected_runtime for value in runtimes) else "mismatch") if available else "unavailable"
        return {"version": 1, "events": [{key: row[key] for key in ("time", "event", "runtime", "boot_id") if key in row}
                for row in data["events"] if row.get("event") in NATIVE_EVENTS and "time" in row],
                "unknown_events_omitted": sum(row.get("event") not in NATIVE_EVENTS for row in data["events"]),
                "runtime_correlation": correlation}
    # Do not export provider titles, URLs, arbitrary event text or queue contents.
    result = {key: data[key] for key in ("version", "agent_version", "runtime", "boot_id", "operation_history_reset", "app_pid", "uptime_seconds",
              "battery_percent", "watchdog_suspended", "watchdog_attempts", "webview_responsive", "system_evidence", "updates") if key in data}
    player = data.get("player")
    if isinstance(player, dict):
        result["player"] = {}
        if type(player.get("ready")) is bool:
            result["player"]["ready"] = player["ready"]
        if isinstance(player.get("video"), dict):
            result["player"]["video"] = {key: value for key, value in player["video"].items() if key != "source"}
    if isinstance(player, dict) and isinstance(player.get("decoder"), dict):
        result["player"]["decoder"] = player["decoder"]
    result["media_identity_available"] = False
    identity = player.get("identity") if isinstance(player, dict) else None
    if identity is not None:
        check(type(identity.get("version")) is int and identity["version"] == 1 and type(identity.get("available")) is bool)
        if identity["available"]:
            check(identity.get("consistent") is True and isinstance(identity.get("web_runtime"), str)
                  and identity.get("kind") in ("live", "archive", "vod"))
            number(integral=True)(identity.get("generation"))
            number(integral=True)(identity.get("handle_id"))
            number(1)(identity.get("captured_at"))
        result["player"]["identity"] = identity
        result["media_identity_available"] = identity["available"]
    result["physical_display_verified"] = False
    return result


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


class Workbench:
    def __init__(self, api, client, device, timeout):
        self.api, self.client, self.device = api, client, device
        self.deadline = time.monotonic() + timeout

    def native_target(self):
        bindings = self.client.config.get("native_devices", {})
        if not isinstance(bindings, dict):
            raise ObservationError("invalid_native_binding")
        native = bindings.get(self.device)
        if native is None:
            raise ObservationError("not_bound")
        if (not isinstance(native, str) or native == self.device or native in bindings or self.device in bindings.values()
                or sum(target == native for target in bindings.values()) != 1
                or not any(row.get("id") == native for row in self.client.credentials.get("devices", []))):
            raise ObservationError("invalid_native_binding")
        return native

    def request(self, target, action, params, deadline, receipts):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise ObservationError("deadline_exceeded")
        previous = self.client.timeout
        try:
            self.client.timeout = remaining
            receipt = self.client.call_receipt(target, action, params)
            check(isinstance(receipt, dict) and isinstance(receipt.get("request_id"), str)
                  and REQUEST.fullmatch(receipt["request_id"]) and receipt.get("status") == "ok")
            receipts.append({"request_id": receipt["request_id"], "action": action, "status": "ok"})
            if action == "inspect" and params.get("section") == "native_playback":
                check(isinstance(receipt.get("data"), dict) and "error" not in receipt["data"])
            if time.monotonic() >= deadline:
                raise ObservationError("deadline_exceeded")
            return receipt["data"]
        except self.api.Error as exc:
            request_id = getattr(exc, "request_id", None)
            if isinstance(request_id, str) and REQUEST.fullmatch(request_id):
                receipts.append({"request_id": request_id, "action": action, "status": "unconfirmed"})
            if action == "playback_preparation_diagnostics" and isinstance(exc, (self.api.PlayerRejected, self.api.PlayerUnsupported)):
                try:
                    checked = self.api.preparation_metadata(getattr(exc, "data", None), params,
                                                            "rejected" if isinstance(exc, self.api.PlayerRejected) else "unsupported")
                except self.api.Error:
                    raise InvalidData() from None
                raise ObservationError(checked["error"]) from None
            if action == "inspect" and isinstance(exc, (self.api.PlayerRejected, self.api.PlayerUnsupported)):
                # Even negative observations need the runtime/section fence.
                # Unbound legacy errors must not be attributed to this page.
                data = getattr(exc, "data", None)
                check(isinstance(data, dict) and "error" in data)
                if params.get("section") == "native_playback":
                    allowed = ("unsupported",) if isinstance(exc, self.api.PlayerUnsupported) else ("invalid_request", "runtime_mismatch", "unavailable")
                    check(data["error"] in allowed)
                inspection_data(data, params["runtime"], params["section"], params["version"])
            raise
        finally:
            self.client.timeout = previous

    def reason(self, exc):
        if isinstance(exc, ObservationError):
            return exc.reason
        if isinstance(exc, (InvalidData, ValueError, TypeError, KeyError, OverflowError, RecursionError)):
            return "invalid_response"
        if isinstance(exc, self.api.PlayerUnsupported):
            return "unsupported"
        if isinstance(exc, self.api.PlayerRejected):
            reason = exc.data.get("error") if isinstance(exc.data, dict) else None
            return reason if reason in ("invalid_request", "runtime_mismatch", "unsupported", "unavailable") else "rejected"
        if isinstance(exc, self.api.RequestError):
            return exc.reason if exc.reason in ("controller_unavailable", "controller_http_error", "request_pending_timeout",
                                                "receipt_missing", "unauthorized", "rate_limited", "invalid_response") else "unavailable"
        if isinstance(exc, self.api.TransportError):
            return "controller_unavailable"
        if isinstance(exc, self.api.HTTPError):
            if exc.code in (400, 404, 405, 422):
                return "unsupported_controller"
            if exc.code in (401, 403):
                return "unauthorized"
            if exc.code == 429:
                return "rate_limited"
            return "controller_http_error"
        return "unavailable"

    def observe_lane(self, lane, section, deadline, logs=False, operation_id=None, debug_version=1):
        observation = {"lane": lane, "source": "runtime_reported", "observed_at": now(),
                       "status": "unknown", "requests": []}
        receipts = observation["requests"]
        try:
            if lane == "native":
                target = self.native_target()
                raw = self.request(target, "maintenance", {"operation": "health"}, deadline, receipts)
                if section == "operation":
                    try:
                        checked = self.api.android_metadata(raw, "maintenance", {"operation": "health"})
                        data = self.api.native_operation_metadata(checked, operation_id)
                    except self.api.Error:
                        raise InvalidData() from None
                else:
                    data = native_metadata(self.api, raw, "health")
            else:
                raw = self.request(self.device, "capabilities", {}, deadline, receipts)
                caps = self.api.capabilities_metadata(raw)
                observation["capabilities"] = caps
                supported = (caps.get("playback_preparation_diagnostics") == {"version": 1} if section == "preparation" else
                             caps.get("local_source_diagnostics") == {"version": 1} if section == "local_source" else
                             caps.get("native_playback_diagnostics") == {"version": 1} if section == "native_playback" else
                             "provider_diagnostics" in caps if section == "provider" else
                             "debug" in caps if section == "debug" else section in caps.get("inspect", {}).get("sections", []))
                if not supported:
                    raise ObservationError("unsupported")
                if section == "debug":
                    strongest = strongest_debug_version(caps)
                    if debug_version == "auto":
                        debug_version = strongest
                    elif debug_version == 2:
                        if strongest < 2:
                            raise ObservationError("unsupported")
                        debug_version = strongest
                    elif debug_version > strongest:
                        raise ObservationError("unsupported")
                if section == "local_source":
                    raw = self.request(self.device, "status", {}, deadline, receipts)
                    data = local_source_metadata(raw, caps["player"]["runtime"])
                elif section == "preparation":
                    params = {"version": 1, "runtime": caps["player"]["runtime"]}
                    raw = self.request(self.device, "playback_preparation_diagnostics", params, deadline, receipts)
                    try:
                        data = self.api.preparation_metadata(raw, params)
                    except self.api.Error:
                        raise InvalidData() from None
                elif section == "provider":
                    raw = self.request(self.device, "status", {}, deadline, receipts)
                    data = provider_status_metadata(raw, caps)
                else:
                    params = {"version": debug_version if section == "debug" else 1, "runtime": caps["player"]["runtime"], "section": section}
                    if section == "operation":
                        params["operation_id"] = operation_id
                    raw = self.request(self.device, "inspect", params, deadline, receipts)
                    data = (native_playback_metadata(raw, caps["player"]["runtime"]) if section == "native_playback"
                            else debug_metadata(raw, caps["player"]["runtime"], debug_version) if section == "debug"
                            else operation_metadata(raw, caps["player"]["runtime"], operation_id) if section == "operation"
                            else snapshot_metadata(raw, caps["player"]["runtime"], section))
            observation.update(status="observed", data=data, runtime=data["runtime"] if lane == "native" or section not in ("operation", "native_playback") else caps["player"]["runtime"])
            if logs and lane == "native":
                try:
                    raw = self.request(target, "maintenance", {"operation": "logs"}, deadline, receipts)
                    observation["logs"] = native_metadata(self.api, raw, "logs", data["runtime"])
                except (self.api.Error, ObservationError, InvalidData, ValueError, TypeError, KeyError, OverflowError, RecursionError) as exc:
                    observation["logs_error"] = self.reason(exc)
        except (self.api.Error, ObservationError, InvalidData, ValueError, TypeError, KeyError, OverflowError, RecursionError) as exc:
            observation["reason"] = self.reason(exc)
        return observation

    def observe(self, lane="auto", section="snapshot", logs=False, operation_id=None, debug_version=1):
        # Split the original budget: an offline page must not starve a native agent.
        lanes = [lane] if lane != "auto" else ["web", "native"]
        results = []
        for index, name in enumerate(lanes):
            remaining = max(0, self.deadline - time.monotonic())
            deadline = time.monotonic() + remaining / (len(lanes) - index)
            results.append(self.observe_lane(name, section, deadline, logs, operation_id, debug_version))
        return results

    def diag(self):
        """One redacted status snapshot plus supported passive native evidence."""
        receipts = []
        raw = self.request(self.device, "capabilities", {}, self.deadline, receipts)
        caps = self.api.capabilities_metadata(raw)
        params = {"playback_failure_version": 3} if caps.get("playback_failure_versions") == [2, 3] else {}
        raw_status = self.request(self.device, "status", params, self.deadline, receipts)
        status = diag_status(raw_status)
        diagnostics = {}
        for name, supported in DIAG_SECTIONS:
            if supported(caps) and self.deadline > time.monotonic():
                diagnostics[name] = self.observe("web", name)[0]
        return {"capabilities": caps, "status": status, "timeline": diag_timeline(raw_status),
                "diagnostics": diagnostics, "requests": receipts}


def diag_value(value, depth=0):
    """Redact and bound a status value: no credential-shaped keys or long text."""
    check(depth <= 6)
    if isinstance(value, dict):
        check(len(value) <= 64)
        out = {}
        for key, item in value.items():
            check(isinstance(key, str) and 1 <= len(key) <= 64)
            if any(part in key.casefold() for part in (
                    "url", "uri", "token", "password", "secret", "credential",
                    "path", "host", "address", "user")):
                continue
            out[key] = diag_value(item, depth + 1)
        return out
    if isinstance(value, list):
        check(len(value) <= 128)
        return [diag_value(item, depth + 1) for item in value]
    if isinstance(value, str):
        check(len(value) <= 512)
        return value
    check(value is None or isinstance(value, (bool, int, float)))
    return value


def diag_status(raw):
    check(isinstance(raw, dict))
    result = {field: diag_value(raw[field]) for field in DIAG_STATUS_FIELDS if field in raw}
    check(isinstance(result.get("uuid"), str) and 1 <= len(result["uuid"]) <= 128)
    check(isinstance(result.get("ready"), bool))
    if "channels" in result:
        check(isinstance(result["channels"], int) and not isinstance(result["channels"], bool)
              and 0 <= result["channels"] <= SAFE_INTEGER)
    return result


def diag_timeline(status):
    """Bounded typed events from the player's safe status; no free text or URLs."""
    entries = []
    activity = status.get("command_activity")
    if isinstance(activity, dict) and isinstance(activity.get("entries"), list):
        for row in activity["entries"][:16]:
            if not isinstance(row, dict):
                continue
            entry = {"kind": "input"}
            for key in ("age_ms", "sequence", "action", "result", "request_id"):
                value = row.get(key)
                if key == "action" and isinstance(value, str):
                    entry["code"] = value
                elif key in ("age_ms", "sequence") and isinstance(value, int) and not isinstance(value, bool) and value >= 0:
                    entry[key] = value
                elif key in ("result", "request_id") and isinstance(value, str):
                    entry[key] = value
            entries.append(entry)
    preplay = status.get("preplay")
    if isinstance(preplay, dict):
        entry = {"kind": "playback"}
        phase = preplay.get("phase")
        if isinstance(phase, str):
            entry["code"] = phase
        failure = preplay.get("last_failure")
        if isinstance(failure, str):
            entry["result"] = failure
        elapsed = preplay.get("phase_elapsed_ms")
        if isinstance(elapsed, int) and not isinstance(elapsed, bool) and elapsed >= 0:
            entry["age_ms"] = elapsed
        if len(entry) > 1:
            entries.append(entry)
    entries.sort(key=lambda row: row.get("age_ms", 0), reverse=True)
    return entries[:24]


def print_diag_summary(result):
    print("Diagnostics captured: " + str(result.get("completed_at", "unknown")))
    status = result.get("status", {})
    print("Player: " + str(status.get("uuid", "unknown")) + "; ready="
          + str(status.get("ready", "unknown")).lower() + "; channels=" + str(status.get("channels", "?")))
    capabilities = result.get("capabilities", {})
    markers = [key for key in ("native_playback_diagnostics", "playback_preparation_diagnostics",
                              "local_source_diagnostics", "provider_diagnostics",
                              "native_playback_capture", "playback_failure_versions")
               if key in capabilities]
    print("Capabilities: " + (", ".join(markers) if markers else "none reported") + ".")
    timeline = result.get("timeline", [])
    print("Timeline events: " + str(len(timeline)) + ".")
    for row in timeline[:8]:
        print("  " + row.get("kind", "event") + ": " + str(row.get("code", "unknown"))
              + " (" + str(row.get("age_ms", "?")) + " ms)")
    for name, row in sorted((result.get("diagnostics") or {}).items()):
        print("  " + name + ": " + row.get("status", "unknown")
              + (" (" + row["reason"] + ")" if row.get("reason") else "") + ".")


def health_verdict(observations):
    failed, unknown = False, False
    checked = 0
    for row in observations:
        if row.get("reason") == "not_bound":
            continue
        checked += 1
        if row["status"] != "observed":
            unknown = True
        elif row["lane"] == "web":
            unknown |= not row["data"]["consistent"]
        else:
            failed |= row["data"]["webview_responsive"] is False
    return "fail" if failed else "unknown" if unknown or not checked else "pass"


def native_progress_verdict(before, after, sample_interval=None):
    """Observe one native WebView's decoder; surface/audio counters are not proof."""
    if (len(before) != 1 or len(after) != 1
            or any(row.get("lane") != "native" or row.get("status") != "observed"
                   for row in (before[0], after[0]))):
        return "unknown", "media_identity_unavailable"
    schema = {
        "version": number(1, 1, True), "runtime": token, "boot_id": token,
        "app_pid": number(1, 2147483647, True), "uptime_seconds": number(0.001),
        "webview_responsive": boolean, "media_identity_available": boolean,
        "system_evidence": {"app_pid": number(1, 2147483647, True),
                            "captured_uptime_seconds": number(0.001)},
        "player": {
            "ready": boolean,
            "identity": {"version": number(1, 1, True), "available": boolean,
                         "consistent": boolean, "web_runtime": token,
                         "generation": number(integral=True), "handle_id": number(integral=True),
                         "kind": enum(["live", "archive", "vod"]),
                         "captured_at": number(1, SAFE_INTEGER, True)},
            "decoder": {"source": enum(["html_video"])},
            "video": {"position": number(0, 315576000), "paused": boolean, "ended": boolean,
                      "ready": number(0, 4, True), "error": number(0, 4, True),
                      "width": number(1, 32768, True), "height": number(1, 32768, True)},
        },
    }
    try:
        a, b = [project(row.get("data"), schema) for row in (before[0], after[0])]
        for value in (a, b):
            check(re.fullmatch(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}", value["boot_id"]))
    except InvalidData:
        # Old agents and incomplete health replies remain useful to inspect,
        # but cannot establish continuity for this scenario.
        return "unknown", "media_identity_unavailable"
    if (not isinstance(sample_interval, (tuple, list)) or len(sample_interval) != 2
            or any(type(value) not in (int, float) or not math.isfinite(value) for value in sample_interval)
            or not 0 <= sample_interval[0] <= sample_interval[1] <= 300 or sample_interval[1] == 0):
        return "unknown", "host_sample_interval_unavailable"
    ia, ib = a["player"]["identity"], b["player"]["identity"]
    if (any(a[key] != b[key] for key in ("runtime", "boot_id", "app_pid"))
            or any(ia[key] != ib[key] for key in ("web_runtime", "generation", "handle_id", "kind"))
            or any(not value["media_identity_available"] or not value["player"]["identity"]["available"]
                   or not value["player"]["identity"]["consistent"]
                   or value["system_evidence"]["app_pid"] != value["app_pid"] for value in (a, b))):
        return "unknown", "media_identity_changed_or_unavailable"
    elapsed = (ib["captured_at"] - ia["captured_at"]) / 1000
    uptime_elapsed = b["uptime_seconds"] - a["uptime_seconds"]
    collected_elapsed = (b["system_evidence"]["captured_uptime_seconds"]
                         - a["system_evidence"]["captured_uptime_seconds"])
    if elapsed <= 0 or uptime_elapsed <= 0 or collected_elapsed <= 0:
        return "unknown", "observation_changed_or_stale"
    if (any(not sample_interval[0] - 1 <= delta <= sample_interval[1] + 1
            for delta in (elapsed, uptime_elapsed, collected_elapsed))
            or any(not 0 <= value["system_evidence"]["captured_uptime_seconds"] - value["uptime_seconds"]
                   <= sample_interval[1] + 1 for value in (a, b))):
        return "unknown", "sample_clock_discontinuity"
    if any(not value["webview_responsive"] or not value["player"]["ready"] for value in (a, b)):
        return "unknown", "decoder_state_unavailable"
    va, vb = a["player"]["video"], b["player"]["video"]
    if any(value["paused"] or value["ended"] or value["ready"] < 2 or value["error"] != 0 for value in (va, vb)):
        return "unknown", "media_not_continuously_playing"
    delta = vb["position"] - va["position"]
    if delta < 0 or delta > sample_interval[1] * 4 + 1:
        return "unknown", "position_discontinuity"
    if delta == 0:
        return "fail", "media_did_not_progress"
    return "pass", "same_native_media_progress_observed"


def progress_verdict(before, after, sample_interval=None):
    # Only an explicitly selected native lane has this shape. Auto retains web
    # authority even when its web observation fails and native health succeeds.
    if (len(before) == 1 and len(after) == 1
            and before[0].get("lane") == "native" and after[0].get("lane") == "native"):
        return native_progress_verdict(before, after, sample_interval)
    first = next((row for row in before if row["lane"] == "web" and row["status"] == "observed"), None)
    last = next((row for row in after if row["lane"] == "web" and row["status"] == "observed"), None)
    if not first or not last:
        return "unknown", "media_identity_unavailable"
    a, b = first["data"], last["data"]
    if any("invalid_sample" in value["reasons"]
           or type(value["capturedAt"]) not in (int, float)
           or not math.isfinite(value["capturedAt"]) or value["capturedAt"] <= 0
           or type(value["collectionMs"]) not in (int, float)
           or not math.isfinite(value["collectionMs"]) or not 0 <= value["collectionMs"] <= 60000
           for value in (a, b)):
        return "unknown", "sample_clock_unavailable"
    if (not isinstance(sample_interval, (tuple, list)) or len(sample_interval) != 2
            or any(type(value) not in (int, float) or not math.isfinite(value) for value in sample_interval)
            or not 0 <= sample_interval[0] <= sample_interval[1] <= 300 or sample_interval[1] == 0):
        return "unknown", "host_sample_interval_unavailable"
    if (not a["consistent"] or not b["consistent"] or a["runtime"] != b["runtime"]
            or a["media"]["generation"] is None or a["media"]["generation"] != b["media"]["generation"]):
        return "unknown", "media_identity_changed_or_unavailable"
    la = next((row for row in a["media"]["lanes"] if row["lane"] == "main"), None)
    lb = next((row for row in b["media"]["lanes"] if row["lane"] == "main"), None)
    if (not la or not lb or la["handleId"] is None or la["handleId"] != lb["handleId"]
            or la["position"] is None or lb["position"] is None):
        return "unknown", "media_identity_changed_or_unavailable"
    if (b["capturedAt"] <= a["capturedAt"] or a["media"]["kind"] != b["media"]["kind"]
            or a["media"]["kind"] in ("none", "unknown")):
        return "unknown", "observation_changed_or_stale"
    elapsed = (b["capturedAt"] - a["capturedAt"]) / 1000
    # Device wall clocks can jump. Compare them with the host's monotonic
    # collection windows, allowing one second for coarse device clocks.
    if not sample_interval[0] - 1 <= elapsed <= sample_interval[1] + 1:
        return "unknown", "sample_clock_discontinuity"
    if la["phase"] != "playing" or lb["phase"] != "playing":
        return "unknown", "media_not_continuously_playing"
    if (la["video"]["paused"] is not False or lb["video"]["paused"] is not False
            or la["video"]["ended"] is not False or lb["video"]["ended"] is not False
            or not la["video"]["exists"] or not lb["video"]["exists"]
            or la["video"]["readyState"] is None or lb["video"]["readyState"] is None
            or la["video"]["readyState"] < 2 or lb["video"]["readyState"] < 2):
        return "unknown", "decoder_state_unavailable"
    delta = lb["position"] - la["position"]
    if delta < 0:
        return "unknown", "position_discontinuity"
    if delta == 0:
        return "fail", "media_did_not_progress"
    if delta > sample_interval[1] * 4 + 1:
        return "unknown", "position_discontinuity"
    return "pass", "same_media_progress_observed"


def write_report(directory, report):
    """Create private, non-overwriting evidence. Manifest is the commit marker."""
    raw = encoded(report)
    if len(raw) > MAX_REPORT_BYTES:
        raise ObservationError("report_too_large")
    target = Path(directory).expanduser().absolute()
    directory_fd = None
    try:
        if os.name == "posix":
            # Walk with dirfds so swapping an ancestor for a symlink cannot
            # redirect an export between its check and the next write.
            directory_fd = os.open(target.anchor, os.O_RDONLY | os.O_DIRECTORY)
            for part in target.parts[1:-1]:
                next_fd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory_fd)
                os.close(directory_fd)
                directory_fd = next_fd
            try:
                os.mkdir(target.name, mode=0o700, dir_fd=directory_fd)
            except FileExistsError:
                raise ObservationError("output_exists") from None
            next_fd = os.open(target.name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory_fd)
            os.close(directory_fd)
            directory_fd = next_fd
        else:
            for parent in [*reversed(target.parents), target]:
                if parent.is_symlink() or getattr(parent, "is_junction", lambda: False)():
                    raise ObservationError("unsafe_output_path")
            try:
                target.mkdir(mode=0o700)
            except FileExistsError:
                raise ObservationError("output_exists") from None
        def save(name, data):
            temporary = "." + name + ".partial"
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
            fd = os.open(temporary if directory_fd is not None else target / temporary, flags, 0o600,
                         **({"dir_fd": directory_fd} if directory_fd is not None else {}))
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            if directory_fd is not None:
                # link is atomic and refuses to replace an existing name.
                os.link(temporary, name, src_dir_fd=directory_fd, dst_dir_fd=directory_fd, follow_symlinks=False)
                os.unlink(temporary, dir_fd=directory_fd)
            else:
                # Windows rename refuses an existing destination.
                os.rename(target / temporary, target / name)
        save("result.json", raw)
        manifest = {"version": 1, "complete": True, "files": [{"name": "result.json", "bytes": len(raw),
                     "sha256": hashlib.sha256(raw).hexdigest()}], "physical_display_verified": False}
        save("manifest.json", encoded(manifest))
        if directory_fd is not None:
            os.fsync(directory_fd)
    finally:
        if directory_fd is not None:
            os.close(directory_fd)
    return str(target)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ObservationError("invalid_arguments")


def arguments(words, json_output):
    command = words[0]
    parser = Parser(prog="ott PLAYER " + command, add_help=True,
                    epilog="Native capture: debug capture start [--duration 30], status, read, stop."
                    if command == "debug" else None)
    parser.add_argument("-j", "--json", action="store_true", default=json_output)
    lanes = {"debug": ("web",), "operation": ("web", "native")}.get(command, ("auto", "web", "native"))
    parser.add_argument("--lane", choices=lanes, default="web" if command in ("debug", "operation") else "auto")
    if command in ("doctor", "debug"):
        parser.add_argument("--provider", action="store_true", help="combine provider lookup evidence, media state and engine diagnostics")
        parser.add_argument("--out", help="save the provider diagnostic report in a new private directory")
    if command == "debug":
        parser.add_argument("--engine", action="store_true", help="request attached-engine evidence, negotiated attempt counters and safe errors and cached companion evidence when advertised")
        parser.add_argument("--native-playback", action="store_true", help="read one passive native playback sample with measured counters and event ages")
        parser.add_argument("--local-source", action="store_true", help="read assigned and attached Local source identity without reading media")
        parser.add_argument("--preparation", action="store_true", help="read one passive playback preparation and pending retry snapshot without probing media")
    if command == "inspect":
        parser.add_argument("--view", default="ui,media")
    elif command == "operation":
        parser.add_argument("operation_id")
    elif command == "bundle":
        parser.add_argument("--out", required=True)
    elif command == "diag":
        parser.add_argument("--out", help="save the redacted diagnostics report in a new private directory")
        parser.add_argument("--summary", help="print a readable summary of a saved diagnostics report")
    elif command == "test":
        parser.add_argument("action", choices=("list", "run"))
        parser.add_argument("scenario", nargs="?", choices=("health", "media-progress"))
        parser.add_argument("--duration", type=float, default=5)
        parser.add_argument("--report")
    parsed = parser.parse_args(words[1:])
    if command == "debug" and parsed.native_playback and (parsed.engine or parsed.provider):
        raise ObservationError("invalid_arguments")
    if command == "debug" and parsed.local_source and (parsed.engine or parsed.provider or parsed.native_playback):
        raise ObservationError("invalid_arguments")
    if command == "debug" and parsed.preparation and (parsed.engine or parsed.provider or parsed.native_playback or parsed.local_source):
        raise ObservationError("invalid_arguments")
    if command in ("doctor", "debug") and ((parsed.out and not parsed.provider) or (parsed.provider and parsed.lane == "native")):
        raise ObservationError("invalid_arguments")
    if command == "operation" and not REQUEST.fullmatch(parsed.operation_id):
        raise ObservationError("invalid_arguments")
    if command == "inspect":
        views = parsed.view.split(",")
        if not views or len(set(views)) != len(views) or any(view not in ("ui", "media") for view in views):
            raise ObservationError("invalid_arguments")
    if command == "diag" and parsed.out and parsed.summary:
        raise ObservationError("invalid_arguments")
    if command == "test":
        if (parsed.action == "run" and (not parsed.scenario or not parsed.report)
                or parsed.action == "list" and (parsed.scenario or parsed.report)
                or not math.isfinite(parsed.duration) or not 1 <= parsed.duration <= 30):
            raise ObservationError("invalid_arguments")
    return parsed


def print_companion_summary(data):
    companion = data.get("companion")
    if companion is None:
        print("Companion: not reported.")
        return
    print("Companion (cached): " + companion["state"] + "; lease "
          + ("active" if companion["active"] else "inactive") + ".")
    if companion["error"]:
        print("Companion error: " + companion["error"] + ".")
    downloaded = "unknown" if companion["downloaded"] is None else str(companion["downloaded"]) + " bytes"
    total = "unknown" if companion["total"] is None else str(companion["total"]) + " bytes"
    print("Companion transfer: downloaded " + downloaded + "; total " + total + ".")


def print_provider_summary(result):
    rows = result.get("provider_observations", [])
    correlation = provider_correlation(result.get("observations", []), rows, result.get("debug_observations", []))
    print("Runtime correlation: " + correlation + "; samples were collected separately.")
    for row in rows:
        if row.get("status") != "observed":
            print("Provider evidence: unavailable (" + row.get("reason", "unavailable") + ").")
            continue
        data = row["data"]
        print("Provider runtime: " + data["runtime"] + "; captured at " + str(data["capturedAt"]) + " ms.")
        if not data["available"]:
            print("Provider evidence: unavailable for the current provider.")
            continue
        print("Provider: " + data["provider"])
        print_companion_summary(data)
        catalog = data["catalog"]
        if catalog is None:
            print("Catalog: not reported.")
        else:
            selection = "none" if catalog["selectedIndex"] is None else str(catalog["selectedIndex"])
            print("Catalog: " + catalog["view"] + "; " + str(catalog["loadedCount"]) + " loaded; "
                  + ("busy" if catalog["busy"] else "idle") + "; selected index " + selection + ".")
        lookup = data["lookup"]
        if lookup is None:
            print("Source lookup: not reported.")
        else:
            print("Source lookup #" + str(lookup["id"]) + ": " + lookup["state"]
                  + "; movie ID kind " + lookup["movieIdKind"] + "; age " + str(lookup["ageMs"]) + " ms.")
            print("Addons: " + str(lookup["addonCount"]) + "; failed " + str(lookup["failedAddons"])
                  + "; skipped " + str(lookup["skippedAddons"]) + ". Sources: "
                  + str(lookup["playableCount"]) + " playable; " + str(lookup["unsupportedCount"]) + " unsupported.")
            if lookup["ageMs"] > 60000:
                print("Lookup age exceeds 60 seconds; confirm whether it belongs to the current screen.")
        for request in data["requests"]:
            status = "" if request["httpStatus"] is None else "; HTTP " + str(request["httpStatus"])
            duration = "" if request["durationMs"] is None else "; duration " + str(request["durationMs"]) + " ms"
            print("  Addon " + str(request["addonIndex"] + 1) + " / " + request["stage"] + ": "
                  + request["outcome"] + status + "; age " + str(request["ageMs"]) + " ms" + duration + ".")
        if data["requestsDropped"]:
            print("Earlier request records omitted: " + str(data["requestsDropped"]) + ".")
        failed_request = any(row["outcome"] in ("http_error", "transport_error", "timeout", "invalid_response")
                             for row in data["requests"])
        if failed_request or lookup and lookup["failedAddons"]:
            print("Finding: source requests failed; this is not a confirmed successful empty lookup.")
        elif lookup and lookup["state"] == "empty":
            print("Finding: lookup reports no playable sources; no request error was reported.")
    for row in result.get("observations", []):
        if row.get("lane") == "web" and row.get("status") == "observed":
            media = row["data"]["media"]
            print("Media: " + media["phase"] + "; generation " + str(media["generation"]) + ".")
    for row in result.get("debug_observations", []):
        if row.get("status") != "observed":
            print("Engine evidence: unavailable (" + row.get("reason", "unavailable") + ").")
        else:
            print_debug_error_summary(row["data"])
            for lane in row["data"]["media"]:
                print("Engine / " + lane["lane"] + ": " + str(lane.get("engine") or "not reported") + ".")


def print_debug_error_summary(data):
    if data.get("version") != 4:
        return
    for lane in data["media"]:
        for name in ("attempt", "lastAttempt"):
            attempt = lane[name]
            label = "  Error evidence / " + lane["lane"] + " / " + name
            if attempt is None:
                print(label + ": unavailable.")
                continue
            errors = attempt["errors"]
            for slot in ("firstFatal", "latest"):
                error = errors[slot]
                if error is None:
                    print(label + " / " + slot + ": unavailable.")
                else:
                    print(label + " / " + slot + ": " + error["engine"] + "; " + error["type"] +
                          "; " + error["detail"] + "; fatal=" + str(error["fatal"]).lower() + ".")


def run(api, client, device, words, timeout, json_output=False):
    """Passive observations, with explicitly requested capture controls routed separately."""
    command = words[0].casefold()
    command = "debug" if command == "dbg" else command
    json_output = json_output or any(word in ("-j", "--json") for word in words[1:])
    if command == "debug" and len(words) > 1 and words[1].casefold() == "capture":
        return api.native_playback_capture_module().run(api, client, device, words[2:], timeout, json_output)
    result = {"version": 1, "command": command, "device_id": device, "started_at": now(),
              "read_only": True, "physical_display_verified": False, "evaluator": "workbench-v2"}
    provider_mode = False
    native_playback_mode = False
    local_source_mode = False
    preparation_mode = False
    try:
        args = arguments([command, *words[1:]], json_output)
        json_output = args.json
        provider_mode = getattr(args, "provider", False)
        native_playback_mode = getattr(args, "native_playback", False)
        local_source_mode = getattr(args, "local_source", False)
        preparation_mode = getattr(args, "preparation", False)
        if preparation_mode:
            result["evaluator"] = "preparation-v1"
        if local_source_mode:
            result["evaluator"] = "local-source-v1"
        result["tooling"] = {"workbench_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                             "cli_sha256": hashlib.sha256(Path(api.__file__).read_bytes()).hexdigest()}
        if command == "diag" and args.summary:
            path = Path(args.summary).expanduser()
            if path.is_dir():
                path = path / "result.json"
            saved = json.loads(path.read_text(encoding="utf-8"))
            check(isinstance(saved, dict))
            print_diag_summary(saved)
            return 0
        if command == "test" and args.action == "list":
            result.update(verdict="observed", scenarios=[
                {"name": "health", "read_only": True, "checks": "management observations; native WebView responsiveness"},
                {"name": "media-progress", "read_only": True,
                 "checks": "same media identity and decoder position; web by default, explicit --lane native supported"}])
        else:
            bench = Workbench(api, client, device, timeout)
            if command == "bundle":
                result["evaluator"] = "workbench-v4"
            if provider_mode:
                result["evaluator"] = "workbench-v5"
                final_deadline = bench.deadline
                bench.deadline = time.monotonic() + max(0, final_deadline - time.monotonic()) * 0.4
                provider_observations = bench.observe("web", "provider")
                bench.deadline = time.monotonic() + max(0, final_deadline - time.monotonic()) * 0.6
                observations = bench.observe(args.lane, "snapshot")
                bench.deadline = final_deadline
                debug_observations = bench.observe("web", "debug", debug_version="auto")
                result.update(verdict=provider_verdict(provider_observations), observations=observations,
                              provider_observations=provider_observations, debug_observations=debug_observations)
            elif command == "test" and args.scenario == "media-progress":
                if timeout <= args.duration + 1:
                    raise ObservationError("insufficient_timeout")
                # Reserve both sampling windows plus the requested observation gap.
                final_deadline = bench.deadline
                bench.deadline = time.monotonic() + (timeout - args.duration) / 2
                first_started = time.monotonic()
                before = bench.observe(args.lane)
                first_finished = time.monotonic()
                bench.deadline = final_deadline
                delay = min(args.duration, max(0, bench.deadline - time.monotonic()))
                cancelled = getattr(client, "group_cancelled", None)
                if cancelled is None:
                    time.sleep(delay)
                elif cancelled.wait(delay):
                    raise KeyboardInterrupt
                second_started = time.monotonic()
                after = bench.observe(args.lane)
                second_finished = time.monotonic()
                sample_interval = (second_started - first_finished, second_finished - first_started)
                verdict, reason = progress_verdict(before, after, sample_interval)
                result.update(scenario=args.scenario, verdict=verdict, reason=reason,
                              duration_seconds=args.duration, observations=before, final_observations=after,
                              sample_interval_seconds={"min": sample_interval[0], "max": sample_interval[1]},
                              evidence_level="decoder_progress_only")
            elif command == "diag":
                result["evaluator"] = "diag-v1"
                data = bench.diag()
                result.update(verdict="observed", capabilities=data["capabilities"], status=data["status"],
                              timeline=data["timeline"], diagnostics=data["diagnostics"],
                              requests=data["requests"])
            else:
                final_deadline = bench.deadline
                if command == "bundle" and args.lane != "native":
                    bench.deadline = time.monotonic() + max(0, final_deadline - time.monotonic()) * 0.75
                observations = bench.observe(args.lane, "preparation" if preparation_mode else "local_source" if local_source_mode else "native_playback" if native_playback_mode else "debug" if command == "debug" else "doctor" if command == "doctor" else "operation" if command == "operation" else "snapshot",
                                             logs=command == "bundle", operation_id=args.operation_id if command == "operation" else None,
                                             debug_version=2 if command == "debug" and args.engine else 1)
                bench.deadline = final_deadline
                if command == "bundle":
                    if any("provider_diagnostics" in row.get("capabilities", {}) for row in observations):
                        result["evaluator"] = "workbench-v5"
                        bench.deadline = time.monotonic() + max(0, final_deadline - time.monotonic()) * 0.5
                        result["provider_observations"] = bench.observe("web", "provider")
                        bench.deadline = final_deadline
                    result["debug_observations"] = bench.observe("web", "debug", debug_version="auto") if args.lane != "native" else []
                elif command == "debug" and args.engine and any(
                        "provider_diagnostics" in row.get("capabilities", {}) for row in observations):
                    # Enrich explicit engine reads only with the remaining budget.
                    # Keep the engine's negotiation, observations and verdict intact.
                    result["provider_observations"] = bench.observe("web", "provider")
                verdict = "observed" if any(row["status"] == "observed" for row in observations) else "unknown"
                if local_source_mode and not any(row["status"] == "observed" and row["data"]["consistent"] for row in observations):
                    verdict = "unknown"
                if command == "operation":
                    result["operation_id"] = args.operation_id
                    if observations[0]["status"] == "observed":
                        result["operation_state"] = observations[0]["data"]["state"]
                        if result["operation_state"] == "unknown":
                            verdict = "unknown"
                if command == "test":
                    verdict = health_verdict(observations)
                    result["scenario"] = args.scenario
                if command == "inspect":
                    for row in observations:
                        if row["lane"] == "web" and "data" in row:
                            for section in ("ui", "media"):
                                if section not in args.view.split(","):
                                    row["data"].pop(section, None)
                result.update(verdict=verdict, observations=observations)
            result["completed_at"] = now()
            output = args.out if command in ("bundle", "diag") or provider_mode else args.report if command == "test" else None
            if output:
                try:
                    result["report_directory"] = write_report(output, result)
                except (ObservationError, InvalidData, OSError, ValueError, TypeError, KeyError, OverflowError, RecursionError) as exc:
                    # Export failure must not replace the observed media result.
                    # Keep paths and arbitrary filesystem exception text private.
                    reason = exc.reason if isinstance(exc, ObservationError) else "report_write_failed"
                    result["report_error"] = {"reason": reason}
        result.setdefault("completed_at", now())
    except (ObservationError, InvalidData, OSError, ValueError, TypeError, KeyError, OverflowError, RecursionError) as exc:
        reason = exc.reason if isinstance(exc, ObservationError) else "output_or_validation_failed"
        result.update(verdict="error", reason=reason, completed_at=now())
    raw = encoded(result)
    if len(raw) > MAX_REPORT_BYTES:
        result = {"version": 1, "verdict": "error", "reason": "report_too_large", "read_only": True,
                  "physical_display_verified": False, "evaluator": "workbench-v2"}
    if json_output:
        print(encoded(result).decode("utf-8"), end="")
    else:
        print("Workbench " + command + ": " + result["verdict"])
        if result.get("reason"):
            print("Reason: " + result["reason"])
        for row in result.get("observations", []):
            print("  " + row["lane"] + ": " + row["status"] + (" (" + row["reason"] + ")" if row.get("reason") else ""))
            if command == "debug" and row["status"] == "observed" and not (native_playback_mode or preparation_mode or local_source_mode or provider_mode):
                print_debug_error_summary(row["data"])
            if native_playback_mode and row["status"] == "observed":
                print_native_playback_summary(row["data"], row["runtime"])
            if preparation_mode and row["status"] == "observed":
                print_preparation_summary(row["data"])
            if local_source_mode and row["status"] == "observed":
                print_local_source_summary(row["data"])
        if "provider_observations" in result and (provider_mode or command == "bundle"):
            print_provider_summary(result)
        elif "provider_observations" in result:
            engine_runtimes = {row["runtime"] for row in result.get("observations", [])
                               if row.get("status") == "observed"}
            for row in result["provider_observations"]:
                if row.get("status") != "observed":
                    print("Companion evidence: unavailable (" + row.get("reason", "unavailable") + ").")
                    continue
                correlation = ("unavailable" if not engine_runtimes else
                               "matched" if engine_runtimes == {row["runtime"]} else "mixed")
                print("Companion runtime correlation: " + correlation + "; samples were collected separately.")
                print_companion_summary(row["data"])
        if result.get("scenarios"):
            for row in result["scenarios"]:
                print("  " + row["name"] + " — " + row["checks"])
        if result.get("report_directory"):
            print("Report: " + result["report_directory"])
        if result.get("report_error"):
            print("Report error: " + result["report_error"]["reason"])
        if command == "diag" and "status" in result:
            print_diag_summary(result)
        if command in ("doctor", "inspect", "operation", "debug") and not provider_mode and not native_playback_mode and not local_source_mode and not preparation_mode:
            print(encoded(result).decode("utf-8"), end="")
    return 1 if result.get("report_error") else {"observed": 0, "pass": 0, "fail": 2, "unknown": 3, "error": 1}[result["verdict"]]
