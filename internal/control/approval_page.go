package control

import (
	"bytes"
	"crypto/rand"
	_ "embed"
	"encoding/hex"
	"io"
	"net/http"
	"net/url"
	"strings"
)

// approvalPage is the only human-facing document this server has. The reverse
// proxy serves it under the controller's public prefix, so every URL inside it
// is relative and no host or credential is written into the page.
//
//go:embed approval.html
var approvalPage []byte

const approvalNonceMarker = "{{NONCE}}"

// serveApprovalPage answers the address a player tells the operator to open.
// Without it that address returned a JSON 404, so the instruction could not be
// followed at all.
func (s *Server) serveApprovalPage(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet && r.Method != http.MethodHead {
		w.Header().Set("Allow", "GET, HEAD")
		failure(w, 405, "method is not allowed")
		return
	}
	var nonce [16]byte
	if _, err := rand.Read(nonce[:]); err != nil {
		failure(w, 503, "cannot render the approval page")
		return
	}
	value := hex.EncodeToString(nonce[:])
	// The page has no external resource and no credential, so a nonce-scoped
	// policy lets its own style and script run and nothing else.
	w.Header().Set("Content-Security-Policy", "default-src 'none'; style-src 'nonce-"+value+"'; script-src 'nonce-"+value+"'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
	w.Header().Set("Content-Type", "text/html; charset=utf-8")
	w.Header().Set("Referrer-Policy", "no-referrer")
	w.Header().Set("X-Frame-Options", "DENY")
	w.WriteHeader(http.StatusOK)
	if r.Method == http.MethodHead {
		return
	}
	_, _ = w.Write(bytes.ReplaceAll(approvalPage, []byte(approvalNonceMarker), []byte(value)))
}

// serveApprovalCode approves the single pending pairing that shows the typed
// code, so the operator needs no credential for the one action the player asks
// for. The code is already on the player's screen; approving still runs the same
// address and DNS checks as the authenticated route.
func (s *Server) serveApprovalCode(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		w.Header().Set("Allow", "POST")
		failure(w, 405, "method is not allowed")
		return
	}
	// Only this server's own page may approve. A browser sends Origin on POST,
	// including same-origin, so equality with the origin that served the page
	// admits it without widening allowed_origins and without any token.
	if !s.sameOrigin(r) {
		failure(w, 403, "approval requires this controller's own page")
		return
	}
	if s.registry != nil {
		s.registry.mu.Lock()
		failed := s.registry.failed
		s.registry.mu.Unlock()
		if failed {
			failure(w, 503, "device registry requires recovery")
			return
		}
	}
	s.mu.Lock()
	allowed := s.approveRate.allow(s.now(), 12)
	s.mu.Unlock()
	if !allowed {
		w.Header().Set("Retry-After", "60")
		failure(w, 429, "approval rate exceeded")
		return
	}
	b, ok := readBody(w, r)
	if !ok {
		return
	}
	var v struct {
		Code string `json:"code"`
	}
	if !diagDecode(b, &v, []string{"code"}) || len(v.Code) != 8 {
		failure(w, 400, "an eight-character code is required")
		return
	}
	id, status, message := s.pairingForCode(v.Code)
	if status != 0 {
		failure(w, status, message)
		return
	}
	// Reuse the authenticated approval unchanged: it re-checks the bound
	// controller and DNS, and it is the single place that mints a credential.
	body := []byte(`{"id":"` + id + `","code":"` + v.Code + `"}`)
	next := r.Clone(r.Context())
	next.Body = io.NopCloser(bytes.NewReader(body))
	next.ContentLength = int64(len(body))
	next.Header.Set("Content-Type", "application/json")
	s.approvePairing(w, next)
}

// pairingForCode resolves the one unapproved pairing that shows code. An unknown
// code and an expired one answer alike so the page reveals which codes exist.
func (s *Server) pairingForCode(code string) (string, int, string) {
	s.mu.Lock()
	defer s.mu.Unlock()
	s.expirePairings(s.now())
	id := ""
	matches := 0
	for candidate, p := range s.pairings {
		if p.approved || len(p.code) != len(code) {
			continue
		}
		if constantTimeEqual(p.code, code) {
			id = candidate
			matches++
		}
	}
	if matches == 1 {
		return id, 0, ""
	}
	if matches > 1 {
		return "", 409, "several players show that code; approve it with the command line"
	}
	return "", 404, "no player is waiting with that code"
}

func constantTimeEqual(left, right string) bool {
	var diff byte
	for i := 0; i < len(left); i++ {
		diff |= left[i] ^ right[i]
	}
	return diff == 0
}

// sameOrigin reports whether the request comes from the page this server serves.
// A browser always sends Origin on a POST and cannot forge it, so comparing the
// origin's host with a host this controller is published under rejects every
// other site. The scheme is deliberately ignored: TLS ends at the edge proxy,
// and that proxy may also rewrite the Host header, so the configured public
// address is the authority rather than the request.
func (s *Server) sameOrigin(r *http.Request) bool {
	origins := r.Header.Values("Origin")
	if len(origins) != 1 {
		return false
	}
	u, err := url.Parse(origins[0])
	if err != nil || u.Scheme == "" || u.Host == "" || u.User != nil || u.Path != "" || u.RawQuery != "" || u.Fragment != "" {
		return false
	}
	for _, host := range s.approvalHosts(r) {
		if strings.EqualFold(u.Host, host) {
			return true
		}
	}
	return false
}

// approvalHosts lists the hosts the approval page is reachable under. Discovery
// configuration names the public address and any aliases; the request host is
// last so a directly reached deployment still works.
func (s *Server) approvalHosts(r *http.Request) []string {
	hosts := make([]string, 0, 4)
	if s.discovery != nil {
		candidates := append([]string{s.discovery.publicURL}, s.discovery.aliases()...)
		for _, candidate := range candidates {
			if u, err := url.Parse(candidate); err == nil && u.Host != "" {
				hosts = append(hosts, u.Host)
			}
		}
	}
	if r.Host != "" {
		hosts = append(hosts, r.Host)
	}
	return hosts
}
