import { HttpClient } from '@angular/common/http';
import { computed, inject, Injectable, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { AuthUser, TokenResponse } from '../models/civicpulse.models';

const TOKEN_STORAGE_KEY = 'civicpulse_access_token';
const USER_STORAGE_KEY = 'civicpulse_user';

@Injectable({
  providedIn: 'root',
})
export class AuthService {
  private readonly http = inject(HttpClient);
  readonly apiBaseUrl = 'http://https://civicpulse-ai-project.onrender.com/api/v1';

  private readonly tokenSignal = signal<string | null>(
    typeof localStorage !== 'undefined' ? localStorage.getItem(TOKEN_STORAGE_KEY) : null
  );
  private readonly userSignal = signal<AuthUser | null>(this.loadStoredUser());

  readonly token = this.tokenSignal.asReadonly();
  readonly currentUser = this.userSignal.asReadonly();
  readonly isAuthenticated = computed(() => this.userSignal() !== null && this.tokenSignal() !== null);
  readonly role = computed(() => this.userSignal()?.role ?? null);
  readonly isAdmin = computed(() => this.role() === 'Administrator');
  readonly isOfficer = computed(() => this.role() === 'Municipal Officer');
  readonly isCitizen = computed(() => this.role() === 'Citizen');
  readonly canUpdateStatus = computed(
    () => this.role() === 'Administrator' || this.role() === 'Municipal Officer'
  );

  private loadStoredUser(): AuthUser | null {
    if (typeof localStorage === 'undefined') return null;
    const raw = localStorage.getItem(USER_STORAGE_KEY);
    if (!raw) return null;
    try {
      return JSON.parse(raw) as AuthUser;
    } catch {
      return null;
    }
  }

  async login(email: string, password: string): Promise<AuthUser> {
    const res = await firstValueFrom(
      this.http.post<TokenResponse>(`${this.apiBaseUrl}/auth/login`, { email, password })
    );
    this.setSession(res);
    return res.user;
  }

  async register(fullName: string, email: string, password: string): Promise<AuthUser> {
    const res = await firstValueFrom(
      this.http.post<TokenResponse>(`${this.apiBaseUrl}/auth/register`, {
        full_name: fullName,
        email,
        password,
      })
    );
    this.setSession(res);
    return res.user;
  }

  async refreshMe(): Promise<void> {
    if (!this.tokenSignal()) return;
    try {
      const user = await firstValueFrom(this.http.get<AuthUser>(`${this.apiBaseUrl}/auth/me`));
      this.userSignal.set(user);
      if (typeof localStorage !== 'undefined') {
        localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(user));
      }
    } catch {
      this.logout();
    }
  }

  logout(): void {
    this.tokenSignal.set(null);
    this.userSignal.set(null);
    if (typeof localStorage !== 'undefined') {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
      localStorage.removeItem(USER_STORAGE_KEY);
    }
  }

  private setSession(res: TokenResponse): void {
    this.tokenSignal.set(res.access_token);
    this.userSignal.set(res.user);
    if (typeof localStorage !== 'undefined') {
      localStorage.setItem(TOKEN_STORAGE_KEY, res.access_token);
      localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(res.user));
    }
  }
}
