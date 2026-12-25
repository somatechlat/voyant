/**
 * Session, tenant binding and theme store — PLAN-M0-01 (login → theme) and
 * PLAN-M0-03 (tenant binding).
 *
 * Owns: token + principal state (legacy storage keys preserved —
 * `voyant_token`, `voyant_refresh_token`, `voyant_user`), the JWT ↔
 * `X-Tenant-ID` binding truth consumed by <voyant-tenant-chip> and the api
 * client, the hard-denial state of record rendered by <voyant-denial-card>
 * (AC-00-002), and the theme preference applied as `data-theme`
 * (AC-00-008 — themes resolve only named tokens).
 *
 * Honesty: the JWT payload is decoded WITHOUT signature verification and is
 * used ONLY to display the binding truth in the chrome. The server adjudicates
 * every request (`apps/core/security/tenant_binding.py`) — the console never
 * re-derives or improves a server verdict; a mismatch is rendered as the
 * server's 403 with its verbatim reason and request id.
 */

export type Theme = 'light' | 'dark';

export type BindingStatus = 'bound' | 'mismatch' | 'anonymous';

export interface Principal {
    user_id: string;
    email: string;
    username: string;
    tenant_id: string;
    realm: string;
    roles: string[];
    permissions: string[];
}

/** Hard-denial state (state matrix `denied (403/401)` — screens/00 §5).
 *  `unavailable` (status 0) is its sibling: a failed fetch must render this
 *  state, never a silent empty list (AC-13-002 / AC-13-005). */
export interface Denial {
    status: 403 | 401 | 0;
    /** `tenant-binding` = JWT ↔ X-Tenant-ID mismatch class; `permission` = role lacks grant; `unavailable` = fetch failure. */
    kind: 'tenant-binding' | 'permission' | 'unavailable';
    /** Server reason, verbatim (SR-08 — never translated or reworded). */
    reason: string;
    /** Request id (`X-Request-ID`) — mono, copyable (error grammar §5). */
    requestId: string;
    tenant: string | null;
    method: string;
    path: string;
    /** Original request body — needed for the explicit human retry. */
    body?: unknown;
    at: number;
}

export class AuthError extends Error {
    constructor(
        public status: number,
        detail: string,
        public unavailable = false,
    ) {
        super(detail);
    }
}

const TOKEN_KEY = 'voyant_token';
const REFRESH_KEY = 'voyant_refresh_token';
const USER_KEY = 'voyant_user';
const TENANT_KEY = 'voyant_tenant';
const THEME_KEY = 'voyant_theme';

const API_BASE = (import.meta.env.VITE_API_URL as string) || '/v1';

// ── tokens & principal (storage shape unchanged) ───────────────────────────

