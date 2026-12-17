import { Component, computed, input } from '@angular/core';
import { SentimentType } from '../../../core/models/civicpulse.models';

@Component({
  selector: 'app-sentiment-pill',
  standalone: true,
  template: `
    <span class="sent-pill" [attr.data-sentiment]="sentiment()">
      <span class="sent-label">{{ sentiment() }}</span>
      @if (score() !== null) {
        <span class="sent-score">{{ formattedScore() }}</span>
      }
    </span>
  `,
  styles: `
    .sent-pill {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 3px 9px;
      border-radius: 999px;
      font-size: 0.74rem;
      font-weight: 600;
      border: 1px solid transparent;
      white-space: nowrap;
    }
    .sent-score {
      font-family: var(--cp-font-mono);
      font-size: 0.7rem;
      opacity: 0.85;
    }
    .sent-pill[data-sentiment='Distressed'] {
      background: #fef2f2;
      color: #b91c1c;
      border-color: #fecaca;
    }
    .sent-pill[data-sentiment='Negative'] {
      background: #fff7ed;
      color: #c2410c;
      border-color: #fed7aa;
    }
    .sent-pill[data-sentiment='Neutral'] {
      background: #f8fafc;
      color: #475569;
      border-color: #cbd5e1;
    }
    .sent-pill[data-sentiment='Positive'] {
      background: #f0fdf4;
      color: #15803d;
      border-color: #bbf7d0;
    }
  `,
})
export class SentimentPillComponent {
  readonly sentiment = input.required<SentimentType>();
  readonly score = input<number | null>(null);

  readonly formattedScore = computed(() => {
    const val = this.score();
    if (val === null) return '';
    return val > 0 ? `+${val.toFixed(2)}` : val.toFixed(2);
  });
}
