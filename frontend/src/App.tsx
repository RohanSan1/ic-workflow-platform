import { FormEvent, useEffect, useMemo, useState } from "react";

import { api } from "./api";
import type {
  AuditLogItem,
  Branding,
  CommentItem,
  DDItem,
  Deal,
  DealMonitoring,
  DealStatus,
  DemoUser,
  DocumentItem,
  ICDecision,
  MonitoringAlert,
  PortfolioMonitoring,
  Task,
} from "./types";

const STAGE_OPTIONS: DealStatus[] = [
  "submitted",
  "analyst_review",
  "risk_review",
  "legal_review",
  "ic_pending",
  "approved",
  "rejected",
  "on_hold",
];

type TabKey = "pipeline" | "intake" | "execution" | "ic" | "monitoring" | "audit";

const INITIAL_DEAL_FORM = {
  deal_name: "",
  target_name: "",
  deal_type: "equity",
  industry: "",
  geography: "",
  deal_size: "",
  valuation: "",
  source: "",
  originator: "",
};

const INITIAL_DD_FORM = {
  category: "Financial",
  item_name: "",
  description: "",
};

const INITIAL_DECISION_FORM = {
  meeting_date: new Date().toISOString().slice(0, 16),
  decision: "approved",
  attendees_csv: "",
  approvals_csv: "",
  rejections_csv: "",
  decision_rationale: "",
};

const DOC_TYPES = [
  "pitch_deck",
  "offering_memo",
  "financial_statements",
  "legal_docs",
  "dd_questionnaire",
  "ic_memo",
  "other",
];

