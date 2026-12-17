import { Component, input } from '@angular/core';

@Component({
  selector: 'app-stat-card',
  standalone: true,
  templateUrl: './stat-card.html',
  styleUrl: './stat-card.css',
})
export class StatCardComponent {
  readonly label = input.required<string>();
  readonly value = input.required<string | number>();
  readonly subtitle = input<string>('');
  readonly trend = input<string>('');
  readonly trendTone = input<'positive' | 'negative' | 'neutral'>('neutral');
  readonly accent = input<'navy' | 'teal' | 'critical' | 'amber'>('navy');
  readonly icon = input<'inbox' | 'alert' | 'check' | 'spark'>('inbox');
}
