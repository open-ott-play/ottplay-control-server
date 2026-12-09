// Package control implements an authenticated, ephemeral per-device command queue.
package control

import (
	"crypto/rand"
	"crypto/sha256"
	"crypto/subtle"
	"encoding/hex"
	"encoding/json"
	"io"
	"net/http"
	"net/url"
	"regexp"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"github.com/open-ott-play/ottplay-control-server/internal/config"
	"github.com/open-ott-play/ottplay-control-server/internal/homeassistant"
	"github.com/open-ott-play/ottplay-control-server/internal/television"
	"github.com/open-ott-play/ottplay-control-server/internal/wire"
)

const MaxBodyBytes = 16 * 1024
const MaxQueueBytes = 2 * 1024 * 1024

type entry struct {
	id      string
	data    json.RawMessage
	expires time.Time
	rpc     bool
	// Bound at enqueue time; never trust a responding page's runtime identity.
	screenshotRuntime       string
	plexQueue               *plexQueueRequest
	plexLibrary             *plexLibraryRequest
	plexServers             *plexServersRequest
	localMedia              *localMediaRequest
	localBrowser            *localBrowserRequest
	favorites               *favoritesRequest
	favoritesTransfer       *favoritesTransferRequest
	favoritesGlobal         *favoritesGlobalRequest
	favoritesGlobalRecovery *favoritesGlobalRecoveryRequest
	favoritesGlobalItems    *favoritesGlobalItemsRequest
	torrentCatalog          *torrentCatalogRequest
	torrentIndexer          *torrentIndexerRequest
	handoff                 *handoffRequest
	offlineProfile          *offlineProfileRequest
	owner, permission       string
	playbackOperation       string
	relativeSeek            *relativeSeekRequest
	inspect                 *inspectRequest
	aspect                  *aspectRequest
	mediaTracks             *mediaTracksRequest
	multiview               *multiviewRequest
	multiviewProbe          bool
	multiviewRecoveryProbe  bool
	notificationSettings    *notificationsRequest
	playerSettings          *playerSettingsRequest
	plexFolders             *plexFoldersRequest
	settingsPatch           *settingsPatchRequest
	perfCapture             *perfCaptureRequest
	nativePlaybackCapture   *nativePlaybackCaptureRequest
	playbackPreparation     *playbackPreparationRequest
	commandActivity         *commandActivityRequest
	vportalSettings         *vportalSettingsRequest
	nativeProviderSettings  *nativeProviderSettingsRequest
	category                *categoryRequest
	randomPlay              *randomPlayRequest
}
type bucket struct {
	start time.Time
	count int
}

func (b *bucket) allow(now time.Time, limit int) bool {
	if b.start.IsZero() || now.Sub(b.start) >= time.Minute {
		b.start, b.count = now, 0
	}
	if b.count >= limit {
		return false
	}
	b.count++
	return true
}

type device struct {
	stateRate      bucket
	id             string
	token          [32]byte
	queue          []entry
	lastSeen       time.Time
	rate           bucket
	results        map[string]requestResult
	resultChanged  chan struct{}
	receiptWaiters int
	notifications  notificationPresence
}

type Server struct {
	playerState            *playerStateStore
	playerStateEpoch       string
	playerStateRate        bucket
	registry               *deviceRegistry
	registryGate           sync.RWMutex
	registryView           atomic.Pointer[registrySnapshot]
	started                time.Time
	diagnostics            *diagnosticsState
	mu                     sync.Mutex
	admin                  [32]byte
	operators              []*commandOperator
	journal                *commandJournal
	devices                []*device
	origins                map[string]bool
	allowNull              bool
	ttl                    time.Duration
	maxPending, bytes      int
	resultBytes            int
	requestAudit           []requestAuditEntry
	lastTS                 float64
	globalRate, adminRate  bucket
	transportRate          bucket
	transportSlots         chan struct{}
	transportLarge         chan struct{}
	now                    func() time.Time
	discovery              *discovery
	pairings               map[string]*pairing
	pairTokens             map[string]string
	pairRates              map[string]*bucket
	publicRate, createRate bucket
	approveRate            bucket
	notificationStats      notificationCounters
	homeAssistantStatus    func() homeassistant.Snapshot
	televisions            televisionControl
	televisionSlots        chan struct{}
	notificationMedia      notificationMediaStore
}

