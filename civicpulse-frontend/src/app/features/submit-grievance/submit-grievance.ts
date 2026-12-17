import { CommonModule } from '@angular/common';
import { Component, computed, effect, inject, signal } from '@angular/core';
import { FormBuilder, FormsModule, ReactiveFormsModule, Validators } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { CATEGORIES, WARDS } from '../../core/data/demo-data';
import {
  AiAnalysisResult,
  Grievance,
  GrievanceCategory,
} from '../../core/models/civicpulse.models';
import { AiNlpService } from '../../core/services/ai-nlp.service';
import { AuthService } from '../../core/services/auth.service';
import { GrievanceService } from '../../core/services/grievance.service';
import { GrievanceDetailModalComponent } from '../../shared/components/grievance-detail-modal/grievance-detail-modal';
import { SentimentPillComponent } from '../../shared/components/sentiment-pill/sentiment-pill';
import { StatusBadgeComponent } from '../../shared/components/status-badge/status-badge';
import { UrgencyBadgeComponent } from '../../shared/components/urgency-badge/urgency-badge';

interface SamplePreset {
  label: string;
  title: string;
  description: string;
  ward: string;
  location: string;
}

@Component({
  selector: 'app-submit-grievance',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    ReactiveFormsModule,
    RouterLink,
    UrgencyBadgeComponent,
    SentimentPillComponent,
    StatusBadgeComponent,
    GrievanceDetailModalComponent,
  ],
  templateUrl: './submit-grievance.html',
  styleUrl: './submit-grievance.css',
})
export class SubmitGrievanceComponent {
  private readonly fb = inject(FormBuilder);
  private readonly aiNlp = inject(AiNlpService);
  private readonly grievanceService = inject(GrievanceService);
  private readonly authService = inject(AuthService);

  readonly wards = WARDS;
  readonly categories = CATEGORIES;

  readonly submittedReceipt = signal<Grievance | null>(null);
  readonly submitting = signal(false);
  readonly submitError = signal<string | null>(null);
  readonly attachmentPreviewUrl = signal<string | null>(null);
  readonly remoteAnalysis = signal<AiAnalysisResult | null>(null);
  readonly selectedTrackId = signal<string | null>(null);
  readonly trackerSearch = signal<string>('');

  readonly formSnapshot = signal<{
    title: string;
    description: string;
    ward: string;
    category: GrievanceCategory | 'Auto-Detect';
  }>({
    title: '',
    description: '',
    ward: WARDS[4],
    category: 'Auto-Detect',
  });

  readonly form = this.fb.nonNullable.group({
    title: ['', [Validators.required, Validators.minLength(6)]],
    description: ['', [Validators.required, Validators.minLength(15)]],
    category: ['Auto-Detect' as GrievanceCategory | 'Auto-Detect', Validators.required],
    ward: [WARDS[4], Validators.required],
    location: ['', [Validators.required, Validators.minLength(3)]],
    citizenAlias: [this.authService.currentUser()?.full_name ?? 'Demo Citizen'],
    anonymous: [false],
    attachmentName: [''],
  });

  readonly samplePresets: SamplePreset[] = [
    {
      label: 'Water Contamination (Duplicate Test)',
      title: 'Muddy contaminated tap water in Katpadi 5th Cross',
      description:
        'Drinking water coming from municipal taps near Katpadi underpass has a foul smell and mud sediment since yesterday. Children reported stomach illness, immediate flushing needed!',
      ward: WARDS[4],
      location: '5th Cross Street, Katpadi Underpass',
    },
    {
      label: 'Broken Streetlight & Safety',
      title: 'Dark stretch with broken LED streetlights near bus stop',
      description:
        'Five LED streetlight poles have been dark for 6 days along the evening commuter road. Unsafe for students walking home.',
      ward: WARDS[6],
      location: 'Thorapadi College Bus Stop',
    },
    {
      label: 'Positive Feedback',
      title: 'Appreciation for timely waste pickup & extra bin request',
      description:
        'Thank you to the sanitation team for keeping 4th Main spotless and punctual this week. Requesting one additional dry-waste bin near the community park.',
      ward: WARDS[5],
      location: '4th Main Park Gate, Sathuvachari',
    },
  ];

