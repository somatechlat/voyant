/**
 * Session identity — read-only access to the real session facts the shell
 * chrome renders (tenant id, user, roles).
 *
 * Sources are the session stores the login flow already writes
 * (`localStorage.voyant_user` = the `/v1/auth/login` `user` payload, whose
 * shape is `UserInfo` in `apps/core/auth_api.py`) and, as fallback, the JWT
 * payload claims of `localStorage.voyant_token` (unverified decode — the same
 * read the backend performs in `_decode_token_info`; never used for trust,
 * only for display). Anything absent renders `unavailable` — never a default.
 */

export interface SessionIdentity {
    userId: string | null;
    username: string | null;
    tenantId: string | null;
    roles: string[];
}

function decodeJwtPayload(token: string): Record<string, unknown> | null {
    const parts = token.split('.');
    if (parts.length < 2 || !parts[1]) return null;
    try {
        const b64 = parts[1].replace(/-/g, '+').replace(/_/g, '/');
        const json = decodeURIComponent(
            atob(b64).split('').map(c => `%${c.charCodeAt(0).toString(16).padStart(2, '0')}`).join(''),
        );
        const payload = JSON.parse(json);
        return payload && typeof payload === 'object' ? payload as Record<string, unknown> : null;
    } catch {
        return null;
    }
}

function str(v: unknown): string | null {
    return typeof v === 'string' && v.length > 0 ? v : null;
}

/** Read the current session identity (real values only; nulls mean unknown). */
export function getSessionIdentity(): SessionIdentity {
    let userId: string | null = null;
    let username: string | null = null;
    let tenantId: string | null = null;
    let roles: string[] = [];

    try {
        const raw = localStorage.getItem('voyant_user');
        if (raw) {
            const user = JSON.parse(raw) as Record<string, unknown>;
            userId = str(user.user_id) ?? str(user.sub);
            username = str(user.username) ?? str(user.preferred_username) ?? str(user.email);
            tenantId = str(user.tenant_id);
            if (Array.isArray(user.roles)) {
                roles = user.roles.filter((r): r is string => typeof r === 'string');
            }
        }
    } catch { /* fall through to the token claims */ }

    if (!tenantId || !userId) {
        const token = localStorage.getItem('voyant_token');
        if (token) {
            const payload = decodeJwtPayload(token);
            if (payload) {
                tenantId = tenantId ?? str(payload.tenant_id);
                userId = userId ?? str(payload.sub);
                username = username ?? str(payload.preferred_username) ?? str(payload.email);
                if (roles.length === 0) {
                    const realmAccess = payload.realm_access;
                    if (realmAccess && typeof realmAccess === 'object') {
                        const r = (realmAccess as Record<string, unknown>).roles;
                        if (Array.isArray(r)) {
                            roles = r.filter((x): x is string => typeof x === 'string');
                        }
                    }
                }
            }
        }
    }

    return { userId, username, tenantId, roles };
}
