import { FormEvent, useMemo, useState } from "react";

import { api } from "./api";
import type { DDItem, Deal, DealStatus, DocumentItem, ICDecision, Task } from "./types";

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

type TabKey = "pipeline" | "intake" | "execution" | "ic";

const INITIAL_FORM = {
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

export default function App() {
  const [activeTab, setActiveTab] = useState<TabKey>("pipeline");
  const [deals, setDeals] = useState<Deal[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [ddItems, setDdItems] = useState<DDItem[]>([]);
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [decisions, setDecisions] = useState<ICDecision[]>([]);
  const [selectedDealId, setSelectedDealId] = useState<number | null>(null);
  const [form, setForm] = useState(INITIAL_FORM);
  const [transitionTarget, setTransitionTarget] = useState<DealStatus>("analyst_review");
  const [transitionReason, setTransitionReason] = useState("");
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("Ready");

  const selectedDeal = useMemo(
    () => deals.find((deal) => deal.id === selectedDealId) ?? null,
    [deals, selectedDealId],
  );

  async function loadDeals() {
    setLoading(true);
    try {
      const [dealData, taskData, decisionData] = await Promise.all([
        api.listDeals(),
        api.listTasks(),
        api.listDecisions(),
      ]);
      setDeals(dealData);
      setTasks(taskData);
      setDecisions(decisionData);
      setMessage(`Loaded ${dealData.length} deals`);
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setLoading(false);
    }
  }

  async function loadExecutionData(dealId: number) {
    setLoading(true);
    setSelectedDealId(dealId);
    try {
      const [dd, docs, tsks] = await Promise.all([
        api.listDdItems(dealId),
        api.listDocuments(dealId),
        api.listTasks(dealId),
      ]);
      setDdItems(dd);
      setDocuments(docs);
      setTasks(tsks);
      setMessage(`Loaded execution data for deal #${dealId}`);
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
      await api.createDeal({
        ...form,
        deal_size: form.deal_size ? Number(form.deal_size) : undefined,
        valuation: form.valuation ? Number(form.valuation) : undefined,
      });
      setForm(INITIAL_FORM);
      setMessage("Deal created");
      await loadDeals();
      setActiveTab("pipeline");
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setLoading(false);
    }
  }

  async function handleTransition() {
    if (!selectedDeal) {
      setMessage("Select a deal first");
      return;
    }

    setLoading(true);
    try {
      await api.transitionDeal(selectedDeal.id, transitionTarget, transitionReason || undefined);
      setTransitionReason("");
      setMessage(`Deal #${selectedDeal.id} moved to ${transitionTarget}`);
      await loadDeals();
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setLoading(false);
    }
  }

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

  return (
    <div className="app-shell">
      <header className="hero">
        <div>
          <p className="eyebrow">Unified Investment Operating System</p>
          <h1>IC Workflow Command Center</h1>
          <p className="hero-copy">
            Intake, diligence, approvals, and post-vote traceability in one operating surface.
          </p>
        </div>
        <button className="button button-primary" onClick={loadDeals} disabled={loading}>
          {loading ? "Syncing..." : "Sync Data"}
        </button>
      </header>

      <nav className="tabs">
        {[
          { key: "pipeline", label: "Deal Pipeline" },
          { key: "intake", label: "New Intake" },
          { key: "execution", label: "Diligence" },
          { key: "ic", label: "IC Decisions" },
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
            <h3>Workflow Transition</h3>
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
              <button className="button button-accent" onClick={handleTransition} disabled={!selectedDeal || loading}>
                Move Deal
              </button>
            </div>
          </div>
        </section>
      )}

      {activeTab === "intake" && (
        <section className="panel split">
          <form className="intake-form" onSubmit={handleCreateDeal}>
            <h2>New Deal Intake</h2>
            {Object.entries(form).map(([key, value]) => (
              <label key={key}>
                <span>{key.replaceAll("_", " ")}</span>
                <input
                  value={value}
                  onChange={(event) => setForm((state) => ({ ...state, [key]: event.target.value }))}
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
              <li>Capture source, sponsor, and ownership context.</li>
              <li>Attach latest financials and legal packet after intake.</li>
              <li>Transition to analyst review only when mandatory DD items exist.</li>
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
                  void loadExecutionData(id);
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
                  </li>
                ))}
                {!tasks.length && <li>No tasks assigned yet.</li>}
              </ul>
            </article>
          </div>
        </section>
      )}

      {activeTab === "ic" && (
        <section className="panel">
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
        </section>
      )}

      <footer className="status-bar">{message}</footer>
    </div>
  );
}
