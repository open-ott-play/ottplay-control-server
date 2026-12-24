package control

import (
	"encoding/json"
	"os"
	"testing"
)

// Canonical accept/reject vectors shared with the Kotlin shared-core
// (shared-core/vectors/plex-request-cases.json), vendored byte-identical at
// testdata/plex-request-cases.json. The bound runtime is the fixture's
// page-123; runtime_mismatch cases exercise the host equality fence.
func TestPlexRequestCasesSharedVectors(t *testing.T) {
	raw, err := os.ReadFile("../../testdata/plex-request-cases.json")
	if err != nil {
		t.Fatal(err)
	}
	var cases []struct {
		Name   string                     `json:"name"`
		Action string                     `json:"action"`
		Params map[string]json.RawMessage `json:"params"`
		Accept bool                       `json:"accept"`
	}
	if err = json.Unmarshal(raw, &cases); err != nil || len(cases) == 0 {
		t.Fatal("invalid shared request vectors")
	}
	for _, c := range cases {
		t.Run(c.Name, func(t *testing.T) {
			accepted := false
			switch c.Action {
			case "plex_queue":
				if v := parsePlexQueueRequest(c.Params); v != nil {
					accepted = v.Runtime == "page-123"
				}
			case "plex_library":
				if v := parsePlexLibraryRequest(c.Params); v != nil {
					accepted = v.Runtime == "page-123"
				}
			default:
				t.Fatalf("unhandled action %q", c.Action)
			}
			if accepted != c.Accept {
				t.Fatalf("accept=%v, shared vector wants %v", accepted, c.Accept)
			}
		})
	}
}
