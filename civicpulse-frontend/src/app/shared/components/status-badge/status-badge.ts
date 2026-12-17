import { Component, input } from '@angular/core';
import { GrievanceStatus } from '../../../core/models/civicpulse.models';

@Component({
  selector: 'app-status-badge',
  standalone: true,
  template: `
    <span class="status-badge" [attr.data-status]="status()">
      {{ status() }}
    </span>
  `,
  styles: `
    .status-badge {
      display: inline-flex;
      align-items: center;
      padding: 3px 10px;
      border-radius: 6px;
      font-size: 0.74rem;
      font-weight: 600;
      border: 1px solid transparent;
      white-space: nowrap;
    }
    .status-badge[data-status='Submitted'] {
      background: #f1f5f9;
      color: #475569;
      border-color: #cbd5e1;
    }
    .status-badge[data-status='Under Review'] {
      background: var(--cp-teal-50);
      color: var(--cp-teal-700);
      border-color: var(--cp-teal-100);
    }
    .status-badge[data-status='Assigned'] {
      background: var(--cp-info-bg);
      color: var(--cp-info);
      border-color: var(--cp-info-border);
    }
    .status-badge[data-status='In Progress'] {
      background: var(--cp-navy-50);
      color: var(--cp-navy-800);
      border-color: var(--cp-navy-100);
    }
    .status-badge[data-status='Resolved'] {
      background: var(--cp-success-bg);
      color: var(--cp-success);
      border-color: var(--cp-success-border);
    }
    .status-badge[data-status='Rejected'] {
      background: var(--cp-critical-bg);
      color: var(--cp-critical);
      border-color: var(--cp-critical-border);
    }
  `,
})
export class StatusBadgeComponent {
  readonly status = input.required<GrievanceStatus>();
}
