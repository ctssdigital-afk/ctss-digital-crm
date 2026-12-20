import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, Navigate, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import { apiRequest, jsonBody } from "./api";
import { useAuth } from "./AuthContext";

const STATUSES = [
  "requested",
  "contacted",
  "quoted",
  "approved",
  "scheduled",
  "completed",
  "invoiced",
  "paid",
];

function ProtectedRoute({ children }) {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <LoadingPage />;
  if (!user) return <Navigate to="/login" replace state={{ from: location }} />;
  return children;
}

function LoginPage() {
  const { user, signIn } = useAuth();
  const [clientId, setClientId] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    let live = true;
    apiRequest("/auth/config")
      .then(({ google_client_id: id }) => {
        if (live) setClientId(id);
      })
      .catch((error) => {
        if (live) setMessage(error.message);
      });
    return () => {
      live = false;
    };
  }, []);

  useEffect(() => {
    if (!clientId) return undefined;
    let cancelled = false;
    const renderGoogleButton = () => {
      if (cancelled || !window.google?.accounts?.id) return;
      window.google.accounts.id.initialize({
        client_id: clientId,
        callback: async ({ credential }) => {
          setBusy(true);
          setMessage("");
          try {
            await signIn(credential);
            navigate(location.state?.from?.pathname || "/", { replace: true });
          } catch (error) {
            setMessage(error.message);
          } finally {
            setBusy(false);
          }
        },
      });
      const container = document.getElementById("google-signin-button");
      if (container) {
        container.replaceChildren();
        window.google.accounts.id.renderButton(container, {
          theme: "outline",
          size: "large",
          text: "signin_with",
          shape: "rectangular",
          width: 320,
        });
      }
    };

    const existing = document.querySelector('script[data-google-identity="true"]');
    if (window.google?.accounts?.id) {
      renderGoogleButton();
    } else if (existing) {
      existing.addEventListener("load", renderGoogleButton, { once: true });
    } else {
      const script = document.createElement("script");
      script.src = "https://accounts.google.com/gsi/client";
      script.async = true;
      script.defer = true;
      script.dataset.googleIdentity = "true";
      script.addEventListener("load", renderGoogleButton, { once: true });
      script.addEventListener("error", () => {
        if (!cancelled) setMessage("Google sign-in could not be loaded. Check your connection and try again.");
      }, { once: true });
      document.head.appendChild(script);
    }
    return () => {
      cancelled = true;
    };
  }, [clientId, location.state, navigate, signIn]);

  if (user) return <Navigate to="/" replace />;
  return (
    <main className="login-shell">
      <section className="login-card">
        <BrandMark />
        <p className="eyebrow">CHINNI LAWN &amp; SPRINKLER SERVICES · OWNER ACCESS</p>
        <h1>Welcome back.</h1>
        <p className="login-copy">Sign in to manage service requests and keep every job moving.</p>
        {clientId ? (
          <div className={`google-button${busy ? " is-busy" : ""}`}>
            <div id="google-signin-button" />
            {busy && <span className="button-cover">Signing you in…</span>}
          </div>
        ) : (
          <div className="setup-notice">
            Google sign-in needs a client ID. Add <code>GOOGLE_CLIENT_ID</code> to the project root .env.
          </div>
        )}
        {message && <p className="feedback error" role="alert">{message}</p>}
        <p className="login-footnote">Access is limited to email addresses on your admin allowlist.</p>
        <Link className="back-link" to="/">Back to dashboard</Link>
      </section>
    </main>
  );
}

