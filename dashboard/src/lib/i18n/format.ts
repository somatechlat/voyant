/**
 * Locale-bound formatting + id presentation — SR-05/SR-10 and §4 of
 * VOYANT-DESIGN-07.
 *
 * Every formatter takes an explicit locale (SR-10: `toLocaleString()` without
 * an explicit locale is a defect). Ecuador is dollarized: currency renders as
 * USD through the locale's currency pattern. Timestamps carry their zone:
 * audit/receipt evidence renders UTC with an explicit `Z`, business-local
 * times use `America/Guayaquil` and say so.
 */

import type { Locale } from './catalog';

export const BUSINESS_TIME_ZONE = 'America/Guayaquil';

export type DateInput = string | number | Date;

function toDate(value: DateInput): Date {
    return value instanceof Date ? value : new Date(value);
}

export function formatNumber(value: number, locale: Locale, options?: Intl.NumberFormatOptions): string {
    return new Intl.NumberFormat(locale, options).format(value);
}

export function formatCurrencyUsd(value: number, locale: Locale): string {
    return new Intl.NumberFormat(locale, { style: 'currency', currency: 'USD' }).format(value);
}

export function formatPercent(value: number, locale: Locale): string {
    return new Intl.NumberFormat(locale, { style: 'percent' }).format(value);
}

export function formatDate(value: DateInput, locale: Locale, style: 'short' | 'medium' | 'long' | 'full' = 'short'): string {
    return new Intl.DateTimeFormat(locale, { dateStyle: style }).format(toDate(value));
}

export function formatDateTime(value: DateInput, locale: Locale, style: 'short' | 'medium' | 'long' | 'full' = 'short'): string {
    return new Intl.DateTimeFormat(locale, { dateStyle: style, timeStyle: 'short' }).format(toDate(value));
}

/** Audit/receipt evidence: UTC, explicit `Z`, mono-rendered by the caller (§4). */
export function formatUtcTimestamp(value: DateInput): string {
    return toDate(value).toISOString();
}

/** Business-local clock (`America/Guayaquil`) — pair with the zone label (§4). */
export function formatBusinessTime(value: DateInput, locale: Locale): string {
    return new Intl.DateTimeFormat(locale, {
        hour: '2-digit',
        minute: '2-digit',
        timeZone: BUSINESS_TIME_ZONE,
    }).format(toDate(value));
}

/** Business-local date + clock (`America/Guayaquil`) — pair with the zone label. */
export function formatBusinessDateTime(value: DateInput, locale: Locale): string {
    return new Intl.DateTimeFormat(locale, {
        dateStyle: 'medium',
        timeStyle: 'short',
        timeZone: BUSINESS_TIME_ZONE,
    }).format(toDate(value));
}

/**
 * Relative age ("hace 2 h" / "2 h ago") — permitted ONLY alongside the
 * absolute value (§4), see `ageTitle`.
 */
export function formatRelativeAge(value: DateInput, locale: Locale, now: Date = new Date()): string {
    const deltaMs = toDate(value).getTime() - now.getTime();
    const units: Array<[Intl.RelativeTimeFormatUnit, number]> = [
        ['year', 365 * 24 * 3600_000],
        ['month', 30 * 24 * 3600_000],
        ['day', 24 * 3600_000],
        ['hour', 3600_000],
        ['minute', 60_000],
    ];
    for (const [unit, ms] of units) {
        if (Math.abs(deltaMs) >= ms) {
            return new Intl.RelativeTimeFormat(locale, { numeric: 'auto' }).format(Math.round(deltaMs / ms), unit);
        }
    }
    return new Intl.RelativeTimeFormat(locale, { numeric: 'auto' }).format(0, 'second');
}

/** Absolute value for `title`/tooltip next to any relative age (§4). */
export function ageTitle(value: DateInput, locale: Locale): string {
    return `${formatBusinessDateTime(value, locale)} · ${BUSINESS_TIME_ZONE}`;
}

/**
 * Middle truncation for ids/URNs (SR-05 · §4 ids): never a plain tail cut —
 * both ends stay readable and the caller must expose the full value in
 * `title` + `aria-label` (see `idChip`).
 */
export function truncateMiddle(value: string, maxLength = 24): string {
    if (maxLength < 5) return value.slice(0, maxLength);
    if (value.length <= maxLength) return value;
    const keep = maxLength - 1;
    const head = Math.ceil(keep / 2);
    const tail = keep - head;
    return `${value.slice(0, head)}\u2026${value.slice(value.length - tail)}`;
}

/** Clipboard copy — resolves false on refusal (the caller shows shell.copy_failed). */
export async function copyText(value: string): Promise<boolean> {
    try {
        await navigator.clipboard.writeText(value);
        return true;
    } catch {
        return false;
    }
}