export function getToken(): string | null {
    return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string): void {
    localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken(): void {
    localStorage.removeItem(TOKEN_KEY);
}

export function isAuthenticated(): boolean {
    return !!getToken();
}

export function getPrincipal(): Principal | null {
    const raw = localStorage.getItem(USER_KEY);
    if (!raw) return null;
    try {
        return JSON.parse(raw) as Principal;
    } catch {
        return null;
    }
}

function storeSession(data: {
    access_token: string;
    refresh_token?: string;
    user?: Principal;
}): void {
    setToken(data.access_token);
    if (data.user) localStorage.setItem(USER_KEY, JSON.stringify(data.user));
    if (data.refresh_token) localStorage.setItem(REFRESH_KEY, data.refresh_token);
    if (data.user?.tenant_id) setBoundTenant(data.user.tenant_id);
}

/** Human login — `POST /auth/login` (RFP-S13-001; response shape verbatim). */
export async function login(username: string, password: string): Promise<Principal> {
    let res: Response;
    try {
        res = await fetch(`${API_BASE}/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password }),
        });
    } catch {
        throw new AuthError(0, 'Authentication service unavailable', true);
    }
    if (!res.ok) {
        const data = (await res.json().catch(() => ({}))) as { detail?: string; message?: string };
        throw new AuthError(res.status, data.detail || data.message || 'Authentication service unavailable');
    }
    const data = (await res.json()) as {
        access_token: string;
        refresh_token?: string;
        user?: Principal;
    };
    storeSession(data);
    notifyBinding();
    return data.user ?? (getPrincipal() as Principal);
}

/** Refresh the access token — `POST /auth/refresh` (false when not possible). */
export async function refreshSession(): Promise<boolean> {
    const refreshToken = localStorage.getItem(REFRESH_KEY);
    if (!refreshToken) return false;
    try {
        const res = await fetch(`${API_BASE}/auth/refresh`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ refresh_token: refreshToken }),
        });
        if (!res.ok) return false;
        const data = (await res.json()) as { access_token: string; refresh_token?: string };
        setToken(data.access_token);
        if (data.refresh_token) localStorage.setItem(REFRESH_KEY, data.refresh_token);
        return true;
    } catch {
        return false;
    }
}

/** Refresh principal truth — `GET /auth/me` (the only user read today). */
export async function refreshPrincipal(): Promise<Principal | null> {
    const token = getToken();
    if (!token) return null;
    const res = await fetch(`${API_BASE}/auth/me`, { headers: { Authorization: `Bearer ${token}` } }).catch(() => null);
    if (!res || !res.ok) return null;
    const user = (await res.json()) as Principal;
    localStorage.setItem(USER_KEY, JSON.stringify(user));
    notifyBinding();
    return user;
}

export function logout(): void {
    clearToken();
    localStorage.removeItem(REFRESH_KEY);
    localStorage.removeItem(USER_KEY);
    activeDenial = null;
    notifyBinding();
    notifyDenial();
}

// ── JWT ↔ X-Tenant-ID binding truth (PLAN-M0-03) ───────────────────────────

/** Unverified JWT payload claims — display only (see module doc). */
function jwtClaims(): Record<string, unknown> | null {
    const token = getToken();
    if (!token) return null;
    const parts = token.split('.');
    if (parts.length < 2) return null;
    try {
        const payload = (parts[1] ?? '').replace(/-/g, '+').replace(/_/g, '/');
        return JSON.parse(atob(payload)) as Record<string, unknown>;
    } catch {
        return null;
    }
}

/** Raw `tenant_id` claim (null when absent). Display only. */
export function getJwtTenant(): string | null {
    const claim = jwtClaims()?.tenant_id;
    return typeof claim === 'string' && claim ? claim : null;
}

/**
 * Named refusal state for a missing tenant (VOY-ARCH-LAW-00 — honesty
 * vocabulary, the `dataops-api.ts` `unavailable` constant pattern): a missing
 * tenant is NEVER invented as `default` (or any other value) — it resolves to
 * this refusal token and the server refuses unbound requests with a named
 * reason (`X-Tenant-ID` seam, ARCH §7.2).
 */
export const TENANT_UNAVAILABLE = 'unavailable';

/**
 * The tenant the server resolves for this token: the `tenant_id` claim, or
 * the named refusal `TENANT_UNAVAILABLE` when the claim is absent (never a
 * fabricated `default` — VOY-ARCH-LAW-00). Surfaces honestly in the binding
 * chip / denial state; a session with no tenant claim never binds a tenant
 * (requests go without `X-Tenant-ID` and the server refuses, named reason).
 */
export function resolveTokenTenant(): string {
    return getJwtTenant() ?? TENANT_UNAVAILABLE;
}

export function getBoundTenant(): string | null {
    return localStorage.getItem(TENANT_KEY);
}

/**
 * Bind the `X-Tenant-ID` identity sent with every data-plane request. A
 * disagreement with the token's tenant is surfaced by the server as 403 —
 * the binding chip and the hard-denial card render that truth.
 */
export function setBoundTenant(tenant: string | null): void {
    if (tenant) {
        localStorage.setItem(TENANT_KEY, tenant);
    } else {
        localStorage.removeItem(TENANT_KEY);
    }
    notifyBinding();
    if (activeDenial?.kind === 'tenant-binding' && getBindingStatus() !== 'mismatch') {
        activeDenial = null;
        notifyDenial();
    }
}

export function getBindingStatus(): BindingStatus {
    if (!isAuthenticated()) return 'anonymous';
    const bound = getBoundTenant();
    if (!bound) return 'bound';
    // Fail-closed (VOY-ARCH-LAW-00): a token without a `tenant_id` claim
    // resolves to the named refusal `TENANT_UNAVAILABLE`, so a stored binding
    // can never be "verified" against an absent claim — it renders `mismatch`
    // (the server adjudicates and refuses, named reason) rather than a green
    // agreement nothing backs.
    return bound === resolveTokenTenant() ? 'bound' : 'mismatch';
}

type BindingListener = (status: BindingStatus) => void;
const bindingListeners = new Set<BindingListener>();

export function onBindingChange(listener: BindingListener): () => void {
    bindingListeners.add(listener);
    return () => bindingListeners.delete(listener);
}

function notifyBinding(): void {
    const status = getBindingStatus();
    for (const listener of bindingListeners) listener(status);
}

// ── hard-denial state (AC-00-002) ──────────────────────────────────────────

let activeDenial: Denial | null = null;

type DenialListener = (denial: Denial | null) => void;
const denialListeners = new Set<DenialListener>();

export function getActiveDenial(): Denial | null {
    return activeDenial;
}

export function onDenialChange(listener: DenialListener): () => void {
    denialListeners.add(listener);
    return () => denialListeners.delete(listener);
}

/** Record a server denial exactly as received (reason verbatim, SR-08). */
export function reportDenial(denial: Denial): void {
    activeDenial = denial;
    notifyDenial();
}

export function clearDenial(): void {
    if (!activeDenial) return;
    activeDenial = null;
    notifyDenial();
}

function notifyDenial(): void {
    for (const listener of denialListeners) listener(activeDenial);
}

// ── theme preference (PLAN-M0-01 · AC-00-008) ───────────────────────────────

type ThemeListener = (theme: Theme) => void;
const themeListeners = new Set<ThemeListener>();

function readTheme(): Theme {
    return localStorage.getItem(THEME_KEY) === 'dark' ? 'dark' : 'light';
}

let theme: Theme = readTheme();

export function getTheme(): Theme {
    return theme;
}

export function onThemeChange(listener: ThemeListener): () => void {
    themeListeners.add(listener);
    return () => themeListeners.delete(listener);
}

/**
 * Apply the theme token set (`:root` light / `[data-theme="dark"]` in
 * `styles/generated/tokens.css`) and persist the preference.
 */
export function setTheme(next: Theme): void {
    theme = next;
    localStorage.setItem(THEME_KEY, next);
    applyTheme();
    for (const listener of themeListeners) listener(next);
}

export function toggleTheme(): void {
    setTheme(theme === 'dark' ? 'light' : 'dark');
}

function applyTheme(): void {
    document.documentElement.dataset.theme = theme;
}

// Apply the persisted theme at boot (login → theme order, PLAN-M0-01).
applyTheme();

// Seed the bound tenant from the session when the store first loads, so the
// X-Tenant-ID header is bound without any shell chrome present. Only a
// GENUINE tenant is ever bound (VOY-ARCH-LAW-00): a session with no tenant
// claim stays unbound (requests carry no X-Tenant-ID and the server refuses
// with a named reason) — never a fabricated `default` binding.
if (isAuthenticated() && !getBoundTenant()) {
    const principal = getPrincipal();
    setBoundTenant(principal?.tenant_id || getJwtTenant());
}
