export type DealStatus =
  | "submitted"
  | "analyst_review"
  | "risk_review"
  | "legal_review"
  | "ic_pending"
  | "approved"
  | "rejected"
  | "on_hold";

export interface Deal {
  id: number;
  deal_name: string;
  target_name: string;
  deal_type?: string;
  industry?: string;
  geography?: string;
  deal_size?: number;
  valuation?: number;
  currency: string;
  source?: string;
  originator?: string;
  status: DealStatus;
  current_stage?: string;
  submitted_date: string;
  created_at: string;
}

export interface Task {
  id: number;
  deal_id: number;
  task_type?: string;
  task_name: string;
  description?: string;
  assigned_to?: string;
  status?: string;
  due_date?: string;
  started_at?: string;
  completed_at?: string;
  completed_by?: string;
  is_overdue: boolean;
}

export interface DDItem {
  id: number;
  deal_id: number;
  category?: string;
  item_name: string;
  status?: string;
  completion_percentage: number;
  risk_rating?: string;
  findings?: string;
}

export interface DocumentItem {
  id: number;
  deal_id: number;
  filename: string;
  file_type?: string;
  document_type?: string;
  processing_status?: string;
  is_processed: boolean;
  uploaded_at: string;
}

export interface ICDecision {
  id: number;
  deal_id: number;
  meeting_date: string;
  decision?: string;
  approval_percentage?: number;
  recorded_by?: string;
}

export interface DemoUser {
  role: string;
  display_name: string;
  email: string;
  x_user: string;
}

export interface Branding {
  firm_name: string;
  firm_logo_url?: string;
}

export interface CommentItem {
  id: number;
  deal_id: number;
  user: string;
  comment_text: string;
  tagged_section?: string;
  created_at: string;
}

export interface AuditLogItem {
  id: number;
  entity_type: string;
  entity_id: number;
  action: string;
  user: string;
  before_state?: Record<string, unknown>;
  after_state?: Record<string, unknown>;
  timestamp: string;
}

export interface DealMonitoring {
  deal_id: number;
  deal_name: string;
  status: string;
  current_stage?: string;
  documents: {
    total: number;
    processed?: number;
    completion_pct: number;
  };
  dd_items: {
    total: number;
    completed?: number;
    completion_pct: number;
  };
  tasks: {
    total: number;
    open: number;
    completed: number;
    overdue: number;
    overdue_task_ids: number[];
  };
  open_alerts: number;
  latest_ic_decision?: {
    id: number;
    meeting_date: string;
    decision?: string;
    approval_percentage?: number;
    recorded_by?: string;
  };
  generated_at: string;
}

export interface PortfolioMonitoring {
  generated_at: string;
  total_deals: number;
  status_counts: Record<string, number>;
  task_health: {
    total: number;
    open: number;
    overdue: number;
  };
  approved_deals_at_risk: Array<{
    deal_id: number;
    deal_name: string;
    overdue_task_count: number;
    overdue_task_ids: number[];
  }>;
  upcoming_closes_30d: Array<{
    deal_id: number;
    deal_name: string;
    target_close_date?: string;
    status: string;
  }>;
  deals_without_ic_decision_count: number;
  deals_without_ic_decision: Array<{
    deal_id: number;
    deal_name: string;
    status: string;
    current_stage?: string;
  }>;
}

export interface MonitoringAlert {
  id: number;
  deal_id?: number;
  severity: string;
  title: string;
  message: string;
  source: string;
  status: string;
  details?: Record<string, unknown>;
  created_at: string;
}
