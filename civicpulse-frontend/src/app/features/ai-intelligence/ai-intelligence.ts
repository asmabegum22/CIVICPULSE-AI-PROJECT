import { CommonModule } from '@angular/common';
import { Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { CATEGORIES, WARDS } from '../../core/data/demo-data';
import { AiAnalysisResult, UrgencyLevel } from '../../core/models/civicpulse.models';
import { AiNlpService } from '../../core/services/ai-nlp.service';
import { GrievanceService } from '../../core/services/grievance.service';
import { SentimentPillComponent } from '../../shared/components/sentiment-pill/sentiment-pill';
import { UrgencyBadgeComponent } from '../../shared/components/urgency-badge/urgency-badge';

@Component({
  selector: 'app-ai-intelligence',
  standalone: true,
  imports: [CommonModule, FormsModule, UrgencyBadgeComponent, SentimentPillComponent],
  templateUrl: './ai-intelligence.html',
  styleUrl: './ai-intelligence.css',
})
export class AiIntelligenceComponent {
  private readonly grievanceService = inject(GrievanceService);
  private readonly aiNlp = inject(AiNlpService);

  readonly wards = WARDS;
  readonly sandboxWard = signal(WARDS[4]);
  readonly sandboxText = signal(
    'Muddy foul-smelling drinking water from municipal taps near Katpadi underpass for 3 days. Children reporting stomach illness, immediate flushing needed!'
  );
  readonly remoteSandboxResult = signal<AiAnalysisResult | null>(null);
  readonly analyzing = signal(false);

  readonly sandboxSamples = [
    {
      label: 'Katpadi Water (Duplicate Test)',
      ward: WARDS[4],
      text: 'Muddy foul-smelling drinking water from municipal taps near Katpadi underpass for 3 days. Children reporting stomach illness, immediate flushing needed!',
    },
    {
      label: 'Safety Emergency',
      ward: WARDS[3],
      text: 'Live electrical wire is sparking on the school gate pole after rain. Children walk here in 1 hour, immediate emergency shutdown needed!',
    },
    {
      label: 'Positive Civic Note',
      ward: WARDS[5],
      text: 'Thank you for keeping 4th Main spotless and punctual this week. Requesting one extra dry-waste bin near the community park.',
    },
  ];

  readonly sandboxResult = computed<AiAnalysisResult>(
    () =>
      this.remoteSandboxResult() ??
      this.aiNlp.analyzeText('Live Sandbox Input', this.sandboxText(), 'Auto-Detect')
  );

  readonly sentimentByCategory = computed(() => {
    const all = this.grievanceService.grievances();
    return CATEGORIES.map((cat) => {
      const list = all.filter((g) => g.category === cat);
      const total = list.length || 1;
      const disNeg = list.filter(
        (g) => g.sentiment === 'Distressed' || g.sentiment === 'Negative'
      ).length;
      const neu = list.filter((g) => g.sentiment === 'Neutral').length;
      const pos = list.filter((g) => g.sentiment === 'Positive').length;
      const avgScore = list.length
        ? Number((list.reduce((a, b) => a + b.sentimentScore, 0) / list.length).toFixed(2))
        : 0;
      return {
        category: cat,
        count: list.length,
        negPct: Math.round((disNeg / total) * 100),
        neuPct: Math.round((neu / total) * 100),
        posPct: Math.round((pos / total) * 100),
        avgScore,
      };
    });
  });

  readonly urgencyTiers = computed(() => {
    const all = this.grievanceService.grievances();
    const total = all.length || 1;
    const levels: { level: UrgencyLevel; range: string; sla: string }[] = [
      { level: 'Critical', range: 'Score 82 - 100', sla: '4h SLA' },
      { level: 'High', range: 'Score 65 - 81', sla: '12h SLA' },
      { level: 'Medium', range: 'Score 42 - 64', sla: '24h SLA' },
      { level: 'Low', range: 'Score 0 - 41', sla: '72h SLA' },
    ];
    return levels.map((tier) => {
      const items = all.filter((g) => g.urgency === tier.level);
      return {
        ...tier,
        count: items.length,
        pct: Math.round((items.length / total) * 100),
      };
    });
  });

  readonly topKeywords = computed(() => {
    const freq = new Map<string, { count: number; prioritySum: number }>();
    for (const g of this.grievanceService.grievances()) {
      for (const kw of g.keywords) {
        const prev = freq.get(kw) ?? { count: 0, prioritySum: 0 };
        freq.set(kw, {
          count: prev.count + 1,
          prioritySum: prev.prioritySum + g.priorityScore,
        });
      }
    }
    return Array.from(freq.entries())
      .map(([keyword, stats]) => ({
        keyword,
        count: stats.count,
        avgPriority: Math.round(stats.prioritySum / stats.count),
      }))
      .sort((a, b) => b.avgPriority - a.avgPriority)
      .slice(0, 14);
  });

  readonly dailySentimentSvgPoints = computed(() => {
    const trends = this.grievanceService.dailyTrends();
    const width = 460;
    const height = 140;
    const padX = 24;
    const padY = 18;
    const stepX = (width - padX * 2) / Math.max(1, trends.length - 1);

    return trends
      .map((pt, i) => {
        const x = padX + i * stepX;
        const norm = (1 - pt.avgSentiment) / 2;
        const y = padY + norm * (height - padY * 2);
        return `${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(' ');
  });

  readonly dailyTrends = this.grievanceService.dailyTrends;
  readonly avgPriorityScore = this.grievanceService.avgPriorityScore;
  readonly avgSentimentScore = this.grievanceService.avgSentimentScore;

  constructor() {
    void this.runBackendAnalyze();
  }

  selectSample(sample: { text: string; ward: string }): void {
    this.sandboxText.set(sample.text);
    this.sandboxWard.set(sample.ward);
    void this.runBackendAnalyze();
  }

  async runBackendAnalyze(): Promise<void> {
    if (this.sandboxText().trim().length < 5) return;
    this.analyzing.set(true);
    try {
      const res = await this.aiNlp.analyzeRemote(
        'Sandbox Grievance Analysis',
        this.sandboxText(),
        this.sandboxWard(),
        'Auto-Detect'
      );
      this.remoteSandboxResult.set(res);
    } finally {
      this.analyzing.set(false);
    }
  }
}
