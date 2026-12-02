package control

import (
	"fmt"
	"net/http/httptest"
	"strings"
	"testing"
)

const pageOrigin = "https://controller.example.test"

// approvalRequest posts to the page's approve route with an explicit Host and
// Origin, the way a browser does. The Host header alone is not enough: the net
// HTTP server promotes it to Request.Host before the handler runs.
func approvalRequest(s *Server, origin, body string) *httptest.ResponseRecorder {
	r := httptest.NewRequest("POST", "/approve", strings.NewReader(body))
	r.Host = "controller.example.test"
	if origin != "" {
		r.Header.Set("Origin", origin)
	}
	r.Header.Set("Content-Type", "application/json")
	r.Header.Set("X-Forwarded-Proto", "https")
	w := httptest.NewRecorder()
	s.ServeHTTP(w, r)
	return w
}

func approvalGet(s *Server, path string) *httptest.ResponseRecorder {
	r := httptest.NewRequest("GET", path, nil)
	r.Host = "controller.example.test"
	r.Header.Set("X-Forwarded-Proto", "https")
	w := httptest.NewRecorder()
	s.ServeHTTP(w, r)
	return w
}

// The address a player tells the operator to open used to answer a JSON 404, so
// the instruction could not be followed. It now serves the approval page.
func TestApprovalPageAnswersTheAddressThePlayerShows(t *testing.T) {
	s := pairingServer(t)
	// The proxy strips the public prefix, so the backend sees "/" for it.
	r := approvalGet(s, "/")
	expect(t, r, 200)
	if got := r.Header().Get("Content-Type"); !strings.HasPrefix(got, "text/html") {
		t.Fatalf("content type %q", got)
	}
	body := r.Body.String()
	if !strings.Contains(body, "Approve a player") {
		t.Fatalf("page body missing: %s", body)
	}
	// No token, secret or absolute controller URL may be embedded.
	if strings.Contains(body, adminToken) || strings.Contains(body, "controller.example.test") {
		t.Fatal("page leaked installation detail")
	}
	// The nonce in the policy must match the one in the markup.
	policy := r.Header().Get("Content-Security-Policy")
	if !strings.Contains(policy, "'nonce-") {
		t.Fatalf("policy has no nonce: %q", policy)
	}
	nonce := strings.SplitN(strings.SplitN(policy, "'nonce-", 2)[1], "'", 2)[0]
	if nonce == "" || !strings.Contains(body, `nonce="`+nonce+`"`) {
		t.Fatalf("nonce %q not applied to the markup", nonce)
	}
	if !strings.Contains(policy, "frame-ancestors 'none'") {
		t.Fatalf("page may be framed: %q", policy)
	}
	// Every nonce must be unique per response so a cached copy cannot run.
	if again := approvalGet(s, "/"); again.Header().Get("Content-Security-Policy") == policy {
		t.Fatal("approval page reused a nonce")
	}
}

// A page nobody can open without a credential is not a fix, so approval by code
// must work from the controller's own page and nowhere else.
func TestApprovalPageApprovesByCodeOnlyFromItsOwnOrigin(t *testing.T) {
	s := pairingServer(t)
	c := startPairing(t, s)
	payload := fmt.Sprintf(`{"code":%q}`, c.Code)

	// Another site cannot approve, even with a correct code.
	expect(t, approvalRequest(s, "https://evil.example", payload), 403)
	// A site on the same scheme but a different host is still another origin.
	expect(t, approvalRequest(s, "https://controller.example.test.evil.example", payload), 403)
	// Neither can a request with no origin at all, such as a script.
	expect(t, approvalRequest(s, "", payload), 403)
	// A wrong code is not reported as existing.
	expect(t, approvalRequest(s, pageOrigin, `{"code":"ZZZZ9999"}`), 404)

	r := approvalRequest(s, pageOrigin, payload)
	expect(t, r, 200)
	if !strings.Contains(r.Body.String(), `"approved"`) {
		t.Fatalf("unexpected approval reply: %s", r.Body.String())
	}
	// The device receives its credential through its own claim, not the page.
	claim := redeem(s, c)
	expect(t, claim, 200)
	if strings.Contains(claim.Body.String(), adminToken) {
		t.Fatal("approval exposed the administrator token")
	}
	// A second approval fails the same way the CLI route does.
	expect(t, approvalRequest(s, pageOrigin, payload), 404)
}

// A code that two players happen to show is ambiguous; the page must not guess.
func TestApprovalPageRefusesAmbiguousCodes(t *testing.T) {
	s := pairingServer(t)
	first := startPairing(t, s)
	second := startPairing(t, s)
	s.mu.Lock()
	s.pairings[second.ID].code = first.Code
	s.mu.Unlock()
	r := approvalRequest(s, pageOrigin, fmt.Sprintf(`{"code":%q}`, first.Code))
	expect(t, r, 409)
	if !strings.Contains(r.Body.String(), "command line") {
		t.Fatalf("ambiguous code should defer to the CLI: %s", r.Body.String())
	}
}

// Approval is reachable without a credential, so it must stay bounded.
func TestApprovalPageIsRateLimited(t *testing.T) {
	s := pairingServer(t)
	c := startPairing(t, s)
	payload := fmt.Sprintf(`{"code":%q}`, c.Code)
	limited := false
	for i := 0; i < 40; i++ {
		w := approvalRequest(s, pageOrigin, payload)
		if w.Code == 429 {
			limited = true
			if w.Header().Get("Retry-After") == "" {
				t.Fatal("rate limit reply has no Retry-After")
			}
			break
		}
	}
	if !limited {
		t.Fatal("unauthenticated approval was not rate limited")
	}
}

// The API surface must keep behaving exactly as before.
// The page's POST arrives over plain HTTP from the edge proxy, so a scheme
// mismatch must not block the real page; the host check does the work.
func TestApprovalPageAcceptsTheProxyForwardedRequest(t *testing.T) {
	s := pairingServer(t)
	c := startPairing(t, s)
	r := httptest.NewRequest("POST", "/approve", strings.NewReader(fmt.Sprintf(`{"code":%q}`, c.Code)))
	r.Host = "controller.example.test"
	r.Header.Set("Origin", "http://controller.example.test")
	r.Header.Set("Content-Type", "application/json")
	// No X-Forwarded-Proto: the connection really is plain HTTP here.
	w := httptest.NewRecorder()
	s.ServeHTTP(w, r)
	expect(t, w, 200)
}

func TestApprovalPageDoesNotChangeTheApiRoutes(t *testing.T) {
	s := pairingServer(t)
	c := startPairing(t, s)
	expect(t, request(s, "GET", "/api/pairings", "", "", nil), 403)
	expect(t, approve(t, s, c), 200)
	expect(t, request(s, "POST", "/api/responses", "", `{}`, nil), 401)
	// The page itself never requires the administrator credential.
	expect(t, approvalGet(s, "/"), 200)
}
