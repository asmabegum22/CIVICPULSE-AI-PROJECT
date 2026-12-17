import { CommonModule } from '@angular/common';
import { Component, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { GrievanceService } from '../../core/services/grievance.service';
import { GrievanceDetailModalComponent } from '../../shared/components/grievance-detail-modal/grievance-detail-modal';
import { SentimentPillComponent } from '../../shared/components/sentiment-pill/sentiment-pill';
import { StatCardComponent } from '../../shared/components/stat-card/stat-card';
import { StatusBadgeComponent } from '../../shared/components/status-badge/status-badge';
import { UrgencyBadgeComponent } from '../../shared/components/urgency-badge/urgency-badge';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [
    CommonModule,
    RouterLink,
    StatCardComponent,
    UrgencyBadgeComponent,
    StatusBadgeComponent,
    SentimentPillComponent,
    GrievanceDetailModalComponent,
  ],
  templateUrl: './dashboard.html',
  styleUrl: './dashboard.css',
})
export class DashboardComponent {
  private readonly grievanceService = inject(GrievanceService);

  readonly selectedGrievanceId = signal<string | null>(null);
  readonly trendMode = signal<'daily' | 'weekly'>('daily');

  readonly totalCount = this.grievanceService.totalCount;
  readonly openActionCount = this.grievanceService.openActionCount;
  readonly criticalCount = this.grievanceService.criticalCount;
  readonly resolvedCount = this.grievanceService.resolvedCount;
  readonly avgResolutionHours = this.grievanceService.avgResolutionHours;
  readonly resolutionRatePct = this.grievanceService.resolutionRatePct;
  readonly avgPriorityScore = this.grievanceService.avgPriorityScore;
  readonly avgSentimentScore = this.grievanceService.avgSentimentScore;
  readonly sentimentDistribution = this.grievanceService.sentimentDistribution;
  readonly priorityDistribution = this.grievanceService.priorityDistribution;
  readonly categoryBreakdown = this.grievanceService.categoryBreakdown;
  readonly dailyTrends = this.grievanceService.dailyTrends;
  readonly weeklyTrends = this.grievanceService.weeklyTrends;
  readonly wardHeatmap = this.grievanceService.wardHeatmap;
  readonly emergingTrends = this.grievanceService.emergingTrends;
  readonly backendOnline = this.grievanceService.backendOnline;
  readonly loading = this.grievanceService.loading;

  readonly activeTrends = computed(() =>
    this.trendMode() === 'daily' ? this.dailyTrends() : this.weeklyTrends()
  );

  readonly priorityQueue = computed(() =>
    [...this.grievanceService.grievances()]
      .filter((g) => g.status !== 'Resolved' && g.status !== 'Rejected')
      .sort((a, b) => b.priorityScore - a.priorityScore)
      .slice(0, 6)
  );

  readonly maxTrendVolume = computed(() => {
    const points = this.activeTrends();
    return Math.max(4, ...points.map((p) => Math.max(p.submitted, p.resolved)));
  });

  readonly maxWardVolume = computed(() =>
    Math.max(1, ...this.wardHeatmap().map((w) => w.totalGrievances))
  );

  readonly sentimentRingBackground = computed(() => {
    const d = this.sentimentDistribution();
    const disEnd = d.distressedPct;
    const negEnd = disEnd + d.negativePct;
    const neuEnd = negEnd + d.neutralPct;
    return `conic-gradient(#b91c1c 0% ${disEnd}%, #ea580c ${disEnd}% ${negEnd}%, #94a3b8 ${negEnd}% ${neuEnd}%, #0d9488 ${neuEnd}% 100%)`;
  });

  officerName(officerId: string | null, cachedName: string | null): string {
    return cachedName ?? this.grievanceService.getOfficerById(officerId)?.name ?? 'Unassigned';
  }
}
