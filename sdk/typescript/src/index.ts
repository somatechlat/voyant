/**
 * Voyant TypeScript/JavaScript SDK — Official client library for the Voyant Data Intelligence API.
 *
 * @example
 * ```ts
 * import { VoyantClient } from "./voyant-sdk";
 *
 * const client = new VoyantClient({
 *   baseUrl: "http://localhost:8000",
 *   token: "your-bearer-token",
 * });
 *
 * // Sources
 * const sources = await client.sources.list();
 * const source = await client.sources.create({
 *   name: "my-db",
 *   sourceType: "postgres",
 *   connectionConfig: { host: "localhost", port: 5432 },
 * });
 *
 * // Jobs
 * const jobs = await client.jobs.list();
 *
 * // Scraper
 * const result = await client.scraper.fetch({ url: "https://example.com" });
 *
 * // Ontology
 * const types = await client.ontology.listTypes();
 *
 * // ML
 * const models = await client.ml.listModels();
 *
 * // Governance
 * const results = await client.governance.search("customer_data");
 * ```
 *
 * @packageDocumentation
 */

import { VoyantClient } from "./client.js";

export { VoyantClient };
export { VoyantAPIError } from "./types.js";
export type { VoyantClientOptions } from "./types.js";

export default VoyantClient;
