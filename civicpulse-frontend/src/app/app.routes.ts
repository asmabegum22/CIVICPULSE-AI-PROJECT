import { Routes } from '@angular/router';
import { ShellComponent } from './layout/shell/shell';

export const routes: Routes = [
  {
    path: '',
    component: ShellComponent,
    children: [
      { path: '', pathMatch: 'full', redirectTo: 'dashboard' },
      {
        path: 'dashboard',
        loadComponent: () =>
          import('./features/dashboard/dashboard').then((m) => m.DashboardComponent),
      },
      {
        path: 'submit',
        loadComponent: () =>
          import('./features/submit-grievance/submit-grievance').then(
            (m) => m.SubmitGrievanceComponent
          ),
      },
      {
        path: 'grievances',
        loadComponent: () =>
          import('./features/grievance-management/grievance-management').then(
            (m) => m.GrievanceManagementComponent
          ),
      },
      {
        path: 'ai-intelligence',
        loadComponent: () =>
          import('./features/ai-intelligence/ai-intelligence').then(
            (m) => m.AiIntelligenceComponent
          ),
      },
      {
        path: 'analytics',
        loadComponent: () =>
          import('./features/community-analytics/community-analytics').then(
            (m) => m.CommunityAnalyticsComponent
          ),
      },
      {
        path: 'officers',
        loadComponent: () =>
          import('./features/officer-management/officer-management').then(
            (m) => m.OfficerManagementComponent
          ),
      },
    ],
  },
  { path: '**', redirectTo: 'dashboard' },
];