func New(c config.Config) (*Server, error) {
	c.Defaults()
	if err := c.Validate(); err != nil {
		return nil, err
	}
	tvs, err := television.New(c.Televisions)
	if err != nil {
		return nil, err
	}
	registry, err := openDeviceRegistry(c)
	if err != nil {
		return nil, err
	}
	active := c
	var identities map[string]registryIdentity
	if registry != nil {
		identities, err = registryIdentities(c, registry.disk)
		if err != nil {
			registry.lock.Close()
			return nil, err
		}
		if err = registryRevocationReserve(c, registry.disk, identities, time.Now()); err != nil {
			registry.lock.Close()
			return nil, err
		}
		if err = registry.pruneConfiguredClaims(time.Now()); err != nil {
			registry.lock.Close()
			return nil, err
		}
		active = registryActiveConfig(c, identities)
	}
	s := &Server{started: time.Now(), admin: sha256.Sum256([]byte(c.AdminToken)), origins: make(map[string]bool), allowNull: c.AllowNullOrigin, ttl: time.Duration(c.CommandTTLSeconds) * time.Second, maxPending: c.MaxPendingPerDevice, now: time.Now, transportSlots: make(chan struct{}, 16), transportLarge: make(chan struct{}, 1)}
	s.televisions = tvs
	s.televisionSlots = make(chan struct{}, 4)
	s.configureOperators(c.Operators)
	s.registry = registry
	s.diagnostics, err = newDiagnostics(active)
	if err != nil {
		if registry != nil {
			registry.lock.Close()
		}
		return nil, err
	}
	for _, origin := range c.AllowedOrigins {
		s.origins[origin] = true
	}
	for _, d := range active.Devices {
		s.devices = append(s.devices, &device{id: d.ID, token: sha256.Sum256([]byte(d.Token))})
	}
	if registry != nil {
		s.registryView.Store(&registrySnapshot{devices: s.devices, identities: identities})
	}
	if c.Discovery != nil {
		s.discovery = newDiscovery(*c.Discovery)
		s.pairings = make(map[string]*pairing)
		s.pairTokens = make(map[string]string)
		s.pairRates = make(map[string]*bucket)
		for _, d := range c.Devices {
			s.pairTokens[d.ID] = d.Token
			s.pairRates[d.ID] = new(bucket)
		}
	}
	s.journal, err = newCommandJournal(c.Journal)
	if err != nil {
		if registry != nil {
			registry.lock.Close()
		}
		return nil, err
	}
	s.playerStateEpoch, err = registryRandom(16, false)
	if err == nil {
		s.playerState, err = openPlayerState(c.PlayerState)
	}
	if err != nil {
		_ = s.Close()
		return nil, err
	}
	if err := s.restorePlayerState(); err != nil {
		_ = s.Close()
		return nil, err
	}
	return s, nil
}

func reply(w http.ResponseWriter, status int, value any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(value)
}
func failure(w http.ResponseWriter, status int, message string) {
	reply(w, status, map[string]string{"error": message})
}

func (s *Server) cors(w http.ResponseWriter, r *http.Request, methods string, deviceRoute bool) bool {
	w.Header().Add("Vary", "Origin")
	origins := r.Header.Values("Origin")
	origin := r.Header.Get("Origin")
	if len(origins) > 1 || (len(origins) == 1 && (!s.origins[origin] && !(s.allowNull && deviceRoute && origin == "null"))) {
		failure(w, 403, "origin is not allowed")
		return false
	}
	if origin != "" {
		w.Header().Set("Access-Control-Allow-Origin", origin)
	}
	if r.Method != http.MethodOptions {
		return true
	}
	w.Header().Add("Vary", "Access-Control-Request-Method")
	w.Header().Add("Vary", "Access-Control-Request-Headers")
	wanted := r.Header.Get("Access-Control-Request-Method")
	if origin == "" || wanted == "" || !strings.Contains(","+methods+",", ","+wanted+",") {
		failure(w, 403, "preflight is not allowed")
		return false
	}
	for _, h := range strings.Split(r.Header.Get("Access-Control-Request-Headers"), ",") {
		h = strings.ToLower(strings.TrimSpace(h))
		if h != "" && h != "authorization" && h != "content-type" && h != "idempotency-key" {
			failure(w, 403, "preflight header is not allowed")
			return false
		}
	}
	w.Header().Set("Access-Control-Allow-Methods", strings.ReplaceAll(methods, ",", ", "))
	w.Header().Set("Access-Control-Allow-Headers", "Authorization, Content-Type, Idempotency-Key")
	w.Header().Set("Access-Control-Max-Age", "600")
	w.WriteHeader(http.StatusNoContent)
	return false
}

