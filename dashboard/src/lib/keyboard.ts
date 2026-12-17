/**
 * Voyant Keyboard Shortcuts — Global keyboard shortcut system.
 *
 * Registers global shortcuts and displays a help overlay (? key).
 * All shortcuts are documented and user-discoverable.
 *
 * Keymap source of truth (annex `docs/design/screens/00-shell-navigation.md` §6):
 * the `?` overlay lists exactly ONE active map — the registry in this file —
 * never two maps at once. The forward curated IA rebind of ⌘1…⌘5 is `spec-only ·
 * gap` until M-2; the shipped bindings below stay authoritative until then.
 *
 * Shell chords (⌘K · ⌘⇧A · ⌘⇧F · ⌘⇧P · `g`-sequences) bind here per the annex
 * spec-only extension register and dispatch `voyant:*` DOM events — the same
 * contract class as `voyant:escape` — so this module stays free of UI imports.
 * ID binding (lead adjudication 2026-12-16): ⌘K + ⌘⇧F → F-00-04/AC-00-004
 * (palette + freeze launcher → typed `FREEZE <tenant-id>`); ⌘⇧A / ⌘⇧P /
 * `g`-sequences → F-00-05/AC-00-005 (keymap behavior).
 */

import { emitShellNav, emitPaletteCommand } from '../components/shell/shell-telemetry';
import { FREEZE_COMMAND_ID } from '../components/palette/palette-commands';

export interface Shortcut {
    key: string;
    modifiers?: ('meta' | 'ctrl' | 'shift' | 'alt')[];
    description: string;
    action: () => void;
    category?: string;
}

export interface SequenceShortcut {
    prefix: string;
    key: string;
    description: string;
    action: () => void;
    category?: string;
}

const _shortcuts: Shortcut[] = [];
const _sequences: SequenceShortcut[] = [];
let _helpVisible = false;
let _helpToggle: (() => void) | null = null;

/** How long a sequence prefix (`g`) waits for its second key. */
const SEQUENCE_TIMEOUT_MS = 1200;
let _pendingSequencePrefix: string | null = null;
let _sequenceTimer: number | undefined;

function _clearSequencePrefix() {
    _pendingSequencePrefix = null;
    if (_sequenceTimer !== undefined) {
        window.clearTimeout(_sequenceTimer);
        _sequenceTimer = undefined;
    }
}

/** Register a keyboard shortcut. */
export function registerShortcut(shortcut: Shortcut) {
    _shortcuts.push(shortcut);
}

/** Register a vim-style sequence chord (e.g. `g` then `m`). */
export function registerSequence(sequence: SequenceShortcut) {
    _sequences.push(sequence);
}

/** Get all registered shortcuts (for help overlay). */
export function getShortcuts(): Shortcut[] {
    return [..._shortcuts];
}

/** Get all registered sequence chords (for help overlay). */
export function getSequences(): SequenceShortcut[] {
    return [..._sequences];
}

/** Wire the `?` help overlay toggle (the shell owns the overlay rendering). */
export function setHelpToggle(toggle: (() => void) | null) {
    _helpToggle = toggle;
}

/** Whether the `?` help overlay is currently visible. */
export function isHelpVisible(): boolean {
    return _helpVisible;
}

/** Update the help-overlay visibility flag reported by the shell. */
export function setHelpVisible(visible: boolean) {
    _helpVisible = visible;
}

/**
 * Initialize the global keyboard handler. Call once at app init.
 */
export function initKeyboard() {
    document.addEventListener('keydown', (e: KeyboardEvent) => {
        // Don't fire shortcuts when typing in inputs
        const target = e.target as HTMLElement;
        if (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.isContentEditable) {
            // Only allow Escape in inputs
            if (e.key !== 'Escape') {
                return;
            }
        }

        // Sequence chords (`g`-sequences): input-safe, modifier-free prefixes.
        if (_pendingSequencePrefix !== null) {
            const prefix = _pendingSequencePrefix;
            _clearSequencePrefix();
            const seq = _sequences.find(s => s.prefix === prefix && s.key.toLowerCase() === e.key.toLowerCase());
            if (seq) {
                e.preventDefault();
                seq.action();
                return;
            }
            // Unmatched second key falls through so plain shortcuts still match.
        }
        if (!e.metaKey && !e.ctrlKey && !e.altKey && _sequences.some(s => s.prefix === e.key)) {
            _pendingSequencePrefix = e.key;
            _sequenceTimer = window.setTimeout(_clearSequencePrefix, SEQUENCE_TIMEOUT_MS);
            return;
        }

        for (const shortcut of _shortcuts) {
            const mods = shortcut.modifiers || [];
            const metaMatch = mods.includes('meta') ? e.metaKey : !e.metaKey;
            const ctrlMatch = mods.includes('ctrl') ? e.ctrlKey : !e.ctrlKey;
            const shiftMatch = mods.includes('shift')
                ? e.shiftKey
                // Symbol keys (e.g. `?`) inherently require Shift on most
                // layouts — Shift must not disqualify them. Every other key
                // keeps the exact Shift-state match it always had.
                : (shortcut.key.length === 1 && !/[a-z0-9]/i.test(shortcut.key)) || !e.shiftKey;
            const altMatch = mods.includes('alt') ? e.altKey : !e.altKey;
            // Chords register the base key (⌘⇧A = `key: 'a'` + shift) while
            // `e.key` reports the shifted character ('A') — single letters
            // therefore match case-insensitively; all other keys match exact.
            const keyMatch = shortcut.key.length === 1 && /[a-z]/i.test(shortcut.key)
                ? e.key.toLowerCase() === shortcut.key.toLowerCase()
                : e.key === shortcut.key;

            if (keyMatch && metaMatch && ctrlMatch && shiftMatch && altMatch) {
                e.preventDefault();
                shortcut.action();
                return;
            }
        }
    });
}

