import { CommonModule } from '@angular/common';
import { Component, computed, effect, inject, input, output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Grievance, GrievanceStatus } from '../../../core/models/civicpulse.models';
import { AuthService } from '../../../core/services/auth.service';
import { GrievanceService } from '../../../core/services/grievance.service';
import { SentimentPillComponent } from '../sentiment-pill/sentiment-pill';
import { StatusBadgeComponent } from '../status-badge/status-badge';
import { UrgencyBadgeComponent } from '../urgency-badge/urgency-badge';

@Component({
  selector: 'app-grievance-detail-modal',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    UrgencyBadgeComponent,
    StatusBadgeComponent,
    SentimentPillComponent,
  ],
  templateUrl: './grievance-detail-modal.html',
  styleUrl: './grievance-detail-modal.css',
})
export class GrievanceDetailModalComponent {
  private readonly grievanceService = inject(GrievanceService);
  private readonly authService = inject(AuthService);

  readonly grievanceId = input<string | null>(null);
  readonly closed = output<void>();

  readonly officers = this.grievanceService.officers;
  readonly isAdmin = this.authService.isAdmin;
  readonly canUpdateStatus = this.authService.canUpdateStatus;
  readonly isAuthenticated = this.authService.isAuthenticated;

  readonly detailRecord = signal<Grievance | null>(null);
  readonly resolutionNote = signal('');
  readonly selectedStatus = signal<GrievanceStatus>('Submitted');
  readonly selectedOfficerId = signal<string>('');
  readonly actionBusy = signal(false);
  readonly actionFeedback = signal<string | null>(null);

  readonly statuses: GrievanceStatus[] = [
    'Submitted',
    'Under Review',
    'Assigned',
    'In Progress',
    'Resolved',
    'Rejected',
  ];

  readonly grievance = computed<Grievance | null>(() => {
    const detailed = this.detailRecord();
    const id = this.grievanceId();
    if (!id) return null;
    if (detailed && detailed.id === id) return detailed;
    return this.grievanceService.grievances().find((g) => g.id === id) ?? null;
  });

  readonly assignedOfficer = computed(() => {
    const g = this.grievance();
    if (!g || !g.assignedOfficerId) return null;
    return this.grievanceService.getOfficerById(g.assignedOfficerId) ?? null;
  });

  constructor() {
    effect(() => {
      const id = this.grievanceId();
      this.actionFeedback.set(null);
      this.resolutionNote.set('');
      if (!id) {
        this.detailRecord.set(null);
        return;
      }
      const local = this.grievanceService.grievances().find((g) => g.id === id) ?? null;
      if (local) {
        this.selectedStatus.set(local.status);
        this.selectedOfficerId.set(local.assignedOfficerId ?? '');
      }
      void this.loadFullDetail(id);
    });
  }

  private async loadFullDetail(id: string): Promise<void> {
    const fetched = await this.grievanceService.fetchGrievanceDetail(id);
    if (fetched && this.grievanceId() === id) {
      this.detailRecord.set(fetched);
      this.selectedStatus.set(fetched.status);
      this.selectedOfficerId.set(fetched.assignedOfficerId ?? '');
    }
  }

  async saveStatusUpdate(escalateToggle?: boolean): Promise<void> {
    const g = this.grievance();
    if (!g) return;
    this.actionBusy.set(true);
    this.actionFeedback.set(null);
    try {
      await this.grievanceService.updateGrievanceStatus(
        g.id,
        this.selectedStatus(),
        this.resolutionNote().trim() || undefined,
        escalateToggle
      );
      this.resolutionNote.set('');
      await this.loadFullDetail(g.id);
      this.actionFeedback.set('Status and audit trail updated.');
    } catch (err: any) {
      this.actionFeedback.set(err?.error?.detail ?? 'Failed to update status.');
    } finally {
      this.actionBusy.set(false);
    }
  }

  async saveOfficerAssignment(): Promise<void> {
    const g = this.grievance();
    if (!g) return;
    this.actionBusy.set(true);
    this.actionFeedback.set(null);
    try {
      await this.grievanceService.assignOfficer(
        g.id,
        this.selectedOfficerId() || null,
        'Assigned from Grievance Inspector'
      );
      await this.loadFullDetail(g.id);
      this.actionFeedback.set('Officer assignment updated.');
    } catch (err: any) {
      this.actionFeedback.set(err?.error?.detail ?? 'Only Administrators can assign officers.');
    } finally {
      this.actionBusy.set(false);
    }
  }

  async upvote(): Promise<void> {
    const g = this.grievance();
    if (!g) return;
    await this.grievanceService.upvoteGrievance(g.id);
    await this.loadFullDetail(g.id);
  }

  close(): void {
    this.closed.emit();
  }
}
