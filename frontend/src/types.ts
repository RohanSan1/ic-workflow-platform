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
  assigned_to?: string;
  status?: string;
  due_date?: string;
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
