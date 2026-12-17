import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { CATEGORY_DEPARTMENT_MAP } from '../data/demo-data';
import {
  AiAnalysisResult,
  DuplicateCandidate,
  ExplainabilitySignal,
  GrievanceCategory,
  SentimentType,
  UrgencyLevel,
} from '../models/civicpulse.models';

interface BackendAiResponse {
  predicted_category: GrievanceCategory;
  category_confidence: number;
  sentiment: SentimentType;
  sentiment_score: number;
  emotion_tone: string;
  urgency: UrgencyLevel;
  priority_score: number;
  keywords: string[];
  explainability_signals: ExplainabilitySignal[];
  action_recommendations: string[];
  recommended_department: string;
  estimated_sla_hours: number;
  reasoning: string;
  potential_duplicates: DuplicateCandidate[];
  model_version: string;
}

const CATEGORY_RULES: { category: GrievanceCategory; keywords: string[] }[] = [
  { category: 'Water Supply', keywords: ['water', 'tap', 'pipeline', 'drinking', 'contaminated', 'muddy', 'tanker', 'valve'] },
  { category: 'Roads', keywords: ['road', 'pothole', 'cave-in', 'footpath', 'traffic', 'bus', 'zebra', 'accident'] },
  { category: 'Electricity', keywords: ['electric', 'power', 'wire', 'cable', 'sparking', 'transformer', 'outage', '11kv'] },
  { category: 'Sanitation', keywords: ['garbage', 'waste', 'bin', 'compactor', 'dump', 'stink', 'dengue', 'mosquito'] },
  { category: 'Drainage', keywords: ['drain', 'drainage', 'sewage', 'flood', 'manhole', 'overflow', 'culvert'] },
  { category: 'Public Safety', keywords: ['safety', 'unsafe', 'cctv', 'illegal', 'encroachment', 'patrol', 'crime'] },
  { category: 'Streetlights', keywords: ['streetlight', 'streetlights', 'street light', 'led', 'flickering', 'dark stretch'] },
  { category: 'Other', keywords: ['park', 'bench', 'certificate', 'permit', 'civic'] },
];

const CRITICAL_TRIGGERS = ['electrocution', 'sparking', 'live cable', 'contamination', 'contaminated', 'illness', 'dengue', 'school', 'accident', 'immediate'];
const HIGH_TRIGGERS = ['overflowing', 'sewage', 'pothole', 'cave-in', 'unsafe', 'flood', 'blocked', 'elderly'];

@Injectable({
  providedIn: 'root',
})
export class AiNlpService {
  private readonly http = inject(HttpClient);
  private readonly apiBaseUrl = 'http://https://civicpulse-ai-project.onrender.com/api/v1';

  async analyzeRemote(
    title: string,
    description: string,
    ward: string,
    category: GrievanceCategory | 'Auto-Detect'
  ): Promise<AiAnalysisResult> {
    try {
      const res = await firstValueFrom(
        this.http.post<BackendAiResponse>(`${this.apiBaseUrl}/ai/analyze`, {
          title,
          description,
          ward,
          category,
        })
      );
      return {
        predictedCategory: res.predicted_category,
        categoryConfidence: res.category_confidence,
        sentiment: res.sentiment,
        sentimentScore: res.sentiment_score,
        emotionTone: res.emotion_tone,
        urgency: res.urgency,
        priorityScore: res.priority_score,
        keywords: res.keywords,
        explainabilitySignals: res.explainability_signals,
        actionRecommendations: res.action_recommendations,
        recommendedDepartment: res.recommended_department,
        estimatedSlaHours: res.estimated_sla_hours,
        reasoning: res.reasoning,
        potentialDuplicates: res.potential_duplicates,
        modelVersion: res.model_version,
      };
    } catch {
      return this.analyzeText(title, description, category);
    }
  }

