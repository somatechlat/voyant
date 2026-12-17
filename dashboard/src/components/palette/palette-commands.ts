/**
 * Palette command registry — the `Navigate` · `Objects` · `Commands` groups of
 * the ⌘K command palette (F-00-04 / AC-00-004).
 *
 * `Navigate` is built from the shell route registry (all 26 live routes of
 * `dashboard/src/main.ts`, kept in sync there — a parity assertion belongs to
 * the verification harness). `Commands` carries shell commands plus the ONE
 * freeze launcher (screen 01 command id `voyant.mc.freeze_global`, launched
 * here per O-01: this palette is a launcher, never the freeze state machine —
 * typed confirmation `FREEZE <tenant-id>` is the only path to dispatch).
 */

import { SHELL_ROUTES, navigateTo } from '../shell/shell-routes';
import { t } from '../shell/shell-strings';

export interface PaletteCommand {
    id: string;
    /**
     * Annex / US-00-3 command register name (identifier class — never
     * translated, like chord glyphs and endpoint names).
     */
    name?: string;
    label: string;
    hint?: string;
    danger?: boolean;
    /** Pure informational row (no action run, no telemetry command). */
    info?: boolean;
    run: () => void;
}

/** The ONE freeze command id (screen 01 `voyant.mc.freeze_global` telemetry id). */
export const FREEZE_COMMAND_ID = 'voyant.mc.freeze_global';

export function navigateCommands(): PaletteCommand[] {
    return SHELL_ROUTES.map(route => ({
        id: `nav:${route.path}`,
        label: route.label,
        hint: route.path,
        run: () => navigateTo(route.path),
    }));
}

export function shellCommands(dispatch: (command: string, detail?: unknown) => void): PaletteCommand[] {
    return [
        {
            id: FREEZE_COMMAND_ID,
            name: 'Freeze all agents',
            label: t('freeze.title'),
            hint: '⌘⇧F · FREEZE <tenant-id>',
            danger: true,
            run: () => dispatch('freeze-launch'),
        },
        {
            id: 'shell.approvals',
            name: 'Open Approvals',
            label: t('palette.cmd.approvals'),
            hint: '/admin/approvals',
            run: () => navigateTo('/admin/approvals'),
        },
        {
            id: 'shell.mission-control',
            name: 'Open Mission Control',
            label: t('palette.cmd.missionControl'),
            hint: t('palette.cmd.missionControlHint'),
            run: () => navigateTo('/admin'),
        },
        {
            id: 'shell.inbox',
            label: t('shell.sheet.openInbox'),
            run: () => dispatch('open-inbox'),
        },
        {
            id: 'shell.inspector',
            label: t('shell.sheet.systemStatus'),
            run: () => dispatch('toggle-detail'),
        },
        {
            id: 'shell.keymap',
            label: t('shell.sheet.keymap'),
            hint: '?',
            run: () => dispatch('toggle-help'),
        },
        {
            id: 'shell.agent',
            label: t('shell.sheet.focusAgent'),
            hint: '⌘⇧A',
            run: () => dispatch('focus-agent'),
        },
    ];
}

export function filterCommands(commands: PaletteCommand[], query: string): PaletteCommand[] {
    const q = query.trim().toLowerCase();
    if (!q) return commands;
    return commands.filter(c =>
        c.label.toLowerCase().includes(q)
        || (c.name ?? '').toLowerCase().includes(q)
        || (c.hint ?? '').toLowerCase().includes(q));
}
