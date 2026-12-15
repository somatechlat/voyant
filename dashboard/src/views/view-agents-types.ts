// Structural split (650-line rule): declarations moved verbatim from view-agents.ts.

/* ── Types ─────────────────────────────────────────────────────────────────── */

interface AgentDef {
    id: string;
    name: string;
    description?: string;
    status: string;
    model_provider: string;
    model_name: string;
    temperature: number;
    max_tokens: number;
    system_prompt: string;
    tools: string[];
    guardrails: Record<string, unknown>;
    tools_count?: number;
    created_at: string;
    evaluations?: AgentEvalSummary[];
}

interface AgentEvalSummary {
    id: string;
    name: string;
    status: string;
    overall_score: number;
    run_count: number;
    passed_count?: number;
}

interface AgentEvalDetail extends AgentEvalSummary {
    test_cases: Array<Record<string, unknown>>;
    results: Array<Record<string, unknown>>;
    judge_model: string;
}

interface LiveSession {
    id: string;
    agent_id: string;
    agent_name: string;
    user: string;
    started_at: string;
    messages: number;
    status: string;
}

/* ── Known MCP tools for the picker ─────────────────────────────────────────── */

const MCP_TOOLS: Array<{ name: string; category: string; description: string; params: Record<string, unknown> }> = [
    // Data Ops
    { name: 'voyant.sql', category: 'Data Ops', description: 'Execute read-only SQL via Trino', params: { type: 'object', properties: { sql: { type: 'string' }, limit: { type: 'integer', default: 1000 } }, required: ['sql'] } },
    { name: 'voyant.search', category: 'Data Ops', description: 'Semantic vector search across indexed data', params: { type: 'object', properties: { query: { type: 'string' }, limit: { type: 'integer', default: 5 } }, required: ['query'] } },
    { name: 'voyant.kpi', category: 'Data Ops', description: 'Run KPI queries and return aggregated results', params: { type: 'object', properties: { kpis: { type: 'array' }, limit: { type: 'integer', default: 1000 } }, required: ['kpis'] } },
    { name: 'voyant.tables.list', category: 'Data Ops', description: 'List available tables in the data warehouse', params: { type: 'object', properties: { schema: { type: 'string' } } } },
    { name: 'voyant.tables.columns', category: 'Data Ops', description: 'List columns for a given table', params: { type: 'object', properties: { table: { type: 'string' }, schema: { type: 'string' } }, required: ['table'] } },
    // Catalog
    { name: 'voyant.sources.list', category: 'Catalog', description: 'List all data sources for a tenant', params: { type: 'object', properties: {} } },
    { name: 'voyant.sources.get', category: 'Catalog', description: 'Get a data source with connection config', params: { type: 'object', properties: { source_id: { type: 'string' } }, required: ['source_id'] } },
    { name: 'voyant.sources.delete', category: 'Catalog', description: 'Delete a data source', params: { type: 'object', properties: { source_id: { type: 'string' } }, required: ['source_id'] } },
    { name: 'voyant.discover', category: 'Catalog', description: 'Auto-detect source type from a URL/DSN hint', params: { type: 'object', properties: { hint: { type: 'string' } }, required: ['hint'] } },
    { name: 'voyant.connect', category: 'Catalog', description: 'Register a new data source', params: { type: 'object', properties: { name: { type: 'string' }, source_type: { type: 'string' }, connection_config: { type: 'object' } }, required: ['name', 'source_type', 'connection_config'] } },
    { name: 'voyant.discovery.services.list', category: 'Catalog', description: 'List registered microservice definitions', params: { type: 'object', properties: { tag: { type: 'string' } } } },
    { name: 'voyant.discovery.services.get', category: 'Catalog', description: 'Get a microservice definition by name', params: { type: 'object', properties: { name: { type: 'string' } }, required: ['name'] } },
    { name: 'voyant.discovery.services.register', category: 'Catalog', description: 'Register a new microservice', params: { type: 'object', properties: { name: { type: 'string' }, base_url: { type: 'string' }, spec_url: { type: 'string' } }, required: ['name', 'base_url'] } },
    { name: 'voyant.discovery.scan', category: 'Catalog', description: 'Scan an OpenAPI spec URL', params: { type: 'object', properties: { url: { type: 'string' } }, required: ['url'] } },
    { name: 'voyant.lineage', category: 'Catalog', description: 'Fetch upstream/downstream lineage from DataHub', params: { type: 'object', properties: { urn: { type: 'string' }, direction: { type: 'string', default: 'both' }, depth: { type: 'integer', default: 3 } }, required: ['urn'] } },
    // Scraper
    { name: 'scrape.fetch', category: 'Scraper', description: 'Fetch a web page with JS rendering support', params: { type: 'object', properties: { url: { type: 'string' }, engine: { type: 'string', default: 'playwright' } }, required: ['url'] } },
    { name: 'scrape.deep_archive', category: 'Scraper', description: 'Deep archival scrape with tab navigation', params: { type: 'object', properties: { url: { type: 'string' } }, required: ['url'] } },
    { name: 'scrape.extract', category: 'Scraper', description: 'Extract structured data from HTML via selectors', params: { type: 'object', properties: { html: { type: 'string' }, selectors: { type: 'object' } }, required: ['html', 'selectors'] } },
    { name: 'scrape.ocr', category: 'Scraper', description: 'OCR on images via Tesseract', params: { type: 'object', properties: { images: { type: 'array' } }, required: ['images'] } },
    { name: 'scrape.parse_pdf', category: 'Scraper', description: 'Parse PDF for text and tables', params: { type: 'object', properties: { pdf_url: { type: 'string' }, extract_tables: { type: 'boolean' } }, required: ['pdf_url'] } },
    { name: 'scrape.transcribe', category: 'Scraper', description: 'Transcribe audio/video via Whisper', params: { type: 'object', properties: { media_urls: { type: 'array' }, language: { type: 'string', default: 'es' } }, required: ['media_urls'] } },
    { name: 'voyant.scraper.templates.list', category: 'Scraper', description: 'List scraper templates', params: { type: 'object', properties: { category: { type: 'string' } } } },
    { name: 'voyant.scraper.templates.get', category: 'Scraper', description: 'Get template detail', params: { type: 'object', properties: { template_id: { type: 'string' } }, required: ['template_id'] } },
    { name: 'voyant.scraper.templates.search', category: 'Scraper', description: 'Search templates', params: { type: 'object', properties: { query: { type: 'string' } }, required: ['query'] } },
    { name: 'voyant.scraper.templates.create', category: 'Scraper', description: 'Create a new scraper template', params: { type: 'object', properties: { name: { type: 'string' }, category: { type: 'string' }, site_pattern: { type: 'string' }, workflow: { type: 'array' } }, required: ['name', 'category', 'site_pattern', 'workflow'] } },
    { name: 'voyant.scraper.templates.validate', category: 'Scraper', description: 'Validate a template definition', params: { type: 'object', properties: { template: { type: 'object' } }, required: ['template'] } },
    { name: 'voyant.scraper.templates.run', category: 'Scraper', description: 'Run a scraper template', params: { type: 'object', properties: { template_id: { type: 'string' }, parameters: { type: 'object' } }, required: ['template_id'] } },
    { name: 'voyant.scraper.templates.generate', category: 'Scraper', description: 'Auto-generate template from URL', params: { type: 'object', properties: { url: { type: 'string' }, name: { type: 'string' } }, required: ['url'] } },
    { name: 'voyant.scraper.templates.export', category: 'Scraper', description: 'Export template as JSON or Python', params: { type: 'object', properties: { template_id: { type: 'string' }, format: { type: 'string', default: 'json' } }, required: ['template_id'] } },
    { name: 'voyant.templates.execute', category: 'Scraper', description: 'Execute a UPTP template', params: { type: 'object', properties: { template_id: { type: 'string' }, category: { type: 'string' }, tenant_id: { type: 'string' }, params: { type: 'object' } }, required: ['template_id', 'category', 'tenant_id', 'params'] } },
    // Ontology
    { name: 'voyant.ontology.types.list', category: 'Ontology', description: 'List all object types', params: { type: 'object', properties: {} } },
    { name: 'voyant.ontology.types.get', category: 'Ontology', description: 'Get object type with properties', params: { type: 'object', properties: { type_id: { type: 'string' } }, required: ['type_id'] } },
    { name: 'voyant.ontology.types.create', category: 'Ontology', description: 'Create a new object type', params: { type: 'object', properties: { name: { type: 'string' }, description: { type: 'string' }, properties: { type: 'array' } }, required: ['name'] } },
    { name: 'voyant.ontology.objects.list', category: 'Ontology', description: 'List object instances', params: { type: 'object', properties: { type_id: { type: 'string' }, limit: { type: 'integer', default: 100 } } } },
    { name: 'voyant.ontology.objects.create', category: 'Ontology', description: 'Create an object instance', params: { type: 'object', properties: { type_id: { type: 'string' }, properties: { type: 'object' } }, required: ['type_id', 'properties'] } },
    { name: 'voyant.ontology.objects.get', category: 'Ontology', description: 'Get object with links', params: { type: 'object', properties: { object_id: { type: 'string' } }, required: ['object_id'] } },
    { name: 'voyant.ontology.objects.update', category: 'Ontology', description: 'Update an object instance', params: { type: 'object', properties: { object_id: { type: 'string' }, properties: { type: 'object' } }, required: ['object_id', 'properties'] } },
    { name: 'voyant.ontology.objects.batch_create', category: 'Ontology', description: 'Batch create objects', params: { type: 'object', properties: { type_id: { type: 'string' }, items: { type: 'array' } }, required: ['type_id', 'items'] } },
    { name: 'voyant.ontology.links.create', category: 'Ontology', description: 'Create a link between objects', params: { type: 'object', properties: { link_type_id: { type: 'string' }, source_object_id: { type: 'string' }, target_object_id: { type: 'string' } }, required: ['link_type_id', 'source_object_id', 'target_object_id'] } },
    { name: 'voyant.ontology.links.delete', category: 'Ontology', description: 'Delete a link', params: { type: 'object', properties: { link_id: { type: 'string' } }, required: ['link_id'] } },
    { name: 'voyant.ontology.traverse', category: 'Ontology', description: 'Traverse object graph', params: { type: 'object', properties: { object_id: { type: 'string' }, direction: { type: 'string', default: 'outgoing' }, max_depth: { type: 'integer', default: 1 } }, required: ['object_id'] } },
    { name: 'voyant.ontology.interfaces.list', category: 'Ontology', description: 'List polymorphic interfaces', params: { type: 'object', properties: {} } },
    { name: 'voyant.ontology.actions.execute', category: 'Ontology', description: 'Execute an action on an object', params: { type: 'object', properties: { action_type_id: { type: 'string' }, object_id: { type: 'string' }, params: { type: 'object' } }, required: ['action_type_id', 'object_id'] } },
    { name: 'voyant.ontology.functions.run', category: 'Ontology', description: 'Run an ontology function', params: { type: 'object', properties: { function_id: { type: 'string' }, input_data: { type: 'object' } }, required: ['function_id'] } },
    // Governance
    { name: 'voyant.governance.schema', category: 'Governance', description: 'Fetch governance schema from DataHub', params: { type: 'object', properties: { urn: { type: 'string' } }, required: ['urn'] } },
    { name: 'voyant.quotas.tiers', category: 'Governance', description: 'List quota tiers', params: { type: 'object', properties: {} } },
    { name: 'voyant.quotas.usage', category: 'Governance', description: 'Get current quota usage', params: { type: 'object', properties: {} } },
    { name: 'voyant.quotas.limits', category: 'Governance', description: 'Get quota limits', params: { type: 'object', properties: {} } },
    { name: 'voyant.quotas.set_tier', category: 'Governance', description: 'Set tenant quota tier', params: { type: 'object', properties: { tier: { type: 'string' } }, required: ['tier'] } },
    { name: 'voyant.presets.list', category: 'Governance', description: 'List preset jobs', params: { type: 'object', properties: {} } },
    { name: 'voyant.presets.get', category: 'Governance', description: 'Get a preset job', params: { type: 'object', properties: { job_id: { type: 'string' } }, required: ['job_id'] } },
    { name: 'voyant.preset', category: 'Governance', description: 'Create a preset job', params: { type: 'object', properties: { preset_name: { type: 'string' }, payload: { type: 'object' } }, required: ['preset_name', 'payload'] } },
    // ML
    { name: 'voyant.ingest', category: 'ML', description: 'Start data ingestion workflow', params: { type: 'object', properties: { source_id: { type: 'string' }, mode: { type: 'string', default: 'full' } }, required: ['source_id'] } },
    { name: 'voyant.profile', category: 'ML', description: 'Run data profiling', params: { type: 'object', properties: { source_id: { type: 'string' }, table: { type: 'string' }, sample_size: { type: 'integer', default: 10000 } }, required: ['source_id'] } },
    { name: 'voyant.quality', category: 'ML', description: 'Run quality checks', params: { type: 'object', properties: { source_id: { type: 'string' }, table: { type: 'string' } }, required: ['source_id'] } },
    { name: 'voyant.analyze', category: 'ML', description: 'Run full analysis pipeline', params: { type: 'object', properties: { source_id: { type: 'string' }, table: { type: 'string' }, sample_size: { type: 'integer', default: 10000 } }, required: ['source_id'] } },
    { name: 'voyant.status', category: 'ML', description: 'Check job status', params: { type: 'object', properties: { job_id: { type: 'string' } }, required: ['job_id'] } },
    { name: 'voyant.artifact', category: 'ML', description: 'Get artifact metadata', params: { type: 'object', properties: { artifact_id: { type: 'string' } }, required: ['artifact_id'] } },
    { name: 'voyant.artifacts.list', category: 'ML', description: 'List artifacts for a job', params: { type: 'object', properties: { job_id: { type: 'string' } }, required: ['job_id'] } },
    { name: 'voyant.vector.search', category: 'ML', description: 'Hybrid vector search (dense + sparse)', params: { type: 'object', properties: { query: { type: 'string' }, limit: { type: 'integer', default: 5 } }, required: ['query'] } },
    { name: 'voyant.vector.index', category: 'ML', description: 'Index text into vector store', params: { type: 'object', properties: { text: { type: 'string' }, metadata: { type: 'object' } }, required: ['text'] } },
    // Streaming
    { name: 'voyant.jobs.list', category: 'Streaming', description: 'List jobs with optional filters', params: { type: 'object', properties: { status: { type: 'string' }, job_type: { type: 'string' }, limit: { type: 'integer', default: 50 } } } },
    { name: 'voyant.jobs.cancel', category: 'Streaming', description: 'Cancel a running job', params: { type: 'object', properties: { job_id: { type: 'string' } }, required: ['job_id'] } },
    { name: 'voyant.kpi_templates.list', category: 'Streaming', description: 'List KPI templates', params: { type: 'object', properties: { category: { type: 'string' } } } },
    { name: 'voyant.kpi_templates.categories', category: 'Streaming', description: 'List KPI template categories', params: { type: 'object', properties: {} } },
    { name: 'voyant.kpi_templates.get', category: 'Streaming', description: 'Get a KPI template by name', params: { type: 'object', properties: { name: { type: 'string' } }, required: ['name'] } },
    { name: 'voyant.kpi_templates.render', category: 'Streaming', description: 'Render a KPI template to SQL', params: { type: 'object', properties: { name: { type: 'string' }, params: { type: 'object' } }, required: ['name', 'params'] } },
];

const TOOL_CATEGORIES = ['Data Ops', 'Catalog', 'Scraper', 'Ontology', 'Governance', 'ML', 'Streaming'];

const MODEL_OPTIONS = [
    { provider: 'groq', name: 'openai/gpt-oss-120b', label: 'GPT-OSS 120B (Groq)' },
    { provider: 'groq', name: 'llama-3.3-70b-versatile', label: 'Llama 3.3 70B (Groq)' },
    { provider: 'openai', name: 'gpt-4o', label: 'GPT-4o (OpenAI)' },
    { provider: 'openai', name: 'gpt-4o-mini', label: 'GPT-4o Mini (OpenAI)' },
    { provider: 'anthropic', name: 'claude-sonnet-4-20250514', label: 'Claude Sonnet 4 (Anthropic)' },
    { provider: 'anthropic', name: 'claude-haiku-4-20250414', label: 'Claude Haiku 4 (Anthropic)' },
    { provider: 'ollama', name: 'llama3:70b', label: 'Llama 3 70B (Ollama)' },
];


export type {
    AgentDef,
    AgentEvalSummary,
    AgentEvalDetail,
    LiveSession,
};

export {
    MCP_TOOLS,
    TOOL_CATEGORIES,
    MODEL_OPTIONS,
};