func (s *Server) authenticate(r *http.Request) (admin bool, d *device) {
	values := r.Header.Values("Authorization")
	if len(values) != 1 || !strings.HasPrefix(values[0], "Bearer ") {
		return false, nil
	}
	token := strings.TrimPrefix(values[0], "Bearer ")
	if len(token) < 32 || len(token) > 256 || strings.ContainsAny(token, " ,\t\r\n") {
		return false, nil
	}
	hash := sha256.Sum256([]byte(token))
	admin = subtle.ConstantTimeCompare(hash[:], s.admin[:]) == 1
	for _, candidate := range s.currentDevices() {
		if subtle.ConstantTimeCompare(hash[:], candidate.token[:]) == 1 {
			d = candidate
		}
	}
	return
}

func query(r *http.Request, allowed ...string) (url.Values, bool) {
	q, err := url.ParseQuery(r.URL.RawQuery)
	if err != nil {
		return nil, false
	}
	for key, values := range q {
		ok := false
		for _, a := range allowed {
			if key == a {
				ok = true
			}
		}
		if !ok || len(values) != 1 || values[0] == "" {
			return nil, false
		}
	}
	return q, true
}

func readBody(w http.ResponseWriter, r *http.Request) ([]byte, bool) {
	return readLimitedBody(w, r, MaxBodyBytes)
}

func readLimitedBody(w http.ResponseWriter, r *http.Request, limit int64) ([]byte, bool) {
	if len(r.TransferEncoding) != 0 || r.Header.Get("Transfer-Encoding") != "" || r.Header.Get("Expect") != "" {
		failure(w, 400, "unsupported request framing")
		return nil, false
	}
	if r.ContentLength > limit {
		failure(w, 413, "request body is too large")
		return nil, false
	}
	contentType := strings.TrimSpace(strings.Split(r.Header.Get("Content-Type"), ";")[0])
	if contentType != "application/json" {
		failure(w, 415, "Content-Type must be application/json")
		return nil, false
	}
	b, err := io.ReadAll(http.MaxBytesReader(w, r.Body, limit))
	if err != nil {
		failure(w, 413, "cannot read bounded request body")
		return nil, false
	}
	return b, true
}

func (s *Server) expire(now time.Time) {
	for _, d := range s.currentDevices() {
		for id, result := range d.results {
			if !now.Before(result.expires) {
				s.resultBytes -= len(result.data)
				delete(d.results, id)
			}
		}
		kept := d.queue[:0]
		for _, e := range d.queue {
			if now.Before(e.expires) {
				kept = append(kept, e)
			} else {
				s.bytes -= len(e.data)
			}
		}
		clear(d.queue[len(kept):])
		d.queue = kept
	}
}

