import { CommonModule } from '@angular/common';
import { Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { WARDS } from '../../core/data/demo-data';
import { OfficerStatus } from '../../core/models/civicpulse.models';
import { AuthService } from '../../core/services/auth.service';
import { GrievanceService } from '../../core/services/grievance.service';
import { GrievanceDetailModalComponent } from '../../shared/components/grievance-detail-modal/grievance-detail-modal';
import { StatCardComponent } from '../../shared/components/stat-card/stat-card';
import { UrgencyBadgeComponent } from '../../shared/components/urgency-badge/urgency-badge';

@Component({
  selector: 'app-officer-management',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    StatCardComponent,
    UrgencyBadgeComponent,
    GrievanceDetailModalComponent,
  ],
  templateUrl: './officer-management.html',
  styleUrl: './officer-management.css',
})
export class OfficerManagementComponent {
  private readonly grievanceService = inject(GrievanceService);
  private readonly authService = inject(AuthService);

  readonly isAdmin = this.authService.isAdmin;
  readonly canUpdateStatus = this.authService.canUpdateStatus;

  readonly searchQuery = signal('');
  readonly departmentFilter = signal('All');
  readonly statusFilter = signal<OfficerStatus | 'All'>('All');
  readonly selectedGrievanceId = signal<string | null>(null);
  readonly quickAssignSelections = signal<Record<string, string>>({});
  readonly adminFeedback = signal<string | null>(null);

  // Admin Add Officer form state
  readonly showAddOfficer = signal(false);
  readonly newOffName = signal('');
  readonly newOffDesignation = signal('Ward Inspector');
  readonly newOffDepartment = signal('Municipal Water Works');
  readonly newOffWard = signal(WARDS[0]);
  readonly newOffEmail = signal('');
  readonly newOffPhone = signal('+91 90000 10999');

  // Admin Add Category form state
  readonly showAddCategory = signal(false);
  readonly newCatName = signal('');
  readonly newCatDept = signal('');
  readonly newCatSla = signal(24);

  readonly officerStatuses: OfficerStatus[] = ['Active', 'Field Duty', 'Overloaded', 'Off Duty'];
  readonly wards = WARDS;
  readonly categoriesList = this.grievanceService.categoriesList;

  readonly departments = computed(() =>
    Array.from(new Set(this.grievanceService.officers().map((o) => o.department)))
  );

  readonly filteredOfficers = computed(() => {
    const q = this.searchQuery().trim().toLowerCase();
    const dept = this.departmentFilter();
    const st = this.statusFilter();

    return this.grievanceService.officers().filter((o) => {
      if (dept !== 'All' && o.department !== dept) return false;
      if (st !== 'All' && o.status !== st) return false;
      if (q) {
        const hay = `${o.name} ${o.designation} ${o.department} ${o.wardCoverage.join(' ')}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  });

  readonly unassignedQueue = computed(() =>
    this.grievanceService
      .grievances()
      .filter((g) => g.assignedOfficerId === null && g.status !== 'Resolved' && g.status !== 'Rejected')
      .sort((a, b) => b.priorityScore - a.priorityScore)
  );

  readonly avgSlaPct = computed(() => {
    const list = this.grievanceService.officers();
    if (!list.length) return 0;
    return Math.round(list.reduce((a, b) => a + b.slaCompliancePct, 0) / list.length);
  });

  readonly overloadedCount = computed(
    () => this.grievanceService.officers().filter((o) => o.status === 'Overloaded').length
  );

  readonly allOfficers = this.grievanceService.officers;

  async updateOfficerStatus(officerId: string, status: OfficerStatus): Promise<void> {
    this.adminFeedback.set(null);
    try {
      await this.grievanceService.updateOfficerStatus(officerId, status);
    } catch (err: any) {
      this.adminFeedback.set(err?.error?.detail ?? 'Sign in as Officer or Admin to update officer status.');
    }
  }

  getRecommendedOfficerId(department: string): string {
    const match = this.allOfficers().find(
      (o) => o.department === department && o.activeCases < o.maxCapacity
    );
    return match?.id ?? this.allOfficers()[0]?.id ?? '';
  }

  selectedOfficerFor(grievanceId: string, department: string): string {
    const map = this.quickAssignSelections();
    return map[grievanceId] ?? this.getRecommendedOfficerId(department);
  }

  setQuickAssign(grievanceId: string, officerId: string): void {
    this.quickAssignSelections.update((prev) => ({ ...prev, [grievanceId]: officerId }));
  }

  async dispatchGrievance(grievanceId: string, department: string): Promise<void> {
    this.adminFeedback.set(null);
    const officerId = this.selectedOfficerFor(grievanceId, department);
    if (!officerId) return;
    try {
      await this.grievanceService.assignOfficer(grievanceId, officerId, 'Dispatched via Officer Console');
      this.adminFeedback.set(`Dispatched ${grievanceId} cleanly.`);
    } catch (err: any) {
      this.adminFeedback.set(err?.error?.detail ?? 'Administrator sign-in required to assign grievances.');
    }
  }

  async addOfficer(): Promise<void> {
    this.adminFeedback.set(null);
    try {
      await this.grievanceService.createOfficer({
        name: this.newOffName(),
        designation: this.newOffDesignation(),
        department: this.newOffDepartment(),
        ward_coverage: [this.newOffWard()],
        email: this.newOffEmail(),
        phone: this.newOffPhone(),
        max_capacity: 8,
      });
      this.newOffName.set('');
      this.newOffEmail.set('');
      this.showAddOfficer.set(false);
      this.adminFeedback.set('New officer added to municipal roster.');
    } catch (err: any) {
      this.adminFeedback.set(err?.error?.detail ?? 'Failed to add officer.');
    }
  }

  async addCategory(): Promise<void> {
    this.adminFeedback.set(null);
    try {
      await this.grievanceService.createCategory({
        name: this.newCatName(),
        department: this.newCatDept(),
        default_sla_hours: this.newCatSla(),
        description: 'Added via Admin Console',
      });
      this.newCatName.set('');
      this.newCatDept.set('');
      this.showAddCategory.set(false);
      this.adminFeedback.set('Category added.');
    } catch (err: any) {
      this.adminFeedback.set(err?.error?.detail ?? 'Failed to add category.');
    }
  }

  async deleteCategory(categoryId: string, name: string): Promise<void> {
    this.adminFeedback.set(null);
    try {
      await this.grievanceService.deleteCategory(categoryId);
      this.adminFeedback.set(`Deleted category '${name}'.`);
    } catch (err: any) {
      this.adminFeedback.set(err?.error?.detail ?? 'Failed to delete category.');
    }
  }

  async resetDemo(): Promise<void> {
    this.adminFeedback.set(null);
    try {
      await this.grievanceService.resetDemoData();
      this.adminFeedback.set('Demo database reset to clean initial snapshot.');
    } catch (err: any) {
      this.adminFeedback.set(err?.error?.detail ?? 'Administrator sign-in required to reset demo data.');
    }
  }

  workloadPct(active: number, max: number): number {
    if (!max) return 0;
    return Math.min(100, Math.round((active / max) * 100));
  }
}
