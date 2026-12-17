import { CommonModule } from '@angular/common';
import { Component, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { CATEGORIES, WARDS } from '../../core/data/demo-data';
import { GrievanceService } from '../../core/services/grievance.service';
import { GrievanceDetailModalComponent } from '../../shared/components/grievance-detail-modal/grievance-detail-modal';
import { StatusBadgeComponent } from '../../shared/components/status-badge/status-badge';
import { UrgencyBadgeComponent } from '../../shared/components/urgency-badge/urgency-badge';

@Component({
  selector: 'app-community-analytics',
  standalone: true,
  imports: [
    CommonModule,
    RouterLink,
    UrgencyBadgeComponent,
    StatusBadgeComponent,
    GrievanceDetailModalComponent,
  ],
  templateUrl: './community-analytics.html',
  styleUrl: './community-analytics.css',
})
export class CommunityAnalyticsComponent {
  private readonly grievanceService = inject(GrievanceService);

  readonly categories = CATEGORIES;
  readonly wardHeatmap = this.grievanceService.wardHeatmap;
  readonly emergingTrends = this.grievanceService.emergingTrends;
  readonly duplicateClusters = this.grievanceService.duplicateClusters;

  readonly selectedWard = signal<string>(WARDS[4]);
  readonly selectedGrievanceId = signal<string | null>(null);

  readonly selectedWardRow = computed(
    () => this.wardHeatmap().find((w) => w.wardName === this.selectedWard()) ?? this.wardHeatmap()[0]
  );

  readonly selectedWardGrievances = computed(() =>
    this.grievanceService
      .grievances()
      .filter((g) => g.ward === this.selectedWard())
      .sort((a, b) => b.priorityScore - a.priorityScore)
  );

  shortCategory(cat: string): string {
    return cat === 'Public Safety' ? 'Safety' : cat.split(' ')[0];
  }

  cellIntensityClass(count: number, maxSeverity: number): string {
    if (count === 0) return 'heat-0';
    if (maxSeverity >= 82 || count >= 3) return 'heat-critical';
    if (maxSeverity >= 65 || count >= 2) return 'heat-high';
    if (maxSeverity >= 42) return 'heat-medium';
    return 'heat-low';
  }
}