func (s *Server) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("X-Content-Type-Options", "nosniff")
	if r.URL.Path == deviceTransportPath {
		s.serveDeviceTransport(w, r)
		return
	}
	path := strings.TrimRight(r.URL.Path, "/")
	// The address a player tells the operator to open is a page, not an API
	// route. It is answered before CORS and credentials because a browser
	// opening it sends neither.
	if path == "" || path == "/approve" {
		if path == "" {
			s.serveApprovalPage(w, r)
			return
		}
		s.serveApprovalCode(w, r)
		return
	}
	if path == "/api/device-registry" || strings.HasPrefix(path, "/api/device-registry/") {
		s.serveDeviceRegistry(w, r, path)
		return
	}
	if s.registry != nil && path != "/healthz" && path != "/readyz" && path != "/api/pairings" && path != "/api/pairings/approve" && !(path == playerStatePath && r.Method == http.MethodPost) {
		s.registryGate.RLock()
		defer s.registryGate.RUnlock()
	}
	if path == diagnosticsPrefix || strings.HasPrefix(path, diagnosticsPrefix+"/") {
		s.serveDiagnostics(w, r, path)
		return
	}
	methods := ""
	switch path {
	case "/api/discovery", "/api/pairings", "/api/pairings/approve":
		if s.discovery == nil {
			failure(w, 404, "not found")
			return
		}
		methods = "GET,POST"
		if path == "/api/pairings" {
			methods = "GET,POST,DELETE"
		}
		if path == "/api/discovery" {
			methods = "GET"
		}
		if path == "/api/pairings/approve" {
			methods = "POST"
		}
	case "/healthz", "/readyz", "/api/devices", "/api/debug", "/api/operations", requestAuditPath, "/api/notifications", "/api/notifications/media", "/api/home-assistant/status", wire.LegacyPollPath:
		methods = "GET"
	case wire.CommandPath:
		methods = "GET,POST"
	case playerStatePath:
		methods = "GET,POST"
	case "/api/requests":
		methods = "GET,POST"
	case "/api/televisions":
		methods = "GET,POST"
	case televisionChannelsPath:
		methods = "POST"
	case "/api/responses":
		methods = "POST"
	case wire.LegacyNotifyPath, wire.AckPath:
		methods = "POST"
	default:
		failure(w, 404, "not found")
		return
	}
	intendedMethod := r.Method
	if intendedMethod == http.MethodOptions {
		intendedMethod = r.Header.Get("Access-Control-Request-Method")
	}
	deviceRoute := path == televisionChannelsPath || (path == playerStatePath && intendedMethod == http.MethodPost) || path == "/api/notifications" || path == "/api/notifications/media" || path == "/api/responses" || path == wire.LegacyPollPath || path == wire.AckPath || (path == wire.CommandPath && intendedMethod == http.MethodGet)
	if path == "/api/discovery" || (path == "/api/pairings" && (intendedMethod == "POST" || r.URL.Query().Has("id"))) {
		deviceRoute = true
	}
	if !s.cors(w, r, methods, deviceRoute) {
		return
	}
	if !strings.Contains(","+methods+",", ","+r.Method+",") {
		w.Header().Set("Allow", strings.ReplaceAll(methods, ",", ", ")+", OPTIONS")
		failure(w, 405, "method is not allowed")
		return
	}
	if path == "/healthz" || path == "/readyz" {
		// A registry publication must not stall liveness or a readiness reply.
		// Readiness stays unavailable until publication admission is available.
		if path == "/readyz" && s.registry != nil {
			if !s.registryGate.TryRLock() {
				failure(w, 503, "device registry update in progress")
				return
			}
			defer s.registryGate.RUnlock()
		}
		if snapshot := s.registryView.Load(); path == "/readyz" && snapshot != nil && snapshot.unavailable {
			failure(w, 503, "device registry requires recovery")
			return
		}
		reply(w, 200, map[string]string{"status": "ok"})
		return
	}
	now := s.now()
	s.mu.Lock()
	// Each configured player can use its full allowance without exhausting a
	// smaller shared budget; unauthenticated traffic still has a fixed bound.
	rateAllowed := false
	if path == playerStatePath && r.Method == http.MethodPost {
		rateAllowed = s.playerStateRate.allow(now, len(s.currentDevices())*60+120)
	} else {
		rateAllowed = s.globalRate.allow(now, len(s.currentDevices())*120+240)
	}
	if !rateAllowed {
		s.mu.Unlock()
		w.Header().Set("Retry-After", "60")
		failure(w, 429, "request rate exceeded")
		return
	}
	s.mu.Unlock()
	if path == "/api/discovery" || path == "/api/pairings" || path == "/api/pairings/approve" {
		s.bootstrap(w, r, path)
		return
	}
	admin, d := s.authenticate(r)
	operator := s.commandOperator(r)
	if operator != nil {
		r = withOperator(r, operator)
	}
	if !admin && d == nil && operator == nil {
		w.Header().Set("WWW-Authenticate", `Bearer realm="ottplay-control"`)
		failure(w, 401, "valid Bearer credentials are required")
		return
	}
	requiresAdmin := (path == playerStatePath && r.Method == http.MethodGet) || path == "/api/televisions" || path == "/api/home-assistant/status" || path == "/api/debug" || path == "/api/devices" || path == "/api/requests" || path == "/api/operations" || path == requestAuditPath || (r.Method == "POST" && path != wire.AckPath && path != "/api/responses" && path != playerStatePath && path != televisionChannelsPath)
	operatorRoute := operator != nil && ((path == playerStatePath && r.Method == http.MethodGet) || path == "/api/home-assistant/status" || path == "/api/requests" || path == "/api/operations" || path == requestAuditPath || (r.Method == "POST" && (path == wire.CommandPath || path == wire.LegacyNotifyPath)))
	if (!operatorRoute && requiresAdmin != admin) || (operator != nil && !operatorRoute) {
		failure(w, 403, "credential role is not allowed")
		return
	}
	s.mu.Lock()
	allowed := false
	if operator != nil {
		allowed = operator.rate.allow(now, 240)
	} else if admin {
		allowed = s.adminRate.allow(now, 240)
	} else if path == playerStatePath && r.Method == http.MethodPost {
		allowed = d.stateRate.allow(now, 60)
	} else {
		allowed = d.rate.allow(now, 120)
	}
	s.mu.Unlock()
	if !allowed {
		w.Header().Set("Retry-After", "60")
		failure(w, 429, "credential rate exceeded")
		return
	}
	if path == playerStatePath {
		s.servePlayerState(w, r, d)
		return
	}
	if path == requestAuditPath {
		s.serveRequestAudit(w, r, now)
		return
	}
	if path == "/api/operations" {
		s.operation(w, r)
		return
	}
	if path == "/api/notifications" {
		s.pollNotifications(w, r, d, now)
		return
	}
	if path == "/api/notifications/media" {
		s.serveNotificationMedia(w, r, d, now)
		return
	}
	if path == "/api/home-assistant/status" {
		s.notificationStatus(w, r, now)
		return
	}
	if path == televisionChannelsPath {
		s.serveTelevisionChannels(w, r, d)
		return
	}
	if path == "/api/televisions" {
		s.serveTelevisions(w, r)
		return
	}
	if path == "/api/devices" {
		s.list(w, r, now)
		return
	}
	if path == "/api/debug" {
		s.debug(w, r, now)
		return
	}
	if path == "/api/requests" || path == "/api/responses" {
		s.requests(w, r, d, now, path)
		return
	}
	q, ok := query(r, "device_id", "delivery")
	if !ok || (r.Method != "GET" && q.Has("delivery")) {
		failure(w, 400, "unsupported query parameters")
		return
	}
	if admin || operator != nil {
		for _, candidate := range s.currentDevices() {
			if candidate.id == q.Get("device_id") {
				d = candidate
			}
		}
		if d == nil {
			failure(w, 400, "a configured device_id is required")
			return
		}
	} else if q.Has("device_id") && q.Get("device_id") != d.id {
		failure(w, 403, "device_id does not match credentials")
		return
	}
	if path == wire.AckPath {
		s.ack(w, r, d, now)
		return
	}
	if r.Method == "GET" {
		if q.Has("delivery") && q.Get("delivery") != "ack" {
			failure(w, 400, "unsupported delivery mode")
			return
		}
		s.poll(w, d, now, q.Get("delivery") == "ack")
		return
	}
	s.enqueue(w, r, d, now)
}

