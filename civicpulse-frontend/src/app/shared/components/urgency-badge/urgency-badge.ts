import { Component, input } from '@angular/core';
import { UrgencyLevel } from '../../../core/models/civicpulse.models';

@Component({
  selector: 'app-urgency-badge',
  standalone: true,
  template: `
    <span class="urg-badge" [attr.data-level]="urgency()">
      <span class="urg-dot"></span>
      <span>{{ urgency() }}</span>
      @if (priorityScore() !== null) {
        <span class="urg-score">P{{ priorityScore() }}</span>
      }
    </span>
  `,
  styles: `
    .urg-badge {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 3px 9px;
      border-radius: 999px;
      font-size: 0.74rem;
      font-weight: 700;
      border: 1px solid transparent;
      white-space: nowrap;
    }
    .urg-dot {
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background: currentColor;
    }
    .urg-score {
      font-family: var(--cp-font-mono);
      font-size: 0.7rem;
      opacity: 0.85;
      padding-left: 4px;
      border-left: 1px solid currentColor;
    }
    .urg-badge[data-level='Critical'] {
      background: var(--cp-critical-bg);
      color: var(--cp-critical);
      border-color: var(--cp-critical-border);
    }
    .urg-badge[data-level='High'] {
      background: var(--cp-high-bg);
      color: var(--cp-high);
      border-color: var(--cp-high-border);
    }
    .urg-badge[data-level='Medium'] {
      background: var(--cp-medium-bg);
      color: var(--cp-medium);
      border-color: var(--cp-medium-border);
    }
    .urg-badge[data-level='Low'] {
      background: var(--cp-low-bg);
      color: var(--cp-low);
      border-color: var(--cp-low-border);
    }
  `,
})
export class UrgencyBadgeComponent {
  readonly urgency = input.required<UrgencyLevel>();
  readonly priorityScore = input<number | null>(null);
}