/**
 * Default shortcuts for the Voyant dashboard — the one active keymap.
 * Copy is Spanish-canonical (annex SR-01); chord glyphs are never translated.
 */
export function registerDefaultShortcuts() {
    registerShortcut({
        key: '?',
        description: 'Mostrar atajos de teclado',
        category: 'Help',
        action: () => {
            _helpToggle?.();
        },
    });

    registerShortcut({
        key: 'Escape',
        description: 'Cerrar modal / panel',
        category: 'Navigation',
        action: () => {
            // Dispatched to close any open modal/panel
            document.dispatchEvent(new CustomEvent('voyant:escape'));
        },
    });

    registerShortcut({
        key: '1',
        modifiers: ['meta'],
        description: 'Ir al panel (Dashboard) — /admin',
        category: 'Navigation',
        action: () => { emitShellNav('/admin', window.location.pathname); window.location.href = '/admin'; },
    });

    registerShortcut({
        key: '2',
        modifiers: ['meta'],
        description: 'Ir a Ontología — /admin/ontology',
        category: 'Navigation',
        action: () => { emitShellNav('/admin/ontology', window.location.pathname); window.location.href = '/admin/ontology'; },
    });

    registerShortcut({
        key: '3',
        modifiers: ['meta'],
        description: 'Ir a la consola SQL — /admin/sql',
        category: 'Navigation',
        action: () => { emitShellNav('/admin/sql', window.location.pathname); window.location.href = '/admin/sql'; },
    });

    registerShortcut({
        key: '4',
        modifiers: ['meta'],
        description: 'Ir al Scraper — /admin/scraper',
        category: 'Navigation',
        action: () => { emitShellNav('/admin/scraper', window.location.pathname); window.location.href = '/admin/scraper'; },
    });

    registerShortcut({
        key: '5',
        modifiers: ['meta'],
        description: 'Ir a Agentes — /admin/agents',
        category: 'Navigation',
        action: () => { emitShellNav('/admin/agents', window.location.pathname); window.location.href = '/admin/agents'; },
    });

    // ── Shell chords (annex §6 spec-only extensions, bound to the events the
    //    shell listens to — lead binding: ⌘K/⌘⇧F → AC-00-004, ⌘⇧A/⌘⇧P/g → AC-00-005)

    registerShortcut({
        key: 'k',
        modifiers: ['meta'],
        description: 'Paleta de comandos (Navegar · Objetos · Comandos)',
        category: 'Shell',
        action: () => {
            document.dispatchEvent(new CustomEvent('voyant:palette-open', { detail: { trigger: 'kbd' } }));
        },
    });

    registerShortcut({
        key: 'a',
        modifiers: ['meta', 'shift'],
        description: 'Enfocar el compositor del agente',
        category: 'Shell',
        action: () => {
            document.dispatchEvent(new CustomEvent('voyant:agent-focus'));
        },
    });

    registerShortcut({
        key: 'f',
        modifiers: ['meta', 'shift'],
        description: 'Congelar todos los agentes — lanzador del comando único (pantalla 01 · O-01) → confirmación escrita FREEZE <tenant-id>',
        category: 'Shell',
        action: () => {
            // ⌘⇧F runs the ONE freeze command id (O-01: every freeze affordance
            // is a launcher of that id) — a §13 `palette_command` action.
            emitPaletteCommand(FREEZE_COMMAND_ID);
            document.dispatchEvent(new CustomEvent('voyant:freeze-launch'));
        },
    });

    let _streamsPaused = false;
    registerShortcut({
        key: 'p',
        modifiers: ['meta', 'shift'],
        description: 'Pausar / reanudar flujos en vivo del lienzo (contrato voyant:pause-streams · consumidores = pantalla 10 · spec-only · gap)',
        category: 'Shell',
        action: () => {
            _streamsPaused = !_streamsPaused;
            document.dispatchEvent(new CustomEvent('voyant:pause-streams', { detail: { paused: _streamsPaused } }));
        },
    });

    registerSequence({
        prefix: 'g',
        key: 'm',
        description: 'Ir al panel operativo — /admin (Mission Control · pantalla 01 = spec-only · gap)',
        category: 'Navigation',
        action: () => { emitShellNav('/admin', window.location.pathname); window.location.href = '/admin'; },
    });

    registerSequence({
        prefix: 'g',
        key: 'j',
        description: 'Ir a Trabajos — /admin/jobs',
        category: 'Navigation',
        action: () => { emitShellNav('/admin/jobs', window.location.pathname); window.location.href = '/admin/jobs'; },
    });

    registerSequence({
        prefix: 'g',
        key: 'a',
        description: 'Ir a Aprobaciones — /admin/approvals',
        category: 'Navigation',
        action: () => { emitShellNav('/admin/approvals', window.location.pathname); window.location.href = '/admin/approvals'; },
    });
}