  analyzeText(
    title: string,
    description: string,
    explicitCategory?: GrievanceCategory | 'Auto-Detect'
  ): AiAnalysisResult {
    const combined = `${title} ${description}`.trim();
    const lower = combined.toLowerCase();

    let bestCategory: GrievanceCategory = 'Other';
    let bestScore = 0;
    const matchedKeywords: string[] = [];

    for (const rule of CATEGORY_RULES) {
      let score = 0;
      for (const kw of rule.keywords) {
        if (lower.includes(kw)) {
          score += kw.includes(' ') ? 2 : 1;
          if (!matchedKeywords.includes(kw)) matchedKeywords.push(kw);
        }
      }
      if (score > bestScore) {
        bestScore = score;
        bestCategory = rule.category;
      }
    }

    const predictedCategory =
      explicitCategory && explicitCategory !== 'Auto-Detect' ? explicitCategory : bestCategory;
    const categoryConfidence =
      explicitCategory && explicitCategory !== 'Auto-Detect'
        ? 99
        : Math.min(97, Math.max(70, 74 + bestScore * 6));

    const critHits = CRITICAL_TRIGGERS.filter((t) => lower.includes(t));
    const highHits = HIGH_TRIGGERS.filter((t) => lower.includes(t));

    const posWords = ['thank', 'thanks', 'appreciate', 'clean', 'punctual', 'great', 'spotless'];
    const negWords = ['foul', 'muddy', 'sparking', 'risk', 'danger', 'broken', 'overflowing', 'unsafe', 'illness', 'contaminated'];
    const posCount = posWords.filter((w) => lower.includes(w)).length;
    const negCount = negWords.filter((w) => lower.includes(w)).length;

    const rawSentiment = Number(
      Math.max(-0.96, Math.min(0.92, posCount * 0.25 - negCount * 0.24)).toFixed(2)
    );

    let sentiment: SentimentType = 'Neutral';
    let emotionTone = 'Informational / Neutral';
    if (rawSentiment <= -0.68) {
      sentiment = 'Distressed';
      emotionTone = 'Alarmed & Distressed';
    } else if (rawSentiment <= -0.22) {
      sentiment = 'Negative';
      emotionTone = 'Frustrated & Concerned';
    } else if (rawSentiment >= 0.25) {
      sentiment = 'Positive';
      emotionTone = 'Appreciative & Constructive';
    }

    const priorityScore = Math.max(
      14,
      Math.min(99, 34 + critHits.length * 16 + highHits.length * 8 + Math.round(Math.max(0, -rawSentiment) * 20))
    );

    let urgency: UrgencyLevel = 'Low';
    let sla = 72;
    if (priorityScore >= 82 || critHits.length >= 2) {
      urgency = 'Critical';
      sla = 4;
    } else if (priorityScore >= 65) {
      urgency = 'High';
      sla = 12;
    } else if (priorityScore >= 42) {
      urgency = 'Medium';
      sla = 24;
    }

    const dept = CATEGORY_DEPARTMENT_MAP[predictedCategory];
    return {
      predictedCategory,
      categoryConfidence,
      sentiment,
      sentimentScore: rawSentiment,
      emotionTone,
      urgency,
      priorityScore,
      keywords: matchedKeywords.slice(0, 6),
      explainabilitySignals: [
        {
          factor: 'Category Classification',
          contribution: `${predictedCategory} (${categoryConfidence}%)`,
          evidence: matchedKeywords.slice(0, 3).join(', ') || 'General civic pattern',
          weight: bestScore,
        },
        {
          factor: 'Safety & Health Risk',
          contribution: `+${critHits.length * 16} priority pts`,
          evidence: critHits.join(', ') || 'No immediate life-safety trigger',
          weight: critHits.length * 16,
        },
        {
          factor: 'Sentiment Intensity',
          contribution: `${sentiment} (${rawSentiment})`,
          evidence: `${negCount} negative / ${posCount} positive signals`,
          weight: Math.round(Math.abs(rawSentiment) * 20),
        },
      ],
      actionRecommendations: [
        `Route to ${dept} with ${sla}h SLA target.`,
        'Verify location landmarks and notify assigned ward inspector.',
      ],
      recommendedDepartment: dept,
      estimatedSlaHours: sla,
      reasoning: `Local fallback baseline classified as ${predictedCategory} (${urgency}, P${priorityScore}).`,
      potentialDuplicates: [],
      modelVersion: 'CivicPulse-NLP-Baseline-v1 (Local Offline Preview)',
    };
  }
}
