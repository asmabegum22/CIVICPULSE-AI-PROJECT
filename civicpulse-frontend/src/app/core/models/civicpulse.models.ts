export type GrievanceCategory =
  | 'Water Supply'
  | 'Roads'
  | 'Electricity'
  | 'Sanitation'
  | 'Drainage'
  | 'Public Safety'
  | 'Streetlights'
  | 'Other';

export type UrgencyLevel = 'Critical' | 'High' | 'Medium' | 'Low';

export type SentimentType = 'Positive' | 'Neutral' | 'Negative' | 'Distressed';

export type GrievanceStatus =
  | 'Submitted'
  | 'Under Review'
  | 'Assigned'
  | 'In Progress'
  | 'Resolved'
  | 'Rejected';

export type OfficerStatus = 'Active' | 'Field Duty' | 'Overloaded' | 'Off Duty';

export type UserRole = 'Administrator' | 'Municipal Officer' | 'Citizen';

export interface AuthUser {
  id: string;
  full_name: string;
  email: string;
  role: UserRole;
  officer_id: string | null;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: AuthUser;
}

export interface ExplainabilitySignal {
  factor: string;
  contribution: string;
  evidence: string;
  weight: number;
}

export interface DuplicateCandidate {
  grievance_id: string;
  title: string;
  ward: string;
  category: string;
  status: string;
  similarity_pct: number;
}

export interface AiAnalysisResult {
  predictedCategory: GrievanceCategory;
  categoryConfidence: number;
  sentiment: SentimentType;
  sentimentScore: number;
  emotionTone: string;
  urgency: UrgencyLevel;
  priorityScore: number;
  keywords: string[];
  explainabilitySignals: ExplainabilitySignal[];
  actionRecommendations: string[];
  recommendedDepartment: string;
  estimatedSlaHours: number;
  reasoning: string;
  potentialDuplicates: DuplicateCandidate[];
  modelVersion: string;
}

export interface StatusHistoryItem {
  id: string;
  from_status: string | null;
  to_status: string;
  changed_by: string;
  note: string;
  changed_at: string;
}

export interface ResolutionNoteItem {
  id: string;
  author_name: string;
  author_role: string;
  note: string;
  created_at: string;
}

export interface Grievance {
  id: string;
  title: string;
  description: string;
  category: GrievanceCategory;
  ward: string;
  location: string;
  citizenName: string;
  anonymous: boolean;
  submittedByUserId: string | null;
  createdAt: string;
  updatedAt: string;
  resolvedAt: string | null;
  status: GrievanceStatus;
  isEscalated: boolean;
  urgency: UrgencyLevel;
  priorityScore: number;
  sentiment: SentimentType;
  sentimentScore: number;
  emotionTone: string;
  aiConfidence: number;
  keywords: string[];
  explainabilitySignals: ExplainabilitySignal[];
  actionRecommendations: string[];
  aiReasoning: string;
  modelVersion: string;
  department: string;
  assignedOfficerId: string | null;
  assignedOfficerName: string | null;
  slaHours: number;
  upvotes: number;
  attachmentName?: string | null;
  attachmentUrl?: string | null;
  isDemoData: boolean;
  potentialDuplicates: DuplicateCandidate[];
  statusHistory: StatusHistoryItem[];
  resolutionNotes: ResolutionNoteItem[];
}

export interface Officer {
  id: string;
  name: string;
  designation: string;
  department: string;
  wardCoverage: string[];
  email: string;
  phone: string;
  status: OfficerStatus;
  activeCases: number;
  maxCapacity: number;
  resolvedThisMonth: number;
  avgResolutionHours: number;
  slaCompliancePct: number;
  avatarInitials: string;
}

export interface CategoryInfo {
  id: string;
  name: string;
  department: string;
  default_sla_hours: number;
  description: string;
}

export interface DailyTrendPoint {
  dateLabel: string;
  submitted: number;
  resolved: number;
  critical: number;
  avgSentiment: number;
}

export interface DashboardAnalytics {
  totalGrievances: number;
  pendingGrievances: number;
  criticalGrievances: number;
  resolvedGrievances: number;
  avgResolutionHours: number;
  resolutionRatePct: number;
  avgPriorityScore: number;
  avgSentimentScore: number;
  sentimentDistribution: {
    positive: number;
    neutral: number;
    negative: number;
    distressed: number;
    positivePct: number;
    neutralPct: number;
    negativePct: number;
    distressedPct: number;
  };
  priorityDistribution: {
    critical: number;
    high: number;
    medium: number;
    low: number;
  };
  categoryBreakdown: {
    category: string;
    count: number;
    pct: number;
    critical: number;
    avgSentiment: number;
  }[];
  dailyTrends: DailyTrendPoint[];
  weeklyTrends: DailyTrendPoint[];
  isDemoData: boolean;
}

export interface WardIntelligence {
  wardId: string;
  wardCode: string;
  wardName: string;
  zone: string;
  totalGrievances: number;
  pendingGrievances: number;
  criticalCount: number;
  avgSentiment: number;
  civicRiskScore: number;
  riskLevel: string;
  riskBreakdown: string;
  dominantCategory: string;
  isHotspot: boolean;
  cells: { category: string; count: number; maxSeverity: number }[];
}

export interface EmergingTrend {
  id: string;
  ward: string;
  category: string;
  title: string;
  spikePercent: number;
  reportCount: number;
  windowLabel: string;
  severity: UrgencyLevel;
  recommendedAction: string;
}

export interface DuplicateCluster {
  clusterId: string;
  ward: string;
  category: string;
  topicSummary: string;
  similarityPct: number;
  grievanceIds: string[];
  grievanceTitles: string[];
  reportCount: number;
}

export interface NewGrievancePayload {
  title: string;
  description: string;
  category: GrievanceCategory | 'Auto-Detect';
  ward: string;
  location: string;
  citizenAlias: string;
  anonymous: boolean;
  attachmentName?: string;
  attachmentDataUrl?: string;
}