function DashboardPage() {
  const { user, signOut } = useAuth();
  const [requests, setRequests] = useState({ ongoing: [], paid: [] });
  const [activeTab, setActiveTab] = useState("ongoing");
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [expandedId, setExpandedId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refreshing, setRefreshing] = useState(false);
  const [statusNotice, setStatusNotice] = useState(null);

  const loadRequests = useCallback(async (showSpinner = true) => {
    if (showSpinner) setLoading(true);
    setError("");
    try {
      const [ongoing, paid] = await Promise.all([
        apiRequest("/admin/requests?tab=ongoing"),
        apiRequest("/admin/requests?tab=paid"),
      ]);
      setRequests({ ongoing, paid });
    } catch (loadError) {
      setError(loadError.message);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadRequests();
  }, [loadRequests]);

  const visibleRequests = useMemo(() => {
    const needle = search.trim().toLowerCase();
    return requests[activeTab].filter((request) => {
      const matchesSearch = !needle
        || request.customer_name.toLowerCase().includes(needle)
        || String(request.request_id).includes(needle);
      const matchesStatus = activeTab !== "ongoing"
        || statusFilter === "all"
        || request.status === statusFilter;
      return matchesSearch && matchesStatus;
    });
  }, [activeTab, requests, search, statusFilter]);

  async function saveStatus(requestId, nextStatus) {
    const saved = await apiRequest(`/admin/requests/${requestId}/status`, {
      method: "PATCH",
      body: jsonBody({ status: nextStatus }),
    });
    const nextTab = nextStatus === "paid" ? "paid" : "ongoing";
    setStatusNotice(nextTab === activeTab ? null : {
      requestId,
      message: `Status saved. This request moved to ${nextTab === "paid" ? "Paid" : "Ongoing"} Requests.`,
    });
    await loadRequests(false);
    setActiveTab(nextTab);
    setExpandedId(saved.request_id);
    return saved;
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <Link to="/" className="brand-link" aria-label="Chinni Lawn & Sprinkler Services dashboard">
          <BrandMark compact />
          <span className="brand-name"><span>Chinni</span><b>Lawn &amp; Sprinkler Services</b></span>
        </Link>
        <div className="account-actions">
          <span className="account-email">{user?.email}</span>
          <button className="signout-button" onClick={() => signOut().catch((err) => setError(err.message))}>
            Sign out
          </button>
        </div>
      </header>

      <section className="dashboard-content">
        <div className="page-heading">
          <div>
            <p className="eyebrow">OWNER DASHBOARD</p>
            <h1>Service requests</h1>
            <p className="subheading">A clear view of every job, from first hello to paid in full.</p>
          </div>
          <button
            className="refresh-button"
            onClick={() => {
              setRefreshing(true);
              loadRequests(false);
            }}
            disabled={refreshing}
          >
            <RefreshIcon /> <span>{refreshing ? "Refreshing…" : "Refresh"}</span>
          </button>
        </div>

        <div className="request-panel">
          <div className="tabs" role="tablist" aria-label="Request status">
            <button
              className={`tab${activeTab === "ongoing" ? " active" : ""}`}
              role="tab"
              aria-selected={activeTab === "ongoing"}
              onClick={() => setActiveTab("ongoing")}
            >
              Ongoing Requests <span className="tab-count">{requests.ongoing.length}</span>
            </button>
            <button
              className={`tab${activeTab === "paid" ? " active" : ""}`}
              role="tab"
              aria-selected={activeTab === "paid"}
              onClick={() => setActiveTab("paid")}
            >
              Paid Requests <span className="tab-count">{requests.paid.length}</span>
            </button>
          </div>

          <div className="list-tools">
            <label className="search-box">
              <SearchIcon />
              <input
                type="search"
                placeholder="Search name or request ID"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
              />
            </label>
            {activeTab === "ongoing" && (
              <label className="filter-control">
                <span>Status</span>
                <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}>
                  <option value="all">All statuses</option>
                  {STATUSES.map((status) => <option value={status} key={status}>{titleCase(status)}</option>)}
                </select>
              </label>
            )}
          </div>

          {error && <p className="feedback error page-feedback" role="alert">{error}</p>}
          {loading ? (
            <div className="empty-state"><span className="spinner" /> Loading requests…</div>
          ) : visibleRequests.length ? (
            <div className="request-list">
              <div className="list-heading" aria-hidden="true">
                <span>REQUEST</span><span>SERVICE</span><span>STATUS</span><span>RECEIVED</span><span />
              </div>
              {visibleRequests.map((request) => (
                <RequestRow
                  key={request.request_id}
                  request={request}
                  expanded={expandedId === request.request_id}
                  onToggle={() => setExpandedId(expandedId === request.request_id ? null : request.request_id)}
                  onSaveStatus={saveStatus}
                  statusNotice={statusNotice?.requestId === request.request_id ? statusNotice.message : ""}
                />
              ))}
            </div>
          ) : (
            <div className="empty-state">
              <div className="empty-mark"><LeafIcon /></div>
              <strong>{search || statusFilter !== "all" ? "No matching requests" : "Nothing here just yet"}</strong>
              <span>
                {search || statusFilter !== "all"
                  ? "Try another search or status."
                  : activeTab === "paid"
                    ? "Requests move here when their status is marked paid."
                    : "New homeowner requests will appear here."}
              </span>
            </div>
          )}
          {!loading && (
            <div className="list-footer">
              <span>Showing {visibleRequests.length} of {requests[activeTab].length} requests</span>
              <span>Sorted newest first <span className="footer-dot">·</span> Chinni Lawn &amp; Sprinkler Services</span>
            </div>
          )}
        </div>
        <footer className="dashboard-footer">Built for better days outdoors.</footer>
      </section>
    </main>
  );
}

