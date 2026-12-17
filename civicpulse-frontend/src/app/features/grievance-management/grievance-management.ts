import { CommonModule } from '@angular/common';
import { Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { CATEGORIES, WARDS } from '../../core/data/demo-data';
import {
  GrievanceCategory,
  GrievanceStatus,
  SentimentType,
  UrgencyLevel,
} from '../../core/models/civicpulse.models';
import { AuthService } from '../../core/services/auth.service';
import { GrievanceService } from '../../core/services/grievance.service';
import { GrievanceDetailModalComponent } from '../../shared/components/grievance-detail-modal/grievance-detail-modal';
import { SentimentPillComponent } from '../../shared/components/sentiment-pill/sentiment-pill';
import { StatusBadgeComponent } from '../../shared/components/status-badge/status-badge';
import { UrgencyBadgeComponent } from '../../shared/components/urgency-badge/urgency-badge';

@Component({
  selector: 'app-grievance-management',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    RouterLink,
    UrgencyBadgeComponent,
    StatusBadgeComponent,
    SentimentPillComponent,
    GrievanceDetailModalComponent,
  ],
  templateUrl: './grievance-management.html',
  styleUrl: './grievance-management.css',
})
export class GrievanceManagementComponent {
  private readonly grievanceService = inject(GrievanceService);
  private readonly authService = inject(AuthService);
  private readonly route = inject(ActivatedRoute);

  readonly categories = CATEGORIES;
  readonly wards = WARDS;
  readonly statuses: GrievanceStatus[] = [
    'Submitted',
    'Under Review',
    'Assigned',
    'In Progress',
    'Resolved',
    'Rejected',
  ];
  readonly urgencies: UrgencyLevel[] = ['Critical', 'High', 'Medium', 'Low'];
  readonly sentiments: SentimentType[] = ['Distressed', 'Negative', 'Neutral', 'Positive'];

  readonly canUpdateStatus = this.authService.canUpdateStatus;
  readonly currentUser = this.authService.currentUser;

  readonly searchQuery = signal('');
  readonly selectedCategory = signal<GrievanceCategory | 'All'>('All');
  readonly selectedStatus = signal<GrievanceStatus | 'All'>('All');
  readonly selectedUrgency = signal<UrgencyLevel | 'All'>('All');
  readonly selectedSentiment = signal<SentimentType | 'All'>('All');
  readonly selectedWard = signal<string>('All');
  readonly quickTab = signal<'all' | 'critical' | 'unassigned' | 'resolved' | 'mine'>('all');
  readonly sortBy = signal<'priority' | 'newest' | 'upvotes'>('priority');

  readonly selectedGrievanceId = signal<string | null>(null);
  readonly actionError = signal<string | null>(null);

  readonly filteredGrievances = computed(() => {
    const q = this.searchQuery().trim().toLowerCase();
    const cat = this.selectedCategory();
    const st = this.selectedStatus();
    const urg = this.selectedUrgency();
    const sent = this.selectedSentiment();
    const ward = this.selectedWard();
    const tab = this.quickTab();
    const sort = this.sortBy();
    const user = this.currentUser();

    const filtered = this.grievanceService.grievances().filter((g) => {
      if (tab === 'critical' && g.urgency !== 'Critical') return false;
      if (tab === 'unassigned' && (g.assignedOfficerId !== null || g.status === 'Resolved')) return false;
      if (tab === 'resolved' && g.status !== 'Resolved') return false;
      if (tab === 'mine' && user) {
        if (user.role === 'Municipal Officer' && user.officer_id) {
          if (g.assignedOfficerId !== user.officer_id) return false;
        } else if (g.submittedByUserId !== user.id) {
          return false;
        }
      }

      if (cat !== 'All' && g.category !== cat) return false;
      if (st !== 'All' && g.status !== st) return false;
      if (urg !== 'All' && g.urgency !== urg) return false;
      if (sent !== 'All' && g.sentiment !== sent) return false;
      if (ward !== 'All' && g.ward !== ward) return false;

      if (q) {
        const haystack = [
          g.id,
          g.title,
          g.description,
          g.ward,
          g.location,
          g.citizenName,
          g.category,
          ...g.keywords,
        ]
          .join(' ')
          .toLowerCase();
        if (!haystack.includes(q)) return false;
      }

      return true;
    });

    return [...filtered].sort((a, b) => {
      if (sort === 'priority') return b.priorityScore - a.priorityScore;
      if (sort === 'upvotes') return b.upvotes - a.upvotes;
      return new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime();
    });
  });

  readonly tabCounts = computed(() => {
    const all = this.grievanceService.grievances();
    const user = this.currentUser();
    const mine = user
      ? all.filter((g) =>
          user.role === 'Municipal Officer' && user.officer_id
            ? g.assignedOfficerId === user.officer_id
            : g.submittedByUserId === user.id
        ).length
      : 0;

    return {
      all: all.length,
      critical: all.filter((g) => g.urgency === 'Critical').length,
      unassigned: all.filter((g) => g.assignedOfficerId === null && g.status !== 'Resolved').length,
      resolved: all.filter((g) => g.status === 'Resolved').length,
      mine,
    };
  });

  constructor() {
    this.route.queryParamMap.subscribe((params) => {
      const q = params.get('q');
      const urgency = params.get('urgency') as UrgencyLevel | null;
      const ward = params.get('ward');
      if (q !== null) this.searchQuery.set(q);
      if (urgency && this.urgencies.includes(urgency)) {
        this.selectedUrgency.set(urgency);
      }
      if (ward && WARDS.includes(ward)) {
        this.selectedWard.set(ward);
      }
    });
  }

  officerName(officerId: string | null, cachedName: string | null): string {
    return cachedName ?? this.grievanceService.getOfficerById(officerId)?.name ?? 'Unassigned';
  }

  async updateStatus(id: string, status: GrievanceStatus): Promise<void> {
    this.actionError.set(null);
    try {
      await this.grievanceService.updateGrievanceStatus(id, status);
    } catch (err: any) {
      this.actionError.set(err?.error?.detail ?? 'Sign in as Officer or Admin to update status.');
    }
  }

  clearFilters(): void {
    this.searchQuery.set('');
    this.selectedCategory.set('All');
    this.selectedStatus.set('All');
    this.selectedUrgency.set('All');
    this.selectedSentiment.set('All');
    this.selectedWard.set('All');
    this.quickTab.set('all');
  }

  exportCsv(): void {
    const rows = this.filteredGrievances();
    const header = [
      'ID',
      'Title',
      'Category',
      'Ward',
      'Urgency',
      'PriorityScore',
      'Sentiment',
      'SentimentScore',
      'Status',
      'AssignedOfficer',
    ];
    const escape = (v: string | number) => `"${String(v).replace(/"/g, '""')}"`;
    const lines = [
      header.join(','),
      ...rows.map((r) =>
        [
          r.id,
          r.title,
          r.category,
          r.ward,
          r.urgency,
          r.priorityScore,
          r.sentiment,
          r.sentimentScore,
          r.status,
          this.officerName(r.assignedOfficerId, r.assignedOfficerName),
        ]
          .map(escape)
          .join(',')
      ),
    ];

    const blob = new Blob([lines.join('\n')], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'civicpulse-grievances.csv';
    link.click();
    URL.revokeObjectURL(url);
  }
}
