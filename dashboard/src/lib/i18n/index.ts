/**
 * Locale state + translation entry point — PLAN-M0-01 "language".
 *
 * ES-EC is the default locale (SR-01); EN is full parity. Kichwa is
 * glossary-only: selecting it keeps the UI in ES-EC (`lang="es-EC"` per SR-09)
 * and surfaces the glossary status line — untranslated strings are never
 * mixed into the UI (VOYANT-DESIGN-07 §8.3).
 */

import { catalog, en, esEC, type Locale, type MessageKey } from './catalog';
import { formatIcu, type MessageValue } from './icu';

export type UiLocale = Locale | 'kichwa';

const STORAGE_KEY = 'voyant_locale';
const DEFAULT_LOCALE: UiLocale = 'es-EC';

type LocaleListener = (locale: UiLocale) => void;

const listeners = new Set<LocaleListener>();

/** External canonical (es-EC) string tables adopted into this engine. */
const externalTables: Array<Record<string, string>> = [];

/**
 * Adopt an external key→es-EC-copy table (A1's `shell-strings.ts` pattern:
 * Spanish-canonical copy keyed by English keys) into the ONE locale engine —
 * lookups, ICU `{token}` interpolation and locale switching all resolve here.
 * Adopted tables are es-EC-only until a translation pass adds parity keys.
 */
export function registerStringTable(table: Record<string, string>): void {
    externalTables.push(table);
}

function lookupExternal(key: string): string | undefined {
    for (const table of externalTables) {
        const hit = table[key];
        if (hit !== undefined) return hit;
    }
    return undefined;
}

function readStored(): UiLocale {
    const stored = localStorage.getItem(STORAGE_KEY);
    return stored === 'en' || stored === 'kichwa' ? stored : DEFAULT_LOCALE;
}

let current: UiLocale = readStored();

/** The UI locale the user selected (may be `kichwa`). */
export function getLocale(): UiLocale {
    return current;
}

/**
 * The catalog locale actually rendered: `kichwa` falls back to ES-EC until a
 * community-reviewed glossary pass exists.
 */
export function effectiveLocale(): Locale {
    return current === 'en' ? 'en' : 'es-EC';
}

/** `lang` attribute for rendered content (SR-09). */
export function effectiveLang(): string {
    return effectiveLocale();
}

export function onLocaleChange(listener: LocaleListener): () => void {
    listeners.add(listener);
    return () => listeners.delete(listener);
}

export function setLocale(locale: UiLocale): void {
    if (locale !== 'es-EC' && locale !== 'en' && locale !== 'kichwa') return;
    current = locale;
    localStorage.setItem(STORAGE_KEY, locale);
    document.documentElement.lang = effectiveLang();
    for (const listener of listeners) listener(locale);
}

/**
 * Translate one catalog key with ICU formatting (SR-02). The English key
 * names are stable ids; ES-EC is the source copy. Keys outside the shipped
 * catalog resolve through adopted string tables (see `registerStringTable`).
 */
export function t(key: MessageKey | (string & {}), params?: Record<string, MessageValue>): string {
    const locale = effectiveLocale();
    const table = catalog[locale] as Record<string, string>;
    const message = table[key] ?? esEC[key as MessageKey] ?? en[key as MessageKey] ?? lookupExternal(key) ?? key;
    return formatIcu(message, params, locale);
}

// Apply the stored locale's language attribute at boot (SR-09).
document.documentElement.lang = effectiveLang();