function RequestRow({ request, expanded, onToggle, onSaveStatus, statusNotice }) {
  return (
    <article className={`request-card${expanded ? " expanded" : ""}`}>
      <button className="request-summary" onClick={onToggle} aria-expanded={expanded}>
        <span className="request-identity">
          <span className="request-id">#{request.request_id}</span>
          <strong>{request.customer_name}</strong>
        </span>
        <span className="service-summary" title={request.request_text}>{request.request_text || "Service request"}</span>
        <span><StatusBadge status={request.status} /></span>
        <span className="received-date">{formatDate(request.date_received)}</span>
        <span className={`chevron${expanded ? " open" : ""}`} aria-hidden="true">⌄</span>
      </button>
      {expanded && <RequestDetails request={request} onSaveStatus={onSaveStatus} statusNotice={statusNotice} />}
    </article>
  );
}

function RequestDetails({ request, onSaveStatus, statusNotice }) {
  const [notes, setNotes] = useState([]);
  const [notesLoading, setNotesLoading] = useState(true);
  const [noteText, setNoteText] = useState("");
  const [editingId, setEditingId] = useState(null);
  const [editText, setEditText] = useState("");
  const [statusMessage, setStatusMessage] = useState("");
  const [statusError, setStatusError] = useState(false);
  const [noteMessage, setNoteMessage] = useState("");
  const [noteError, setNoteError] = useState(false);
  const [savingStatus, setSavingStatus] = useState(false);
  const [savingNote, setSavingNote] = useState(false);

  const loadNotes = useCallback(async () => {
    setNotesLoading(true);
    try {
      setNotes(await apiRequest(`/admin/requests/${request.request_id}/notes`));
    } catch (error) {
      setNoteMessage(error.message);
      setNoteError(true);
    } finally {
      setNotesLoading(false);
    }
  }, [request.request_id]);

  useEffect(() => {
    loadNotes();
  }, [loadNotes]);

  async function changeStatus(event) {
    const nextStatus = event.target.value;
    setSavingStatus(true);
    setStatusMessage("");
    setStatusError(false);
    try {
      await onSaveStatus(request.request_id, nextStatus);
      setStatusMessage("Status saved.");
    } catch (error) {
      setStatusMessage(error.message);
      setStatusError(true);
    } finally {
      setSavingStatus(false);
    }
  }

  async function addNote(event) {
    event.preventDefault();
    if (!noteText.trim()) return;
    setSavingNote(true);
    setNoteMessage("");
    try {
      await apiRequest(`/admin/requests/${request.request_id}/notes`, {
        method: "POST",
        body: jsonBody({ text: noteText }),
      });
      setNoteText("");
      setNoteMessage("Note added.");
      setNoteError(false);
      await loadNotes();
    } catch (error) {
      setNoteMessage(error.message);
      setNoteError(true);
    } finally {
      setSavingNote(false);
    }
  }

  async function saveNote(noteId) {
    setSavingNote(true);
    setNoteMessage("");
    try {
      await apiRequest(`/admin/requests/${request.request_id}/notes/${noteId}`, {
        method: "PATCH",
        body: jsonBody({ text: editText }),
      });
      setEditingId(null);
      setNoteMessage("Note updated.");
      setNoteError(false);
      await loadNotes();
    } catch (error) {
      setNoteMessage(error.message);
      setNoteError(true);
    } finally {
      setSavingNote(false);
    }
  }

  async function deleteNote(noteId) {
    setSavingNote(true);
    setNoteMessage("");
    try {
      await apiRequest(`/admin/requests/${request.request_id}/notes/${noteId}`, { method: "DELETE" });
      setNoteMessage("Note deleted.");
      setNoteError(false);
      await loadNotes();
    } catch (error) {
      setNoteMessage(error.message);
      setNoteError(true);
    } finally {
      setSavingNote(false);
    }
  }

  const details = request.customer_details || {};
  const history = request.request_details?.status_history || [];

  return (
    <div className="request-details">
      <div className="details-grid">
        <section className="detail-block">
          <h3>Customer details</h3>
          <p>{details.address || "Address not provided"}</p>
          <p><a href={details.email ? `mailto:${details.email}` : undefined}>{details.email || "Email not provided"}</a></p>
          <p><a href={details.phone ? `tel:${details.phone}` : undefined}>{details.phone || "Phone not provided"}</a></p>
        </section>
        <section className="detail-block request-text-block">
          <h3>Request details</h3>
          <p>{request.request_text || "No request details provided."}</p>
          <div className="status-editor">
            <label htmlFor={`status-${request.request_id}`}>Update status</label>
            <select
              id={`status-${request.request_id}`}
              value={request.status || "requested"}
              onChange={changeStatus}
              disabled={savingStatus}
            >
              {STATUSES.map((status) => <option value={status} key={status}>{titleCase(status)}</option>)}
            </select>
            {savingStatus && <span className="inline-spinner" aria-label="Saving status" />}
            {statusNotice && <span className="feedback-inline" role="status">{statusNotice}</span>}
            {statusMessage && <span className={`feedback-inline${statusError ? " error" : ""}`} role="status">{statusMessage}</span>}
          </div>
        </section>
        <section className="detail-block history-block">
          <h3>Status history</h3>
          {history.length ? (
            <ol className="history-list">
              {[...history].reverse().map((entry, index) => (
                <li key={`${entry.timestamp}-${index}`}>
                  <span className={`history-dot status-dot-${entry.status}`} />
                  <span className="history-event">
                    <strong>{titleCase(entry.status)}</strong>
                    <small>{formatDateTime(entry.timestamp)}{entry.user ? ` · ${entry.user}` : ""}</small>
                  </span>
                </li>
              ))}
            </ol>
          ) : <p className="muted-copy">No status changes recorded yet.</p>}
        </section>
      </div>

      <section className="notes-section">
        <div className="notes-heading">
          <div><h3>Internal notes</h3><span>Only visible to admins</span></div>
          <span className="notes-count">{notes.length}</span>
        </div>
        <form className="note-form" onSubmit={addNote}>
          <textarea
            value={noteText}
            onChange={(event) => setNoteText(event.target.value)}
            placeholder="Add a note about this request…"
            rows={2}
            maxLength={5000}
          />
          <button className="primary-button" type="submit" disabled={!noteText.trim() || savingNote}>
            {savingNote ? "Saving…" : "Add note"}
          </button>
        </form>
        {noteMessage && <p className={`feedback-inline${noteError ? " error" : ""}`} role="status">{noteMessage}</p>}
        {notesLoading ? <p className="muted-copy">Loading notes…</p> : notes.length ? (
          <div className="notes-list">
            {notes.map((note) => (
              <article className="note-item" key={note.id}>
                <div className="note-meta">
                  <span>{note.user || "Admin"} <i>·</i> {formatDateTime(note.timestamp)}</span>
                  {editingId !== note.id && (
                    <span className="note-actions">
                      <button onClick={() => { setEditingId(note.id); setEditText(note.text); }}>Edit</button>
                      <button className="delete-action" onClick={() => deleteNote(note.id)} disabled={savingNote}>Delete</button>
                    </span>
                  )}
                </div>
                {editingId === note.id ? (
                  <div className="edit-note">
                    <textarea value={editText} onChange={(event) => setEditText(event.target.value)} rows={2} maxLength={5000} />
                    <div className="edit-actions">
                      <button className="quiet-button" onClick={() => setEditingId(null)}>Cancel</button>
                      <button className="primary-button compact-button" onClick={() => saveNote(note.id)} disabled={!editText.trim() || savingNote}>Save</button>
                    </div>
                  </div>
                ) : <p>{note.text}</p>}
              </article>
            ))}
          </div>
        ) : <p className="muted-copy notes-empty">No internal notes yet.</p>}
      </section>
    </div>
  );
}