func (s *Server) enqueue(w http.ResponseWriter, r *http.Request, d *device, now time.Time) {
	key := r.Header.Get("Idempotency-Key")
	if len(r.Header.Values("Idempotency-Key")) > 1 || (key != "" && !operationKey.MatchString(key)) {
		failure(w, 400, "invalid operation key")
		return
	}
	b, ok := readBody(w, r)
	if !ok {
		return
	}
	m, err := validateCommand(b)
	if err != nil {
		failure(w, 400, err.Error())
		return
	}
	permission := commandAction("command", m)
	if !allowedCommand(r, d, permission) {
		failure(w, 403, "command scope is not allowed")
		return
	}
	var random [16]byte
	if _, err = rand.Read(random[:]); err != nil {
		failure(w, 503, "cannot create command identifier")
		return
	}
	id := hex.EncodeToString(random[:])
	canonical, _ := json.Marshal(m)
	// Retention starts after the bounded request body has been received and checked.
	now = s.now()
	s.mu.Lock()
	s.expire(now)
	ts := float64(now.UnixNano()) / 1e9
	if ts <= s.lastTS {
		ts = s.lastTS + 0.001
	}
	m["id"], _ = json.Marshal(id)
	m["ts"], _ = json.Marshal(ts)
	expires := now.Add(s.ttl)
	m["expires_at"], _ = json.Marshal(float64(expires.UnixNano()) / 1e9)
	data, _ := json.Marshal(m)
	if (len(d.queue) >= s.maxPending || s.bytes+len(data) > MaxQueueBytes) && !s.hasOperation(r, key, now) {
		s.mu.Unlock()
		failure(w, 429, "command queue is full")
		return
	}
	if key != "" {
		replay, ok := s.startOperation(w, r, d, permission, key, id, canonical, now, expires)
		if replay || !ok {
			s.mu.Unlock()
			return
		}
	}
	s.lastTS = ts
	d.queue = append(d.queue, entry{id: id, data: data, expires: expires, owner: requestOwner(r), permission: permission})
	s.bytes += len(data)
	s.mu.Unlock()
	reply(w, 202, map[string]any{"status": "queued", "id": id, "ts": ts, "expires_at": float64(expires.UnixNano()) / 1e9})
}

