import { LitElement, html, nothing, type TemplateResult } from 'lit';
import { customElement, state } from 'lit/decorators.js';
import { api } from '../../lib/api';
import { t } from '../shell/shell-strings';
import { emitPaletteCommand, emitPaletteOpen, emitShellDeniedFromError } from '../shell/shell-telemetry';
import {
    navigateCommands,
    shellCommands,
    filterCommands,
    type PaletteCommand,
} from './palette-commands';

interface SearchHit {
    id: string;
    score: number;
    metadata?: Record<string, unknown>;
}

type PaletteRow =
    | { kind: 'group'; label: string }
    | { kind: 'item'; command: PaletteCommand; group: string };

/**
 * Command palette (⌘K) — F-00-04 / AC-00-004.
 *
 * Groups: `Navegar` (every route registry entry = all 26 live routes),
 * `Objetos` (live `POST /v1/search/query` semantic hits — the annex table cites
 * GET; the real service is POST, noted in the UI) and `Comandos` (shell
 * commands + the ONE freeze launcher). Activation is always explicit: Enter or
 * click — never a single stroke for destructive commands (the freeze path
 * continues into the typed `FREEZE <tenant-id>` confirmation, never fires
 * here). Focus is trapped while open; Escape closes and restores focus.
 */
@customElement('command-palette')
export class CommandPalette extends LitElement {
    @state() private _open = false;
    @state() private _query = '';
    @state() private _active = 0;
    @state() private _hits: SearchHit[] = [];
    @state() private _hitsUnavailable = false;

    private _triggerEl: HTMLElement | null = null;
    private _debounce: number | undefined;

    createRenderRoot() { return this; }

    override connectedCallback() {
        super.connectedCallback();
        document.addEventListener('voyant:palette-open', this._onOpenEvent);
        document.addEventListener('voyant:escape', this._onEscape);
    }

    override disconnectedCallback() {
        document.removeEventListener('voyant:palette-open', this._onOpenEvent);
        document.removeEventListener('voyant:escape', this._onEscape);
        super.disconnectedCallback();
    }

    private _onOpenEvent = (e: Event) => {
        const trigger = (e as CustomEvent<{ trigger?: 'kbd' | 'click' }>).detail?.trigger ?? 'kbd';
        this.open(trigger);
    };

    private _onEscape = () => {
        if (this._open) this.close();
    };

    /** Open the palette (⌘K, topbar trigger or `voyant:palette-open`). */
    open(trigger: 'kbd' | 'click' = 'click') {
        emitPaletteOpen(trigger);
        this._triggerEl = document.activeElement instanceof HTMLElement ? document.activeElement : null;
        this._open = true;
        this._query = '';
        this._hits = [];
        this._hitsUnavailable = false;
        this._active = 0;
        this.updateComplete.then(() => {
            this.renderRoot.querySelector<HTMLInputElement>('.voyant-palette input')?.focus();
        });
    }

    /** Close the palette and restore the triggering focus. */
    close() {
        this._open = false;
        this._triggerEl?.focus();
        this._triggerEl = null;
    }

    private _dispatch(command: string, detail?: unknown) {
        this.dispatchEvent(new CustomEvent('voyant-shell-command', {
            detail: { command, ...(detail ? { detail } : {}) },
            bubbles: true,
            composed: true,
        }));
    }

    /** Semantic object search — real hits only; failures render `unavailable`. */
    private _searchObjects(query: string) {
        window.clearTimeout(this._debounce);
        const q = query.trim();
        if (q.length < 2) {
            this._hits = [];
            return;
        }
        this._debounce = window.setTimeout(async () => {
            try {
                const hits = await api.post<SearchHit[]>('/search/query', { query: q, limit: 5 });
                this._hits = Array.isArray(hits) ? hits : [];
                this._hitsUnavailable = false;
            } catch (err) {
                emitShellDeniedFromError(err);
                this._hits = [];
                this._hitsUnavailable = true;
            }
        }, 250);
    }