function StatusBadge({ status }) {
  return <span className={`status-badge status-${status || "requested"}`}>{titleCase(status || "requested")}</span>;
}

function BrandMark({ compact = false }) {
  return (
    <span className={`brand-mark${compact ? " compact" : ""}`} aria-hidden="true">
      <LeafIcon />
    </span>
  );
}

function LeafIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M19.7 4.3C11 4.1 5.2 6.7 5.2 12.2c0 3 2 4.8 4.7 4.8 5.3 0 8.8-6.1 9.8-12.7Z" />
      <path d="M3.8 20c2.4-5.3 6.2-8.5 11-10.7" />
    </svg>
  );
}

function SearchIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="10.8" cy="10.8" r="6.8" /><path d="m16 16 4 4" />
    </svg>
  );
}

function RefreshIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M20 7v5h-5M4 17v-5h5" /><path d="M5.5 9A7 7 0 0 1 18 6l2 2M4 16l2 2a7 7 0 0 0 12.5-3" />
    </svg>
  );
}

function LoadingPage() {
  return <main className="loading-page"><span className="spinner" /> Loading your dashboard…</main>;
}

function titleCase(value) {
  return String(value || "").replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function formatDate(value) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
}

function formatDateTime(value) {
  if (!value) return "Time not recorded";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString(undefined, { month: "short", day: "numeric", year: "numeric", hour: "numeric", minute: "2-digit" });
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/*" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
    </Routes>
  );
}
