import { HttpClient } from '@angular/common/http';
import { computed, inject, Injectable, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import {
  CATEGORIES,
  DEMO_DAILY_TRENDS,
  DEMO_DUPLICATE_CLUSTERS,
  DEMO_EMERGING_TRENDS,
  DEMO_GRIEVANCES,
  DEMO_OFFICERS,
  WARDS,
} from '../data/demo-data';
import {
  CategoryInfo,
  DashboardAnalytics,
  DuplicateCluster,
  EmergingTrend,
  Grievance,
  GrievanceCategory,
  GrievanceStatus,
  NewGrievancePayload,
  Officer,
  OfficerStatus,
  UrgencyLevel,
  WardIntelligence,
} from '../models/civicpulse.models';
import { AiNlpService } from './ai-nlp.service';

interface BackendGrievanceDto {
  id: string;
  title: string;
  description: string;
  category: GrievanceCategory;
  ward: string;
  location: string;
  citizen_alias: string;
  anonymous: boolean;
  submitted_by_user_id: string | null;
  status: GrievanceStatus;
  is_escalated: boolean;
  urgency: UrgencyLevel;
  priority_score: number;
  sentiment: Grievance['sentiment'];
  sentiment_score: number;
  emotion_tone: string;
  ai_confidence: number;
  keywords: string[];
  explainability_signals: Grievance['explainabilitySignals'];
  action_recommendations: string[];
  ai_reasoning: string;
  model_version: string;
  department: string;
  assigned_officer_id: string | null;
  assigned_officer_name: string | null;
  sla_hours: number;
  upvotes: number;
  attachment_name: string | null;
  attachment_url: string | null;
  is_demo_data: boolean;
  created_at: string;
  updated_at: string;
  resolved_at: string | null;
  potential_duplicates: Grievance['potentialDuplicates'];
  status_history: Grievance['statusHistory'];
  resolution_notes: Grievance['resolutionNotes'];
}

interface BackendOfficerDto {
  id: string;
  name: string;
  designation: string;
  department: string;
  ward_coverage: string[];
  email: string;
  phone: string;
  status: OfficerStatus;
  active_cases: number;
  max_capacity: number;
  resolved_this_month: number;
  avg_resolution_hours: number;
  sla_compliance_pct: number;
}

@Injectable({
  providedIn: 'root',
})
export class GrievanceService {
  private readonly http = inject(HttpClient);
  private readonly aiNlp = inject(AiNlpService);

  readonly apiBaseUrl = 'http://https://civicpulse-ai-project.onrender.com/api/v1';
  readonly backendHost = 'http://https://civicpulse-ai-project.onrender.com';

  readonly backendOnline = signal<boolean>(false);
  readonly databaseMode = signal<string>('offline-fallback');
  readonly loading = signal<boolean>(false);
  readonly lastError = signal<string | null>(null);

  private readonly grievancesSignal = signal<Grievance[]>(DEMO_GRIEVANCES);
  private readonly officersSignal = signal<Officer[]>(DEMO_OFFICERS);
  private readonly categoriesListSignal = signal<CategoryInfo[]>([]);
  private readonly dashboardSignal = signal<DashboardAnalytics | null>(null);
  private readonly wardIntelSignal = signal<WardIntelligence[]>([]);
  private readonly emergingTrendsSignal = signal<EmergingTrend[]>(DEMO_EMERGING_TRENDS);
  private readonly duplicateClustersSignal = signal<DuplicateCluster[]>(DEMO_DUPLICATE_CLUSTERS);
  private readonly hotspotWardsSignal = signal<string[]>([]);

  readonly grievances = this.grievancesSignal.asReadonly();
  readonly officers = this.officersSignal.asReadonly();
  readonly categoriesList = this.categoriesListSignal.asReadonly();
  readonly wardIntel = this.wardIntelSignal.asReadonly();
  readonly emergingTrends = this.emergingTrendsSignal.asReadonly();
  readonly duplicateClusters = this.duplicateClustersSignal.asReadonly();
  readonly hotspotWards = this.hotspotWardsSignal.asReadonly();

  readonly wards = WARDS;
  readonly categories = CATEGORIES;

  readonly totalCount = computed(
    () => this.dashboardSignal()?.totalGrievances ?? this.grievancesSignal().length
  );
  readonly openActionCount = computed(
    () =>
      this.dashboardSignal()?.pendingGrievances ??
      this.grievancesSignal().filter((g) => g.status !== 'Resolved' && g.status !== 'Rejected').length
  );
  readonly criticalCount = computed(
    () =>
      this.dashboardSignal()?.criticalGrievances ??
      this.grievancesSignal().filter((g) => g.urgency === 'Critical' && g.status !== 'Resolved').length
  );
  readonly resolvedCount = computed(
    () =>
      this.dashboardSignal()?.resolvedGrievances ??
      this.grievancesSignal().filter((g) => g.status === 'Resolved').length
  );
  readonly avgResolutionHours = computed(() => this.dashboardSignal()?.avgResolutionHours ?? 14.2);
  readonly resolutionRatePct = computed(() => {
    const dash = this.dashboardSignal();
    if (dash) return dash.resolutionRatePct;
    const total = this.totalCount();
    return total ? Math.round((this.resolvedCount() / total) * 100) : 0;
  });
  readonly avgPriorityScore = computed(() => {
    const dash = this.dashboardSignal();
    if (dash) return dash.avgPriorityScore;
    const list = this.grievancesSignal();
    return list.length ? Math.round(list.reduce((a, b) => a + b.priorityScore, 0) / list.length) : 0;
  });
  readonly avgSentimentScore = computed(() => {
    const dash = this.dashboardSignal();
    if (dash) return dash.avgSentimentScore;
    const list = this.grievancesSignal();
    return list.length
      ? Number((list.reduce((a, b) => a + b.sentimentScore, 0) / list.length).toFixed(2))
      : 0;
  });

  readonly sentimentDistribution = computed(() => {
    const dash = this.dashboardSignal();
    if (dash) return dash.sentimentDistribution;
    const list = this.grievancesSignal();
    const t = list.length || 1;
    const pos = list.filter((g) => g.sentiment === 'Positive').length;
    const neu = list.filter((g) => g.sentiment === 'Neutral').length;
    const neg = list.filter((g) => g.sentiment === 'Negative').length;
    const dis = list.filter((g) => g.sentiment === 'Distressed').length;
    return {
      positive: pos,
      neutral: neu,
      negative: neg,
      distressed: dis,
      positivePct: Math.round((pos / t) * 100),
      neutralPct: Math.round((neu / t) * 100),
      negativePct: Math.round((neg / t) * 100),
      distressedPct: Math.round((dis / t) * 100),
    };
  });

  readonly priorityDistribution = computed(() => {
    const dash = this.dashboardSignal();
    if (dash) return dash.priorityDistribution;
    const list = this.grievancesSignal();
    return {
      critical: list.filter((g) => g.urgency === 'Critical').length,
      high: list.filter((g) => g.urgency === 'High').length,
      medium: list.filter((g) => g.urgency === 'Medium').length,
      low: list.filter((g) => g.urgency === 'Low').length,
    };
  });

  readonly categoryBreakdown = computed(() => {
    const dash = this.dashboardSignal();
    if (dash) return dash.categoryBreakdown;
    const list = this.grievancesSignal();
    const t = list.length || 1;
    return CATEGORIES.map((cat) => {
      const items = list.filter((g) => g.category === cat);
      return {
        category: cat,
        count: items.length,
        pct: Math.round((items.length / t) * 100),
        critical: items.filter((g) => g.urgency === 'Critical').length,
        avgSentiment: items.length
          ? Number((items.reduce((a, b) => a + b.sentimentScore, 0) / items.length).toFixed(2))
          : 0,
      };
    }).sort((a, b) => b.count - a.count);
  });

  readonly dailyTrends = computed(
    () => this.dashboardSignal()?.dailyTrends ?? DEMO_DAILY_TRENDS
  );

  readonly weeklyTrends = computed(
    () =>
      this.dashboardSignal()?.weeklyTrends ?? [
        { dateLabel: 'Week -3', submitted: 3, resolved: 2, critical: 0, avgSentiment: -0.18 },
        { dateLabel: 'Week -2', submitted: 4, resolved: 3, critical: 1, avgSentiment: -0.25 },
        { dateLabel: 'Week -1', submitted: 5, resolved: 2, critical: 1, avgSentiment: -0.4 },
        { dateLabel: 'This Wk', submitted: 4, resolved: 1, critical: 3, avgSentiment: -0.62 },
      ]
  );

  readonly criticalAlerts = computed(() =>
    this.grievancesSignal()
      .filter((g) => (g.urgency === 'Critical' || g.isEscalated) && g.status !== 'Resolved')
      .sort((a, b) => b.priorityScore - a.priorityScore)
  );

  readonly wardHeatmap = computed<WardIntelligence[]>(() => {
    if (this.wardIntelSignal().length > 0) return this.wardIntelSignal();
    return WARDS.map((w, idx) => {
      const items = this.grievancesSignal().filter((g) => g.ward === w);
      return {
        wardId: `WARD-${idx}`,
        wardCode: w.split('—')[0].trim(),
        wardName: w,
        zone: 'Municipal Zone',
        totalGrievances: items.length,
        pendingGrievances: items.filter((g) => g.status !== 'Resolved').length,
        criticalCount: items.filter((g) => g.urgency === 'Critical').length,
        avgSentiment: items.length
          ? Number((items.reduce((a, b) => a + b.sentimentScore, 0) / items.length).toFixed(2))
          : 0,
        civicRiskScore: Math.min(100, items.length * 25),
        riskLevel: items.some((g) => g.urgency === 'Critical') ? 'Critical Hotspot' : 'Moderate',
        riskBreakdown: 'Offline fallback estimate',
        dominantCategory: items[0]?.category ?? 'Water Supply',
        isHotspot: items.some((g) => g.urgency === 'Critical'),
        cells: CATEGORIES.map((cat) => {
          const matches = items.filter((g) => g.category === cat);
          return {
            category: cat,
            count: matches.length,
            maxSeverity: matches.reduce((m, g) => Math.max(m, g.priorityScore), 0),
          };
        }),
      };
    });
  });

  constructor() {
    void this.refreshAll();
  }

  async refreshAll(): Promise<void> {
    this.loading.set(true);
    this.lastError.set(null);
    try {
      const health = await firstValueFrom(
        this.http.get<{ status: string; database_mode: string; database_connected: boolean }>(
          `${this.apiBaseUrl}/health`
        )
      );
      this.backendOnline.set(true);
      this.databaseMode.set(health.database_mode);

      const [grievances, officers, categories, dashboard, wards, hotspots] = await Promise.all([
        firstValueFrom(this.http.get<BackendGrievanceDto[]>(`${this.apiBaseUrl}/grievances`)),
        firstValueFrom(this.http.get<BackendOfficerDto[]>(`${this.apiBaseUrl}/officers`)),
        firstValueFrom(this.http.get<CategoryInfo[]>(`${this.apiBaseUrl}/categories`)),
        firstValueFrom(this.http.get<any>(`${this.apiBaseUrl}/analytics/dashboard`)),
        firstValueFrom(this.http.get<any[]>(`${this.apiBaseUrl}/analytics/wards`)),
        firstValueFrom(this.http.get<any>(`${this.apiBaseUrl}/analytics/hotspots`)),
      ]);

      this.grievancesSignal.set(grievances.map((dto) => this.mapGrievance(dto)));
      this.officersSignal.set(officers.map((dto) => this.mapOfficer(dto)));
      this.categoriesListSignal.set(categories);
      this.dashboardSignal.set({
        totalGrievances: dashboard.total_grievances,
        pendingGrievances: dashboard.pending_grievances,
        criticalGrievances: dashboard.critical_grievances,
        resolvedGrievances: dashboard.resolved_grievances,
        avgResolutionHours: dashboard.avg_resolution_hours,
        resolutionRatePct: dashboard.resolution_rate_pct,
        avgPriorityScore: dashboard.avg_priority_score,
        avgSentimentScore: dashboard.avg_sentiment_score,
        sentimentDistribution: {
          positive: dashboard.sentiment_distribution.positive,
          neutral: dashboard.sentiment_distribution.neutral,
          negative: dashboard.sentiment_distribution.negative,
          distressed: dashboard.sentiment_distribution.distressed,
          positivePct: dashboard.sentiment_distribution.positive_pct,
          neutralPct: dashboard.sentiment_distribution.neutral_pct,
          negativePct: dashboard.sentiment_distribution.negative_pct,
          distressedPct: dashboard.sentiment_distribution.distressed_pct,
        },
        priorityDistribution: dashboard.priority_distribution,
        categoryBreakdown: dashboard.category_breakdown.map((c: any) => ({
          category: c.category,
          count: c.count,
          pct: c.pct,
          critical: c.critical,
          avgSentiment: c.avg_sentiment,
        })),
        dailyTrends: dashboard.daily_trends.map((d: any) => ({
          dateLabel: d.date_label,
          submitted: d.submitted,
          resolved: d.resolved,
          critical: d.critical,
          avgSentiment: d.avg_sentiment,
        })),
        weeklyTrends: (dashboard.weekly_trends ?? []).map((w: any) => ({
          dateLabel: w.date_label,
          submitted: w.submitted,
          resolved: w.resolved,
          critical: w.critical,
          avgSentiment: w.avg_sentiment,
        })),
        isDemoData: dashboard.is_demo_data,
      });
      this.wardIntelSignal.set(
        wards.map((w) => ({
          wardId: w.ward_id,
          wardCode: w.ward_code,
          wardName: w.ward_name,
          zone: w.zone,
          totalGrievances: w.total_grievances,
          pendingGrievances: w.pending_grievances,
          criticalCount: w.critical_count,
          avgSentiment: w.avg_sentiment,
          civicRiskScore: w.civic_risk_score,
          riskLevel: w.risk_level,
          riskBreakdown: w.risk_breakdown,
          dominantCategory: w.dominant_category,
          isHotspot: w.is_hotspot,
          cells: w.cells.map((c: any) => ({
            category: c.category,
            count: c.count,
            maxSeverity: c.max_severity,
          })),
        }))
      );
      this.emergingTrendsSignal.set(
        (hotspots.emerging_alerts ?? []).map((a: any) => ({
          id: a.id,
          ward: a.ward,
          category: a.category,
          title: a.title,
          spikePercent: a.spike_percent,
          reportCount: a.report_count,
          windowLabel: a.window_label,
          severity: a.severity,
          recommendedAction: a.recommended_action,
        }))
      );
      this.duplicateClustersSignal.set(
        (hotspots.duplicate_clusters ?? []).map((c: any) => ({
          clusterId: c.cluster_id,
          ward: c.ward,
          category: c.category,
          topicSummary: c.topic_summary,
          similarityPct: c.similarity_pct,
          grievanceIds: c.grievance_ids,
          grievanceTitles: c.grievance_titles,
          reportCount: c.report_count,
        }))
      );
      this.hotspotWardsSignal.set(hotspots.hotspot_wards ?? []);
    } catch {
      this.backendOnline.set(false);
      this.databaseMode.set('offline-fallback');
    } finally {
      this.loading.set(false);
    }
  }

  async fetchGrievanceDetail(id: string): Promise<Grievance | null> {
    if (!this.backendOnline()) {
      return this.grievancesSignal().find((g) => g.id === id) ?? null;
    }
    try {
      const dto = await firstValueFrom(
        this.http.get<BackendGrievanceDto>(`${this.apiBaseUrl}/grievances/${id}`)
      );
      const mapped = this.mapGrievance(dto);
      this.grievancesSignal.update((list) =>
        list.map((g) => (g.id === id ? mapped : g))
      );
      return mapped;
    } catch {
      return this.grievancesSignal().find((g) => g.id === id) ?? null;
    }
  }

  async submitGrievance(payload: NewGrievancePayload): Promise<Grievance> {
    if (this.backendOnline()) {
      const createdDto = await firstValueFrom(
        this.http.post<BackendGrievanceDto>(`${this.apiBaseUrl}/grievances`, {
          title: payload.title.trim(),
          description: payload.description.trim(),
          category: payload.category,
          ward: payload.ward,
          location: payload.location.trim(),
          citizen_alias: payload.citizenAlias.trim() || 'Demo Citizen',
          anonymous: payload.anonymous,
          attachment_name: payload.attachmentName || null,
        })
      );

      let finalDto = createdDto;
      if (payload.attachmentName && payload.attachmentDataUrl) {
        try {
          finalDto = await firstValueFrom(
            this.http.post<BackendGrievanceDto>(
              `${this.apiBaseUrl}/grievances/${createdDto.id}/attachment`,
              {
                filename: payload.attachmentName,
                data_url: payload.attachmentDataUrl,
              }
            )
          );
        } catch {
          // Keep grievance even if attachment upload fails
        }
      }

      await this.refreshAll();
      return this.mapGrievance(finalDto);
    }

    // Offline local fallback
    const analysis = this.aiNlp.analyzeText(payload.title, payload.description, payload.category);
    const nowIso = new Date().toISOString();
    const g: Grievance = {
      id: `CP-2026-${1020 + this.grievancesSignal().length}`,
      title: payload.title.trim(),
      description: payload.description.trim(),
      category: analysis.predictedCategory,
      ward: payload.ward,
      location: payload.location.trim(),
      citizenName: payload.anonymous ? 'Anonymous Citizen' : payload.citizenAlias || 'Demo Citizen',
      anonymous: payload.anonymous,
      submittedByUserId: null,
      createdAt: nowIso,
      updatedAt: nowIso,
      resolvedAt: null,
      status: analysis.urgency === 'Critical' ? 'Under Review' : 'Submitted',
      isEscalated: analysis.urgency === 'Critical',
      urgency: analysis.urgency,
      priorityScore: analysis.priorityScore,
      sentiment: analysis.sentiment,
      sentimentScore: analysis.sentimentScore,
      emotionTone: analysis.emotionTone,
      aiConfidence: analysis.categoryConfidence,
      keywords: analysis.keywords,
      explainabilitySignals: analysis.explainabilitySignals,
      actionRecommendations: analysis.actionRecommendations,
      aiReasoning: analysis.reasoning,
      modelVersion: analysis.modelVersion,
      department: analysis.recommendedDepartment,
      assignedOfficerId: null,
      assignedOfficerName: null,
      slaHours: analysis.estimatedSlaHours,
      upvotes: 1,
      attachmentName: payload.attachmentName || null,
      attachmentUrl: payload.attachmentDataUrl || null,
      isDemoData: true,
      potentialDuplicates: [],
      statusHistory: [],
      resolutionNotes: [],
    };
    this.grievancesSignal.update((list) => [g, ...list]);
    return g;
  }

  async updateGrievanceStatus(
    id: string,
    status: GrievanceStatus,
    resolutionNote?: string,
    escalate?: boolean
  ): Promise<void> {
    if (this.backendOnline()) {
      await firstValueFrom(
        this.http.patch<BackendGrievanceDto>(`${this.apiBaseUrl}/grievances/${id}/status`, {
          status,
          resolution_note: resolutionNote || null,
          escalate: escalate ?? null,
        })
      );
      await this.refreshAll();
      return;
    }

    const nowIso = new Date().toISOString();
    this.grievancesSignal.update((list) =>
      list.map((g) =>
        g.id === id
          ? {
              ...g,
              status,
              isEscalated: escalate ?? g.isEscalated,
              updatedAt: nowIso,
              resolvedAt: status === 'Resolved' ? nowIso : g.resolvedAt,
            }
          : g
      )
    );
  }

  async assignOfficer(grievanceId: string, officerId: string | null, note = ''): Promise<void> {
    if (this.backendOnline()) {
      await firstValueFrom(
        this.http.post<BackendGrievanceDto>(`${this.apiBaseUrl}/grievances/${grievanceId}/assign`, {
          officer_id: officerId || null,
          note,
        })
      );
      await this.refreshAll();
      return;
    }

    const officer = this.getOfficerById(officerId);
    this.grievancesSignal.update((list) =>
      list.map((g) =>
        g.id === grievanceId
          ? {
              ...g,
              assignedOfficerId: officerId,
              assignedOfficerName: officer?.name ?? null,
              status: officerId && g.status === 'Submitted' ? 'Assigned' : g.status,
            }
          : g
      )
    );
  }

  async upvoteGrievance(id: string): Promise<void> {
    if (this.backendOnline()) {
      await firstValueFrom(
        this.http.post<BackendGrievanceDto>(`${this.apiBaseUrl}/grievances/${id}/upvote`, {})
      );
      await this.refreshAll();
      return;
    }
    this.grievancesSignal.update((list) =>
      list.map((g) => (g.id === id ? { ...g, upvotes: g.upvotes + 1 } : g))
    );
  }

  async updateOfficerStatus(officerId: string, status: OfficerStatus): Promise<void> {
    if (this.backendOnline()) {
      await firstValueFrom(
        this.http.patch<BackendOfficerDto>(`${this.apiBaseUrl}/officers/${officerId}`, { status })
      );
      await this.refreshAll();
      return;
    }
    this.officersSignal.update((list) =>
      list.map((o) => (o.id === officerId ? { ...o, status } : o))
    );
  }

  async createOfficer(payload: {
    name: string;
    designation: string;
    department: string;
    ward_coverage: string[];
    email: string;
    phone: string;
    max_capacity: number;
  }): Promise<void> {
    await firstValueFrom(this.http.post<BackendOfficerDto>(`${this.apiBaseUrl}/officers`, payload));
    await this.refreshAll();
  }

  async createCategory(payload: {
    name: string;
    department: string;
    default_sla_hours: number;
    description: string;
  }): Promise<void> {
    await firstValueFrom(this.http.post<CategoryInfo>(`${this.apiBaseUrl}/categories`, payload));
    await this.refreshAll();
  }

  async deleteCategory(categoryId: string): Promise<void> {
    await firstValueFrom(this.http.delete(`${this.apiBaseUrl}/categories/${categoryId}`));
    await this.refreshAll();
  }

  async resetDemoData(): Promise<void> {
    await firstValueFrom(this.http.post(`${this.apiBaseUrl}/admin/reset-demo`, {}));
    await this.refreshAll();
  }

  getOfficerById(officerId: string | null): Officer | undefined {
    if (!officerId) return undefined;
    return this.officersSignal().find((o) => o.id === officerId);
  }

  private mapGrievance(dto: BackendGrievanceDto): Grievance {
    return {
      id: dto.id,
      title: dto.title,
      description: dto.description,
      category: dto.category,
      ward: dto.ward,
      location: dto.location,
      citizenName: dto.citizen_alias,
      anonymous: dto.anonymous,
      submittedByUserId: dto.submitted_by_user_id,
      createdAt: dto.created_at,
      updatedAt: dto.updated_at,
      resolvedAt: dto.resolved_at,
      status: dto.status,
      isEscalated: dto.is_escalated,
      urgency: dto.urgency,
      priorityScore: dto.priority_score,
      sentiment: dto.sentiment,
      sentimentScore: dto.sentiment_score,
      emotionTone: dto.emotion_tone,
      aiConfidence: dto.ai_confidence,
      keywords: dto.keywords,
      explainabilitySignals: dto.explainability_signals ?? [],
      actionRecommendations: dto.action_recommendations ?? [],
      aiReasoning: dto.ai_reasoning,
      modelVersion: dto.model_version,
      department: dto.department,
      assignedOfficerId: dto.assigned_officer_id,
      assignedOfficerName: dto.assigned_officer_name,
      slaHours: dto.sla_hours,
      upvotes: dto.upvotes,
      attachmentName: dto.attachment_name,
      attachmentUrl: dto.attachment_url
        ? dto.attachment_url.startsWith('http')
          ? dto.attachment_url
          : `${this.backendHost}${dto.attachment_url}`
        : null,
      isDemoData: dto.is_demo_data,
      potentialDuplicates: dto.potential_duplicates ?? [],
      statusHistory: dto.status_history ?? [],
      resolutionNotes: dto.resolution_notes ?? [],
    };
  }

  private mapOfficer(dto: BackendOfficerDto): Officer {
    const initials = dto.name
      .split(' ')
      .filter((p) => p.length > 0 && !p.startsWith('('))
      .slice(0, 2)
      .map((p) => p[0].toUpperCase())
      .join('');
    return {
      id: dto.id,
      name: dto.name,
      designation: dto.designation,
      department: dto.department,
      wardCoverage: dto.ward_coverage,
      email: dto.email,
      phone: dto.phone,
      status: dto.status,
      activeCases: dto.active_cases,
      maxCapacity: dto.max_capacity,
      resolvedThisMonth: dto.resolved_this_month,
      avgResolutionHours: dto.avg_resolution_hours,
      slaCompliancePct: dto.sla_compliance_pct,
      avatarInitials: initials || 'OF',
    };
  }
}
