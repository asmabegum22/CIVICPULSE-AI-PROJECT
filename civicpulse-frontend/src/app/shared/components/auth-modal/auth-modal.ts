import { CommonModule } from '@angular/common';
import { Component, inject, input, output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { AuthService } from '../../../core/services/auth.service';
import { GrievanceService } from '../../../core/services/grievance.service';

@Component({
  selector: 'app-auth-modal',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './auth-modal.html',
  styleUrl: './auth-modal.css',
})
export class AuthModalComponent {
  private readonly authService = inject(AuthService);
  private readonly grievanceService = inject(GrievanceService);

  readonly open = input<boolean>(false);
  readonly closed = output<void>();
  readonly authenticated = output<void>();

  readonly backendOnline = this.grievanceService.backendOnline;

  readonly mode = signal<'login' | 'register'>('login');
  readonly fullName = signal('');
  readonly email = signal('');
  readonly password = signal('');
  readonly busy = signal(false);
  readonly errorMsg = signal<string | null>(null);

  readonly demoAccounts = [
    { label: 'Administrator', email: 'admin@civicpulse.demo' },
    { label: 'Water Officer', email: 'officer.water@civicpulse.demo' },
    { label: 'Citizen Demo', email: 'citizen@civicpulse.demo' },
  ];

  fillDemoEmail(demoEmail: string): void {
    this.mode.set('login');
    this.email.set(demoEmail);
    this.errorMsg.set(null);
  }

  async submit(): Promise<void> {
    this.busy.set(true);
    this.errorMsg.set(null);
    try {
      if (this.mode() === 'login') {
        await this.authService.login(this.email().trim(), this.password());
      } else {
        await this.authService.register(this.fullName().trim(), this.email().trim(), this.password());
      }
      this.password.set('');
      this.authenticated.emit();
      this.closed.emit();
    } catch (err: any) {
      if (err?.status === 0) {
        this.errorMsg.set(
          'Cannot reach the FastAPI backend at http://https://civicpulse-ai-project.onrender.com. Start the backend server and database first.'
        );
      } else {
        this.errorMsg.set(
          err?.error?.detail ?? 'Authentication failed. Check your email, password, and backend status.'
        );
      }
    } finally {
      this.busy.set(false);
    }
  }

  close(): void {
    this.errorMsg.set(null);
    this.closed.emit();
  }
}
