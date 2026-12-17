import { CommonModule } from '@angular/common';
import { Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import {
  NavigationEnd,
  Router,
  RouterLink,
  RouterLinkActive,
  RouterOutlet,
} from '@angular/router';
import { filter } from 'rxjs';
import { AuthService } from '../../core/services/auth.service';
import { GrievanceService } from '../../core/services/grievance.service';
import { AuthModalComponent } from '../../shared/components/auth-modal/auth-modal';
import { GrievanceDetailModalComponent } from '../../shared/components/grievance-detail-modal/grievance-detail-modal';
import { UrgencyBadgeComponent } from '../../shared/components/urgency-badge/urgency-badge';

interface NavItem {
  label: string;
  route: string;
  section: 'Operations' | 'Intelligence' | 'Governance';
  icon: 'dashboard' | 'submit' | 'list' | 'ai' | 'heatmap' | 'officers';
}

const ROUTE_TITLES: Record<string, string> = {
  '/dashboard': 'Executive Command Overview',
  '/submit': 'Citizen Grievance Submission',
  '/grievances': 'Grievance Management & Triage',
  '/ai-intelligence': 'AI Intelligence & Sentiment Hub',
  '/analytics': 'Community Issue Analytics & Heatmap',
  '/officers': 'Government Officer Console',
};

@Component({
  selector: 'app-shell',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    RouterOutlet,
    RouterLink,
    RouterLinkActive,
    UrgencyBadgeComponent,
    GrievanceDetailModalComponent,
    AuthModalComponent,
  ],
  templateUrl: './shell.html',
  styleUrl: './shell.css',
})
export class ShellComponent {
  private readonly router = inject(Router);
  private readonly grievanceService = inject(GrievanceService);
  private readonly authService = inject(AuthService);

  readonly sidebarCollapsed = signal(false);
  readonly mobileMenuOpen = signal(false);
  readonly alertsPopoverOpen = signal(false);
  readonly authModalOpen = signal(false);
  readonly selectedAlertGrievanceId = signal<string | null>(null);
  readonly quickSearch = signal('');
  readonly currentPath = signal('/dashboard');

  readonly openActionCount = this.grievanceService.openActionCount;
  readonly criticalAlerts = this.grievanceService.criticalAlerts;
  readonly backendOnline = this.grievanceService.backendOnline;
  readonly databaseMode = this.grievanceService.databaseMode;
  readonly loading = this.grievanceService.loading;

  readonly currentUser = this.authService.currentUser;
  readonly isAuthenticated = this.authService.isAuthenticated;

  readonly userInitials = computed(() => {
    const user = this.currentUser();
    if (!user) return 'GU';
    return user.full_name
      .split(' ')
      .filter((p) => p.length > 0 && !p.startsWith('('))
      .slice(0, 2)
      .map((p) => p[0].toUpperCase())
      .join('');
  });

  readonly pageTitle = computed(() => {
    const path = this.currentPath().split('?')[0];
    return ROUTE_TITLES[path] ?? 'CivicPulse AI Platform';
  });

  readonly navItems: NavItem[] = [
    { label: 'Dashboard Overview', route: '/dashboard', section: 'Operations', icon: 'dashboard' },
    { label: 'Submit Grievance', route: '/submit', section: 'Operations', icon: 'submit' },
    { label: 'Grievance Management', route: '/grievances', section: 'Operations', icon: 'list' },
    { label: 'AI Intelligence Hub', route: '/ai-intelligence', section: 'Intelligence', icon: 'ai' },
    { label: 'Community Heatmap', route: '/analytics', section: 'Intelligence', icon: 'heatmap' },
    { label: 'Officer Management', route: '/officers', section: 'Governance', icon: 'officers' },
  ];

  readonly sections: ('Operations' | 'Intelligence' | 'Governance')[] = [
    'Operations',
    'Intelligence',
    'Governance',
  ];

  constructor() {
    this.currentPath.set(this.router.url || '/dashboard');
    this.router.events
      .pipe(filter((e): e is NavigationEnd => e instanceof NavigationEnd))
      .subscribe((event) => {
        this.currentPath.set(event.urlAfterRedirects);
        this.mobileMenuOpen.set(false);
        this.alertsPopoverOpen.set(false);
      });
  }

  itemsForSection(section: 'Operations' | 'Intelligence' | 'Governance'): NavItem[] {
    return this.navItems.filter((item) => item.section === section);
  }

  toggleSidebar(): void {
    this.sidebarCollapsed.update((v) => !v);
  }

  toggleMobileMenu(): void {
    this.mobileMenuOpen.update((v) => !v);
  }

  toggleAlertsPopover(): void {
    this.alertsPopoverOpen.update((v) => !v);
  }

  openAlertDetail(id: string): void {
    this.alertsPopoverOpen.set(false);
    this.selectedAlertGrievanceId.set(id);
  }

  submitQuickSearch(): void {
    const query = this.quickSearch().trim();
    this.router.navigate(['/grievances'], {
      queryParams: query ? { q: query } : {},
    });
  }

  reconnectBackend(): void {
    void this.grievanceService.refreshAll();
  }

  logout(): void {
    this.authService.logout();
  }

  onAuthenticated(): void {
    void this.grievanceService.refreshAll();
  }
}