export default function App() {
  const [activeTab, setActiveTab] = useState<TabKey>("pipeline");
  const [deals, setDeals] = useState<Deal[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [ddItems, setDdItems] = useState<DDItem[]>([]);
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [decisions, setDecisions] = useState<ICDecision[]>([]);
  const [comments, setComments] = useState<CommentItem[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([]);
  const [alerts, setAlerts] = useState<MonitoringAlert[]>([]);
  const [portfolioMonitoring, setPortfolioMonitoring] = useState<PortfolioMonitoring | null>(null);
  const [dealMonitoring, setDealMonitoring] = useState<DealMonitoring | null>(null);
  const [demoUsers, setDemoUsers] = useState<DemoUser[]>([]);
  const [branding, setBranding] = useState<Branding>({ firm_name: "Demo Capital" });
  const [brandingFile, setBrandingFile] = useState<File | null>(null);
  const [selectedActor, setSelectedActor] = useState(api.getActor().xUser);

  const [selectedDealId, setSelectedDealId] = useState<number | null>(null);

  const [dealForm, setDealForm] = useState(INITIAL_DEAL_FORM);
  const [ddForm, setDdForm] = useState(INITIAL_DD_FORM);
  const [decisionForm, setDecisionForm] = useState(INITIAL_DECISION_FORM);

  const [transitionTarget, setTransitionTarget] = useState<DealStatus>("analyst_review");
  const [transitionReason, setTransitionReason] = useState("");

  const [docType, setDocType] = useState<string>("other");
  const [docFile, setDocFile] = useState<File | null>(null);

  const [commentText, setCommentText] = useState("");

  const [packageRecommendation, setPackageRecommendation] = useState<string>("");
  const [alertSummary, setAlertSummary] = useState<string>("");

  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("Ready");

  const selectedDeal = useMemo(
    () => deals.find((deal) => deal.id === selectedDealId) ?? null,
    [deals, selectedDealId],
  );

  const pipelineColumns = useMemo(() => {
    return [
      { key: "submitted", title: "Submitted" },
      { key: "analyst_review", title: "Analyst" },
      { key: "risk_review", title: "Risk" },
      { key: "legal_review", title: "Legal" },
      { key: "ic_pending", title: "IC Pending" },
      { key: "approved", title: "Approved" },
    ] as const;
  }, []);

  useEffect(() => {
    void initializePage();
  }, []);

  async function initializePage() {
    setLoading(true);
    try {
      const [users, brandingPayload] = await Promise.all([api.listDemoUsers(), api.getBranding()]);
      setDemoUsers(users);
      setBranding(brandingPayload);
      if (users.length > 0) {
        api.setActor(users[0].x_user, users[0].role);
        setSelectedActor(users[0].x_user);
      }
      await loadCore();
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setLoading(false);
    }
  }

  async function loadCore() {
    setLoading(true);
    try {
      const [dealData, taskData, decisionData, portfolioData, alertData] = await Promise.all([
        api.listDeals(),
        api.listTasks(),
        api.listDecisions(),
        api.getPortfolioMonitoring(),
        api.listMonitoringAlerts(),
      ]);
      setDeals(dealData);
      setTasks(taskData);
      setDecisions(decisionData);
      setPortfolioMonitoring(portfolioData);
      setAlerts(alertData);
      setMessage(`Loaded ${dealData.length} deals`);
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setLoading(false);
    }
  }

  async function handleActorChange(nextActor: string) {
    setSelectedActor(nextActor);
    const matched = demoUsers.find((user) => user.x_user === nextActor);
    api.setActor(nextActor, matched?.role ?? "User");
    setMessage(`Acting as ${matched?.display_name ?? nextActor}`);
  }

  async function handleLogoUpload(event: FormEvent) {
    event.preventDefault();
    if (!brandingFile) {
      setMessage("Pick a logo file first");
      return;
    }
    setLoading(true);
    try {
      const payload = await api.uploadBrandingLogo(brandingFile);
      setBranding(payload);
      setBrandingFile(null);
      setMessage("Brand logo uploaded");
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setLoading(false);
    }
  }

  async function loadDealContext(dealId: number) {
    setLoading(true);
    setSelectedDealId(dealId);
    try {
      const [ddData, documentData, taskData, commentData, auditData, monitoringData, decisionData, alertData] = await Promise.all([
        api.listDdItems(dealId),
        api.listDocuments(dealId),
        api.listTasks(dealId),
        api.listComments(dealId),
        api.listAuditLogs(dealId),
        api.getDealMonitoring(dealId),
        api.listDecisions(dealId),
        api.listMonitoringAlerts(dealId),
      ]);
      setDdItems(ddData);
      setDocuments(documentData);
      setTasks(taskData);
      setComments(commentData);
      setAuditLogs(auditData);
      setDealMonitoring(monitoringData);
      setDecisions(decisionData);
      setAlerts(alertData);
      setMessage(`Loaded execution context for deal #${dealId}`);
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setLoading(false);
    }
  }

  async function handleCreateDeal(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    try {
      const created = await api.createDeal({
        ...dealForm,
        deal_size: dealForm.deal_size ? Number(dealForm.deal_size) : undefined,
        valuation: dealForm.valuation ? Number(dealForm.valuation) : undefined,
      });
      setDealForm(INITIAL_DEAL_FORM);
      setMessage(`Deal #${created.id} created`);
      await loadCore();
      setActiveTab("pipeline");
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setLoading(false);
    }
  }

  async function handleTransitionDeal() {
    if (!selectedDeal) {
      setMessage("Select a deal first");
      return;
    }

    setLoading(true);
    try {
      await api.transitionDeal(selectedDeal.id, transitionTarget, transitionReason || undefined);
      setTransitionReason("");
      setMessage(`Deal #${selectedDeal.id} moved to ${transitionTarget}`);
      await Promise.all([loadCore(), loadDealContext(selectedDeal.id)]);
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setLoading(false);
    }
  }

  async function handleBootstrapDd() {
    if (!selectedDeal) {
      setMessage("Select a deal first");
      return;
    }

    setLoading(true);
    try {
      const response = await api.bootstrapDdItems(selectedDeal.id);
      setMessage(`Checklist ready: ${response.created_items} created (${response.total_items} total)`);
      await loadDealContext(selectedDeal.id);
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setLoading(false);
    }
  }

  async function handleRunPackageMonitoring() {
    if (!selectedDeal) {
      setMessage("Select a deal first");
      return;
    }

    setLoading(true);
    try {
      const response = await api.runPackageMonitoringFlow(selectedDeal.id);
      setPackageRecommendation(response.recommended_stage);
      setMessage(`Flow complete: recommended stage ${response.recommended_stage}`);
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setLoading(false);
    }
  }

  async function handleCreateDdItem(event: FormEvent) {
    event.preventDefault();
    if (!selectedDeal) {
      setMessage("Select a deal first");
      return;
    }

    setLoading(true);
    try {
      await api.createDdItem({
        deal_id: selectedDeal.id,
        category: ddForm.category,
        item_name: ddForm.item_name,
        description: ddForm.description || undefined,
      });
      setDdForm(INITIAL_DD_FORM);
      setMessage("DD item added");
      await loadDealContext(selectedDeal.id);
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setLoading(false);
    }
  }

  async function markDdComplete(item: DDItem) {
    setLoading(true);
    try {
      await api.updateDdItem(item.id, {
        status: "completed",
        completion_percentage: 100,
      });
      setMessage(`DD item #${item.id} marked complete`);
      if (selectedDeal) {
        await loadDealContext(selectedDeal.id);
      }
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setLoading(false);
    }
  }

  async function handleUploadDocument(event: FormEvent) {
    event.preventDefault();
    if (!selectedDeal) {
      setMessage("Select a deal first");
      return;
    }
    if (!docFile) {
      setMessage("Choose a file first");
      return;
    }

    setLoading(true);
    try {
      await api.uploadDocument(selectedDeal.id, docFile, docType);
      setDocFile(null);
      setMessage("Document uploaded");
      await loadDealContext(selectedDeal.id);
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setLoading(false);
    }
  }

  async function processDocument(documentId: number) {
    setLoading(true);
    try {
      await api.processDocument(documentId, false);
      setMessage(`Document #${documentId} processed`);
      if (selectedDeal) {
        await loadDealContext(selectedDeal.id);
      }
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setLoading(false);
    }
  }

  async function markTaskComplete(task: Task) {
    setLoading(true);
    try {
      await api.updateTask(task.id, {
        status: "completed",
        completed_at: new Date().toISOString(),
        completed_by: api.getActor().xUser,
      });
      setMessage(`Task #${task.id} marked complete`);
      if (selectedDeal) {
        await loadDealContext(selectedDeal.id);
      } else {
        await loadCore();
      }
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setLoading(false);
    }
  }

  async function handleCreateDecision(event: FormEvent) {
    event.preventDefault();
    if (!selectedDeal) {
      setMessage("Select a deal first");
      return;
    }

    const voteResults: Record<string, string> = {};
    const voterRoles: Record<string, string> = {};

    const parseVotes = (csv: string, vote: "approve" | "reject") => {
      csv
        .split(",")
        .map((item) => item.trim())
        .filter(Boolean)
        .forEach((raw) => {
          const [nameToken, roleToken] = raw.split(":").map((part) => part.trim());
          const voterName = nameToken || raw;
          voteResults[voterName] = vote;
          if (roleToken) {
            voterRoles[voterName] = roleToken;
          }
        });
    };

    parseVotes(decisionForm.approvals_csv, "approve");
    parseVotes(decisionForm.rejections_csv, "reject");

    setLoading(true);
    try {
      await api.createDecision({
        deal_id: selectedDeal.id,
        meeting_date: new Date(decisionForm.meeting_date).toISOString(),
        meeting_attendees: decisionForm.attendees_csv
          .split(",")
          .map((item) => item.trim())
          .filter(Boolean),
        decision: decisionForm.decision,
        vote_results: voteResults,
        voter_roles: Object.keys(voterRoles).length > 0 ? voterRoles : undefined,
        decision_rationale: decisionForm.decision_rationale || undefined,
        recorded_by: api.getActor().xUser,
      });
      setMessage("IC decision recorded");
      await Promise.all([loadCore(), loadDealContext(selectedDeal.id)]);
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setLoading(false);
    }
  }

  async function handleAddComment(event: FormEvent) {
    event.preventDefault();
    if (!selectedDeal) {
      setMessage("Select a deal first");
      return;
    }
    if (!commentText.trim()) {
      return;
    }

    setLoading(true);
    try {
      await api.createComment({
        deal_id: selectedDeal.id,
        user: api.getActor().xUser,
        comment_text: commentText.trim(),
      });
      setCommentText("");
      setMessage("Comment added");
      await loadDealContext(selectedDeal.id);
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setLoading(false);
    }
  }

  async function handleRunAlertsScan() {
    setLoading(true);
    try {
      const result = await api.runMonitoringAlerts(false);
      const summary = result.summary ?? {};
      const overdue = Number(summary.overdue_tasks ?? 0);
      const approvedAtRisk = Number(summary.approved_deals_with_overdue ?? 0);
      const text = `${overdue} overdue tasks, ${approvedAtRisk} approved deals at risk`;
      setAlertSummary(text);
      setMessage(`Alert scan complete: ${text}`);
      await loadCore();
      if (selectedDeal) {
        await loadDealContext(selectedDeal.id);
      }
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app-shell">
      <header className="hero">
        <div>
          <p className="eyebrow">Unified Investment Operating System</p>
          <h1>{branding.firm_name} IC Workflow Command Center</h1>
          <p className="hero-copy">Deal intake, DD execution, IC approval, and monitoring in one control plane.</p>
          <div className="hero-meta">
            {branding.firm_logo_url && <img src={branding.firm_logo_url} className="firm-logo" alt={`${branding.firm_name} logo`} />}
            <label>
              Acting as
              <select value={selectedActor} onChange={(event) => void handleActorChange(event.target.value)}>
                {!demoUsers.length && <option value={selectedActor}>{selectedActor}</option>}
                {demoUsers.map((user) => (
                  <option key={user.x_user} value={user.x_user}>
                    {user.role} · {user.display_name}
                  </option>
                ))}
              </select>
            </label>
          </div>
        </div>
        <div className="hero-actions">
          <button className="button button-primary" onClick={loadCore} disabled={loading}>
            {loading ? "Syncing..." : "Sync Data"}
          </button>
          <form className="logo-upload" onSubmit={handleLogoUpload}>
            <input type="file" accept=".png,.jpg,.jpeg,.svg,.webp" onChange={(event) => setBrandingFile(event.target.files?.[0] ?? null)} />
            <button className="button" type="submit" disabled={!brandingFile || loading}>
              Upload Logo
            </button>
          </form>
        </div>
      </header>

      <nav className="tabs">
        {[
          { key: "pipeline", label: "Deal Pipeline" },
          { key: "intake", label: "New Intake" },
          { key: "execution", label: "Diligence" },
          { key: "ic", label: "IC Decisions" },
          { key: "monitoring", label: "Monitoring" },
          { key: "audit", label: "Audit Trail" },
        ].map((tab) => (
          <button
            key={tab.key}
            className={`tab ${activeTab === tab.key ? "active" : ""}`}
            onClick={() => setActiveTab(tab.key as TabKey)}
          >
            {tab.label}
          </button>
        ))}
      </nav>

      {activeTab === "pipeline" && (
        <section className="panel">
          <div className="pipeline-grid">
            {pipelineColumns.map((column) => (
              <article key={column.key} className="stage-column">
                <h2>{column.title}</h2>
                <div className="stage-cards">
                  {deals
                    .filter((deal) => deal.status === column.key)
                    .map((deal) => (
                      <button
                        key={deal.id}
                        className={`deal-card ${selectedDealId === deal.id ? "selected" : ""}`}
                        onClick={() => {
                          setSelectedDealId(deal.id);
                          setTransitionTarget("risk_review");
                        }}
                      >
                        <strong>{deal.deal_name}</strong>
                        <span>{deal.target_name}</span>
                        <small>
                          ${deal.deal_size?.toLocaleString() ?? "n/a"} · {deal.industry ?? "Unknown"}
                        </small>
                      </button>
                    ))}
                </div>
              </article>
            ))}
          </div>

          <div className="transition-card">
            <h3>Workflow Actions</h3>
            <p>Selected: {selectedDeal ? `${selectedDeal.deal_name} (#${selectedDeal.id})` : "None"}</p>
            <div className="transition-form">
              <select
                value={transitionTarget}
                onChange={(event) => setTransitionTarget(event.target.value as DealStatus)}
              >
                {STAGE_OPTIONS.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
              <input
                placeholder="Reason (optional)"
                value={transitionReason}
                onChange={(event) => setTransitionReason(event.target.value)}
              />
              <button className="button button-accent" onClick={handleTransitionDeal} disabled={!selectedDeal || loading}>
                Move Deal
              </button>
            </div>
            <div className="button-row">
              <button className="button" onClick={handleBootstrapDd} disabled={!selectedDeal || loading}>
                Bootstrap DD Checklist
              </button>
              <button className="button" onClick={handleRunPackageMonitoring} disabled={!selectedDeal || loading}>
                Run Package Monitoring
              </button>
              {packageRecommendation && <span className="chip">Recommended: {packageRecommendation}</span>}
            </div>
          </div>
        </section>
      )}

      {activeTab === "intake" && (
        <section className="panel split">
          <form className="intake-form" onSubmit={handleCreateDeal}>
            <h2>New Deal Intake</h2>
            {Object.entries(dealForm).map(([key, value]) => (
              <label key={key}>
                <span>{key.replace(/_/g, " ")}</span>
                <input
                  value={value}
                  onChange={(event) => setDealForm((state) => ({ ...state, [key]: event.target.value }))}
                  required={key === "deal_name" || key === "target_name"}
                />
              </label>
            ))}
            <button className="button button-primary" type="submit" disabled={loading}>
              Create Deal
            </button>
          </form>

          <aside className="panel-note">
            <h3>Intake Standards</h3>
            <ul>
              <li>Capture origination source, sponsor context, and proposed structure.</li>
              <li>Attach financial and legal package immediately after intake.</li>
              <li>Start analyst review after DD checklist bootstrap.</li>
            </ul>
          </aside>
        </section>
      )}

      {activeTab === "execution" && (
        <section className="panel split">
          <div className="selector">
            <h2>Diligence Tracker</h2>
            <select
              value={selectedDealId ?? ""}
              onChange={(event) => {
                const id = Number(event.target.value);
                if (id) {
                  void loadDealContext(id);
                }
              }}
            >
              <option value="">Choose deal</option>
              {deals.map((deal) => (
                <option key={deal.id} value={deal.id}>
                  #{deal.id} {deal.deal_name}
                </option>
              ))}
            </select>

            <form onSubmit={handleUploadDocument} className="mini-form">
              <h3>Upload Document</h3>
              <select value={docType} onChange={(event) => setDocType(event.target.value)}>
                {DOC_TYPES.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
              <input type="file" onChange={(event) => setDocFile(event.target.files?.[0] ?? null)} />
              <button className="button" type="submit" disabled={!selectedDeal || loading}>
                Upload
              </button>
            </form>

            <form onSubmit={handleCreateDdItem} className="mini-form">
              <h3>Add DD Item</h3>
              <input
                placeholder="Category"
                value={ddForm.category}
                onChange={(event) => setDdForm((state) => ({ ...state, category: event.target.value }))}
              />
              <input
                placeholder="Item name"
                value={ddForm.item_name}
                onChange={(event) => setDdForm((state) => ({ ...state, item_name: event.target.value }))}
              />
              <textarea
                placeholder="Description"
                value={ddForm.description}
                onChange={(event) => setDdForm((state) => ({ ...state, description: event.target.value }))}
              />
              <button className="button" type="submit" disabled={!selectedDeal || loading}>
                Add DD Item
              </button>
            </form>
          </div>

          <div className="execution-grid">
            <article>
              <h3>Due Diligence Items</h3>
              <ul className="list">
                {ddItems.map((item) => (
                  <li key={item.id}>
                    <strong>{item.item_name}</strong>
                    <span>
                      {item.status} · {item.completion_percentage}%
                    </span>
                    {(item.status ?? "").toLowerCase() !== "completed" && (
                      <button className="link-button" onClick={() => void markDdComplete(item)}>
                        Mark complete
                      </button>
                    )}
                  </li>
                ))}
                {!ddItems.length && <li>No DD items yet.</li>}
              </ul>
            </article>

            <article>
              <h3>Documents</h3>
              <ul className="list">
                {documents.map((doc) => (
                  <li key={doc.id}>
                    <strong>{doc.filename}</strong>
                    <span>{doc.processing_status ?? "pending"}</span>
                    {!doc.is_processed && (
                      <button className="link-button" onClick={() => void processDocument(doc.id)}>
                        Process now
                      </button>
                    )}
                  </li>
                ))}
                {!documents.length && <li>No documents uploaded yet.</li>}
              </ul>
            </article>

            <article>
              <h3>Tasks</h3>
              <ul className="list">
                {tasks.map((task) => (
                  <li key={task.id} className={task.is_overdue ? "overdue" : ""}>
                    <strong>{task.task_name}</strong>
                    <span>
                      {task.status} {task.is_overdue ? "· overdue" : ""}
                    </span>
                    {(task.status ?? "").toLowerCase() !== "completed" && (
                      <button className="link-button" onClick={() => void markTaskComplete(task)}>
                        Mark complete
                      </button>
                    )}
                  </li>
                ))}
                {!tasks.length && <li>No tasks assigned yet.</li>}
              </ul>
            </article>

            <article className="full-width">
              <h3>Deal Comments</h3>
              <form onSubmit={handleAddComment} className="comment-form">
                <textarea
                  placeholder="Add diligence note"
                  value={commentText}
                  onChange={(event) => setCommentText(event.target.value)}
                />
                <button className="button" type="submit" disabled={!selectedDeal || loading}>
                  Add Comment
                </button>
              </form>
              <ul className="list">
                {comments.map((comment) => (
                  <li key={comment.id}>
                    <strong>{comment.user}</strong>
                    <span>{new Date(comment.created_at).toLocaleString()}</span>
                    <p>{comment.comment_text}</p>
                  </li>
                ))}
                {!comments.length && <li>No comments yet.</li>}
              </ul>
            </article>
          </div>
        </section>
      )}

      {activeTab === "ic" && (
        <section className="panel split">
          <form className="mini-form" onSubmit={handleCreateDecision}>
            <h2>Record IC Decision</h2>
            <p>Selected: {selectedDeal ? `${selectedDeal.deal_name} (#${selectedDeal.id})` : "None"}</p>
            <input
              type="datetime-local"
              value={decisionForm.meeting_date}
              onChange={(event) => setDecisionForm((state) => ({ ...state, meeting_date: event.target.value }))}
            />
            <select
              value={decisionForm.decision}
              onChange={(event) => setDecisionForm((state) => ({ ...state, decision: event.target.value }))}
            >
              <option value="approved">approved</option>
              <option value="rejected">rejected</option>
              <option value="deferred">deferred</option>
              <option value="request_more_info">request_more_info</option>
            </select>
            <input
              placeholder="Attendees (comma separated)"
              value={decisionForm.attendees_csv}
              onChange={(event) => setDecisionForm((state) => ({ ...state, attendees_csv: event.target.value }))}
            />
            <input
              placeholder="Approvals (comma separated)"
              value={decisionForm.approvals_csv}
              onChange={(event) => setDecisionForm((state) => ({ ...state, approvals_csv: event.target.value }))}
            />
            <input
              placeholder="Rejections (comma separated)"
              value={decisionForm.rejections_csv}
              onChange={(event) => setDecisionForm((state) => ({ ...state, rejections_csv: event.target.value }))}
            />
            <textarea
              placeholder="Decision rationale"
              value={decisionForm.decision_rationale}
              onChange={(event) => setDecisionForm((state) => ({ ...state, decision_rationale: event.target.value }))}
            />
            <button className="button button-primary" type="submit" disabled={!selectedDeal || loading}>
              Record Decision
            </button>
          </form>

          <div>
            <h2>IC Decision Ledger</h2>
            <div className="decision-grid">
              {decisions.map((decision) => (
                <article key={decision.id} className="decision-card">
                  <h3>Deal #{decision.deal_id}</h3>
                  <p>{new Date(decision.meeting_date).toLocaleString()}</p>
                  <p className="decision-value">{decision.decision ?? "pending"}</p>
                  <small>
                    Approval: {Math.round((decision.approval_percentage ?? 0) * 100)}% · {decision.recorded_by ?? "unknown"}
                  </small>
                </article>
              ))}
              {!decisions.length && <p>No IC decisions recorded.</p>}
            </div>
          </div>
        </section>
      )}

      {activeTab === "monitoring" && (
        <section className="panel split">
          <article>
            <h2>Portfolio Monitoring</h2>
            <div className="button-row">
              <button className="button" onClick={handleRunAlertsScan} disabled={loading}>
                Run Alert Scan
              </button>
              {alertSummary && <span className="chip">{alertSummary}</span>}
            </div>
            {!portfolioMonitoring && <p>No monitoring data loaded yet. Click Sync Data.</p>}
            {portfolioMonitoring && (
              <div className="monitor-grid">
                <div className="metric-card">
                  <strong>Total Deals</strong>
                  <span>{portfolioMonitoring.total_deals}</span>
                </div>
                <div className="metric-card">
                  <strong>Open Tasks</strong>
                  <span>{portfolioMonitoring.task_health.open}</span>
                </div>
                <div className="metric-card">
                  <strong>Overdue Tasks</strong>
                  <span>{portfolioMonitoring.task_health.overdue}</span>
                </div>
                <div className="metric-card">
                  <strong>Deals Missing IC Decision</strong>
                  <span>{portfolioMonitoring.deals_without_ic_decision_count}</span>
                </div>
                <div className="metric-card">
                  <strong>Open Alerts</strong>
                  <span>{alerts.filter((item) => item.status === "open").length}</span>
                </div>
              </div>
            )}
            {portfolioMonitoring && (
              <>
                <h3>Counts By Stage</h3>
                <ul className="list">
                  {Object.entries(portfolioMonitoring.status_counts).map(([status, count]) => (
                    <li key={status}>
                      <strong>{status}</strong>
                      <span>{count}</span>
                    </li>
                  ))}
                </ul>
                <h3>Deals Lacking IC Decision</h3>
                <ul className="list">
                  {portfolioMonitoring.deals_without_ic_decision.map((deal) => (
                    <li key={deal.deal_id}>
                      <strong>
                        #{deal.deal_id} {deal.deal_name}
                      </strong>
                      <span>
                        {deal.status} {deal.current_stage ? `· ${deal.current_stage}` : ""}
                      </span>
                    </li>
                  ))}
                  {!portfolioMonitoring.deals_without_ic_decision.length && <li>All IC-required deals have a decision.</li>}
                </ul>
              </>
            )}
          </article>

          <article>
            <h2>Selected Deal Monitoring</h2>
            <p>
              <select
                value={selectedDealId ?? ""}
                onChange={(event) => {
                  const id = Number(event.target.value);
                  if (id) {
                    void loadDealContext(id);
                  }
                }}
              >
                <option value="">Choose deal</option>
                {deals.map((deal) => (
                  <option key={deal.id} value={deal.id}>
                    #{deal.id} {deal.deal_name}
                  </option>
                ))}
              </select>
            </p>
            {!dealMonitoring && <p>Select a deal to view monitoring metrics.</p>}
            {dealMonitoring && (
              <div className="monitor-grid">
                <div className="metric-card">
                  <strong>Doc Completion</strong>
                  <span>{Math.round(dealMonitoring.documents.completion_pct * 100)}%</span>
                </div>
                <div className="metric-card">
                  <strong>DD Completion</strong>
                  <span>{Math.round(dealMonitoring.dd_items.completion_pct * 100)}%</span>
                </div>
                <div className="metric-card">
                  <strong>Overdue Tasks</strong>
                  <span>{dealMonitoring.tasks.overdue}</span>
                </div>
                <div className="metric-card">
                  <strong>Open Alerts</strong>
                  <span>{dealMonitoring.open_alerts}</span>
                </div>
              </div>
            )}
            <h3>Open Monitoring Alerts</h3>
            <ul className="list">
              {alerts
                .filter((alert) => !alert.deal_id || alert.deal_id === selectedDealId)
                .slice(0, 6)
                .map((alert) => (
                  <li key={alert.id} className={alert.severity === "high" ? "overdue" : ""}>
                    <strong>{alert.title}</strong>
                    <span>
                      {alert.severity} · {new Date(alert.created_at).toLocaleString()}
                    </span>
                    <p>{alert.message}</p>
                  </li>
                ))}
              {!alerts.length && <li>No monitoring alerts.</li>}
            </ul>
          </article>
        </section>
      )}

      {activeTab === "audit" && (
        <section className="panel">
          <h2>Audit Trail</h2>
          <p>
            <select
              value={selectedDealId ?? ""}
              onChange={(event) => {
                const id = Number(event.target.value);
                if (id) {
                  void loadDealContext(id);
                }
              }}
            >
              <option value="">Choose deal</option>
              {deals.map((deal) => (
                <option key={deal.id} value={deal.id}>
                  #{deal.id} {deal.deal_name}
                </option>
              ))}
            </select>
          </p>
          <ul className="list">
            {auditLogs.map((log) => (
              <li key={log.id}>
                <strong>
                  {log.action} · {log.entity_type}#{log.entity_id}
                </strong>
                <span>
                  {new Date(log.timestamp).toLocaleString()} · {log.user}
                </span>
              </li>
            ))}
            {!auditLogs.length && <li>No audit events loaded.</li>}
          </ul>
        </section>
      )}

      <footer className="status-bar">{message}</footer>
    </div>
  );
}