func (s *Server) poll(w http.ResponseWriter, d *device, now time.Time, ack bool) {
	s.mu.Lock()
	s.expire(now)
	if now.After(d.lastSeen) {
		d.lastSeen = now
	}
	commands := make([]json.RawMessage, 0, len(d.queue))
	// kept retains RPC entries only for legacy delivery. Ack delivery does not
	// drain the queue, so that slice would be discarded. requests is part of the
	// ack JSON only; legacy responses are the command array.
	var requests []json.RawMessage
	var kept []entry
	if ack {
		requests = make([]json.RawMessage, 0)
	} else {
		kept = make([]entry, 0, len(d.queue))
	}
	for _, e := range d.queue {
		if e.rpc {
			if ack {
				requests = append(requests, e.data)
			} else {
				kept = append(kept, e)
			}
			continue
		}
		commands = append(commands, e.data)
		if !ack {
			s.bytes -= len(e.data)
		}
	}
	if !ack {
		clear(d.queue)
		d.queue = kept
	}
	s.mu.Unlock()
	if ack {
		reply(w, 200, map[string]any{"commands": commands, "requests": requests, "request_protocol": 1, "server_time": float64(now.UnixNano()) / 1e9, "player_state": s.playerStateAdvertisement()})
	} else {
		reply(w, 200, commands)
	}
}

var commandID = regexp.MustCompile(wire.ServerCommandIdPattern)

func (s *Server) ack(w http.ResponseWriter, r *http.Request, d *device, now time.Time) {
	b, ok := readBody(w, r)
	if !ok {
		return
	}
	m, err := decodeObject(b)
	var ids []string
	if err != nil || len(m) != 1 || string(m["ids"]) == "null" || json.Unmarshal(m["ids"], &ids) != nil || len(ids) > wire.AckBatchMax {
		failure(w, 400, "ids must be an array of at most 50 command ids")
		return
	}
	set := map[string]bool{}
	for _, id := range ids {
		if !commandID.MatchString(id) {
			failure(w, 400, "invalid command id")
			return
		}
		set[id] = true
	}
	s.mu.Lock()
	s.expire(now)
	if now.After(d.lastSeen) {
		d.lastSeen = now
	}
	acknowledged := map[string]bool{}
	for _, e := range d.queue {
		if set[e.id] && !e.rpc {
			acknowledged[e.id] = true
		}
	}
	// Persist the whole batch before removing any queue entries. Separate saves
	// could publish only some outcomes if a later write in the batch fails.
	if err := s.journal.finish(acknowledged, "acknowledged", "", now); err != nil {
		s.mu.Unlock()
		failure(w, 503, "command outcome could not be retained")
		return
	}
	kept := d.queue[:0]
	removed := 0
	for _, e := range d.queue {
		if set[e.id] && !e.rpc {
			s.bytes -= len(e.data)
			removed++
		} else {
			kept = append(kept, e)
		}
	}
	clear(d.queue[len(kept):])
	d.queue = kept
	s.mu.Unlock()
	reply(w, 200, map[string]any{"status": "ok", "acknowledged": removed})
}

func (s *Server) list(w http.ResponseWriter, r *http.Request, now time.Time) {
	if _, ok := query(r); !ok {
		failure(w, 400, "unsupported query parameters")
		return
	}
	s.mu.Lock()
	s.expire(now)
	devices := make([]map[string]any, 0, len(s.currentDevices()))
	for _, d := range s.currentDevices() {
		var seen any
		if !d.lastSeen.IsZero() {
			seen = d.lastSeen.UTC().Format(time.RFC3339Nano)
		}
		devices = append(devices, map[string]any{"id": d.id, "pending": len(d.queue), "last_seen": seen})
	}
	s.mu.Unlock()
	reply(w, 200, map[string]any{"devices": devices})
}