  readonly livePreview = computed<AiAnalysisResult | null>(() => {
    const remote = this.remoteAnalysis();
    if (remote) return remote;
    const snap = this.formSnapshot();
    const hasContent = snap.title.trim().length > 3 || snap.description.trim().length > 5;
    if (!hasContent) return null;
    return this.aiNlp.analyzeText(snap.title, snap.description, snap.category);
  });

  readonly trackedGrievances = computed(() => {
    const user = this.authService.currentUser();
    const all = this.grievanceService.grievances();
    const q = this.trackerSearch().trim().toLowerCase();
    if (q) {
      return all.filter(
        (g) =>
          g.id.toLowerCase().includes(q) ||
          g.title.toLowerCase().includes(q) ||
          g.ward.toLowerCase().includes(q)
      );
    }
    if (user && user.role === 'Citizen') {
      const mine = all.filter((g) => g.submittedByUserId === user.id);
      if (mine.length > 0) return mine;
    }
    return all.slice(0, 6);
  });

  private debounceTimer: ReturnType<typeof setTimeout> | null = null;

  constructor() {
    effect(() => {
      const user = this.authService.currentUser();
      if (user?.full_name) {
        this.form.controls.citizenAlias.setValue(user.full_name, { emitEvent: false });
      }
    });

    this.form.valueChanges.subscribe((val) => {
      const snap = {
        title: val.title ?? '',
        description: val.description ?? '',
        ward: val.ward ?? WARDS[4],
        category: val.category ?? 'Auto-Detect',
      };
      this.formSnapshot.set(snap);
      this.remoteAnalysis.set(null);

      if (this.debounceTimer) clearTimeout(this.debounceTimer);
      if (snap.title.trim().length >= 5 && snap.description.trim().length >= 12) {
        this.debounceTimer = setTimeout(() => {
          void this.runBackendPreview(snap);
        }, 380);
      }
    });
  }

  private async runBackendPreview(snap: {
    title: string;
    description: string;
    ward: string;
    category: GrievanceCategory | 'Auto-Detect';
  }): Promise<void> {
    const res = await this.aiNlp.analyzeRemote(
      snap.title,
      snap.description,
      snap.ward,
      snap.category
    );
    this.remoteAnalysis.set(res);
  }

  applyPreset(preset: SamplePreset): void {
    this.submittedReceipt.set(null);
    this.submitError.set(null);
    this.form.patchValue({
      title: preset.title,
      description: preset.description,
      ward: preset.ward,
      location: preset.location,
      category: 'Auto-Detect',
      citizenAlias: this.authService.currentUser()?.full_name ?? 'Demo Citizen',
      anonymous: false,
    });
  }

  onFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;
    if (file.size > 2 * 1024 * 1024) {
      this.submitError.set('Please choose an image smaller than 2 MB.');
      return;
    }
    this.submitError.set(null);
    this.form.patchValue({ attachmentName: file.name });
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === 'string') {
        this.attachmentPreviewUrl.set(reader.result);
      }
    };
    reader.readAsDataURL(file);
  }

  async submit(): Promise<void> {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    this.submitting.set(true);
    this.submitError.set(null);
    try {
      const v = this.form.getRawValue();
      const created = await this.grievanceService.submitGrievance({
        title: v.title,
        description: v.description,
        category: v.category,
        ward: v.ward,
        location: v.location,
        citizenAlias: v.citizenAlias || 'Demo Citizen',
        anonymous: v.anonymous,
        attachmentName: v.attachmentName || undefined,
        attachmentDataUrl: this.attachmentPreviewUrl() || undefined,
      });

      this.submittedReceipt.set(created);
      this.attachmentPreviewUrl.set(null);
      this.remoteAnalysis.set(null);
      this.form.reset({
        title: '',
        description: '',
        category: 'Auto-Detect',
        ward: WARDS[4],
        location: '',
        citizenAlias: this.authService.currentUser()?.full_name ?? 'Demo Citizen',
        anonymous: false,
        attachmentName: '',
      });
    } catch (err: any) {
      this.submitError.set(err?.error?.detail ?? 'Submission failed. Please check your inputs.');
    } finally {
      this.submitting.set(false);
    }
  }

  resetReceipt(): void {
    this.submittedReceipt.set(null);
  }
}