    private _rows(): PaletteRow[] {
        const q = this._query;
        const rows: PaletteRow[] = [];
        const navigate = filterCommands(navigateCommands(), q);
        if (navigate.length > 0) {
            rows.push({ kind: 'group', label: t('palette.group.navigate') });
            for (const command of navigate) rows.push({ kind: 'item', command, group: 'navigate' });
        }
        if (q.trim().length >= 2) {
            rows.push({ kind: 'group', label: t('palette.group.objects') });
            if (this._hitsUnavailable) {
                rows.push({
                    kind: 'item',
                    group: 'objects',
                    command: {
                        id: 'objects:unavailable',
                        label: t('palette.objects.unavailable'),
                        hint: t('palette.objects.note'),
                        info: true,
                        run: () => { /* informational row — nothing to run */ },
                    },
                });
            } else if (this._hits.length === 0) {
                rows.push({
                    kind: 'item',
                    group: 'objects',
                    command: {
                        id: 'objects:empty',
                        label: t('palette.empty'),
                        info: true,
                        run: () => { /* informational row — nothing to run */ },
                    },
                });
            } else {
                for (const hit of this._hits) {
                    const label = String(hit.metadata?.title ?? hit.metadata?.name ?? hit.id);
                    rows.push({
                        kind: 'item',
                        group: 'objects',
                        command: {
                            id: `object:${hit.id}`,
                            label,
                            hint: `${hit.id} · ${hit.score.toFixed(3)}`,
                            run: () => {
                                void navigator.clipboard?.writeText(hit.id);
                            },
                        },
                    });
                }
            }
        }
        const commands = filterCommands(shellCommands((cmd, detail) => this._dispatch(cmd, detail)), q);
        if (commands.length > 0) {
            rows.push({ kind: 'group', label: t('palette.group.commands') });
            for (const command of commands) rows.push({ kind: 'item', command, group: 'commands' });
        }
        return rows;
    }

    private _run(command: PaletteCommand) {
        // Every activated palette row is a §13 `voyant.shell.palette_command`
        // shell action (one audit request per run), except pure info rows.
        if (!command.info) emitPaletteCommand(command.id);
        command.run();
    }

    private _runActive() {
        const items = this._rows().filter((r): r is Extract<PaletteRow, { kind: 'item' }> => r.kind === 'item');
        const row = items[this._active];
        if (!row) return;
        this.close();
        this._run(row.command);
    }

    private _onKeydown(e: KeyboardEvent) {
        const items = this._rows().filter((r): r is Extract<PaletteRow, { kind: 'item' }> => r.kind === 'item');
        if (e.key === 'ArrowDown') {
            e.preventDefault();
            this._active = Math.min(this._active + 1, Math.max(items.length - 1, 0));
        } else if (e.key === 'ArrowUp') {
            e.preventDefault();
            this._active = Math.max(this._active - 1, 0);
        } else if (e.key === 'Enter') {
            e.preventDefault();
            this._runActive();
        } else if (e.key === 'Tab') {
            // Focus trap: the palette is modal — Tab cycles inside it.
            e.preventDefault();
            const focusables = this.renderRoot.querySelectorAll<HTMLElement>('input, button.voyant-palette-item');
            if (focusables.length === 0) return;
            const list = Array.from(focusables);
            const idx = list.indexOf(document.activeElement as HTMLElement);
            const next = e.shiftKey
                ? list[(idx - 1 + list.length) % list.length]
                : list[(idx + 1) % list.length];
            next?.focus();
        }
    }

    private _renderRow(row: PaletteRow, itemIndex: { i: number }): TemplateResult {
        if (row.kind === 'group') {
            return html`<div class="voyant-palette-group" role="presentation">${row.label}</div>`;
        }
        const i = itemIndex.i++;
        return html`
        <button class="voyant-palette-item ${i === this._active ? 'active' : ''} ${row.command.danger ? 'danger' : ''}"
            role="option" aria-selected=${i === this._active ? 'true' : 'false'}
            title=${row.command.name
                ? `${row.command.name} — ${row.command.hint ?? row.command.label}`
                : (row.command.hint ? `${row.command.label} — ${row.command.hint}` : row.command.label)}
            @click=${() => { this.close(); this._run(row.command); }}
            @mousemove=${() => { this._active = i; }}>
            <span>${row.command.label}</span>
            ${row.command.hint ? html`<span class="path">${row.command.hint}</span>` : nothing}
        </button>`;
    }

    render() {
        if (!this._open) return nothing;
        const counter = { i: 0 };
        return html`
        <div class="voyant-palette-scrim" @click=${() => this.close()}></div>
        <div class="voyant-palette" role="dialog" aria-modal="true" aria-label=${t('palette.title')}
            @keydown=${(e: KeyboardEvent) => this._onKeydown(e)}>
            <input type="text" .value=${this._query} placeholder=${t('palette.placeholder')}
                aria-label=${t('palette.placeholder')} role="combobox" aria-expanded="true"
                aria-controls="voyant-palette-listbox"
                @input=${(e: Event) => {
                    this._query = (e.target as HTMLInputElement).value;
                    this._active = 0;
                    this._searchObjects(this._query);
                }} />
            <div class="voyant-palette-results" id="voyant-palette-listbox" role="listbox" aria-label=${t('palette.title')}>
                ${this._rows().map(row => this._renderRow(row, counter))}
            </div>
            <div class="voyant-palette-hint">${t('palette.hint')}</div>
        </div>`;
    }
}

declare global {
    interface HTMLElementTagNameMap {
        'command-palette': CommandPalette;
    }
}
