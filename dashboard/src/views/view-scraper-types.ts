// Structural split (650-line rule): declarations moved verbatim from view-scraper.ts.

// ── Interfaces ──────────────────────────────────────────────────────────────

interface Template {
    id: string;
    name: string;
    category: string;
    description: string;
    site_pattern: string;
    engine: string;
    language?: string;
    use_count: number;
    success_rate: number;
    selectors?: Record<string, unknown>;
    workflow?: WorkflowStep[];
    parameters?: TemplateParam[];
    output_fields?: string[];
}

interface TemplateParam {
    name: string;
    type: string;
    required?: boolean;
    description?: string;
    default?: string;
}

interface Category { category: string; count: number; }

interface AuditStep {
    step: number;
    action: string;
    status: string;
    duration_ms: number;
    details: Record<string, unknown>;
    error: string;
}

interface ScraperJob {
    job_id: string;
    status: string;
    urls: string[];
    pages_fetched: number;
    bytes_processed: number;
    artifact_count: number;
    error_message: string;
    created_at: string;
    started_at: string;
    finished_at: string;
}

interface WorkflowStep {
    id?: string;
    action: string;
    url?: string;
    selector?: string;
    text?: string;
    times?: number;
    wait_ms?: number;
    amount?: number;
    direction?: string;
    selectors?: Record<string, string>;
    label?: string;
}

interface DetectedElement {
    tag: string;
    selector: string;
    text: string;
    is_clickable: boolean;
    is_input: boolean;
}


export type {
    Template,
    TemplateParam,
    Category,
    AuditStep,
    ScraperJob,
    WorkflowStep,
    DetectedElement,
};
