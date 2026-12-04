# Financial Filing Intelligence — local v0.1 contract

Use action `ingest` with `meta` and an XML string; action `as-of` with an aware `known_at` returns facts whose publication and actual local capture are both known. Metadata requires accession, entity, reporting period, publication timestamp and source URL. The immutable ledger records canonical document hashes, source element indexes, context references, units, dates, entity identifiers and dimensions. Capturing an identical accession is idempotent; conflicting content fails. Amendments require an explicit parent and replace/add mode, are unbranched and preserve earlier as-of results. A replacement supersedes its whole root chain. SQLite transactions make document capture atomic; checksums detect accidental body corruption but not a host owner rewriting the database.

The extractor supports well-formed XBRL instance facts and XHTML inline numeric facts, instant/duration contexts, simple units, nil values and bounded scale/sign. The one supported inline transformation is comma-grouped `num-dot-decimal`. Unknown transformations, continuation chains, compound units, mismatched entities, malformed XML and unresolved context/unit references fail. It does not infer taxonomy equivalence or select a company-wide concept from dimensional facts. A downstream adapter must explicitly select compatible concepts, periods and dimensions.

Optional action `fetch` accepts only operator-supplied SEC HTTPS URLs under `/Archives/edgar/` or `/api/xbrl/`, with an identifying user agent containing a contact address. It performs one bounded request with no redirects and returns source text for explicit ingestion; aggregate rate limits remain the caller's responsibility. The tests use a protocol fixture for acquisition, not a successful live SEC download. Companyfacts JSON returned by acquisition is not an XML parser input.

`FILING_ROOT` selects private state (default `.local/filings`). XML is capped at 5 MiB/50,000 elements; request JSON at 10 MiB. Defused XML rejects DTD/entity expansion. Source citations are caller-supplied provenance, not attestation that the issuer filed a document.

Local v0.1 implements this SEC-oriented numeric XML subset. General HTML/PDF/OCR, full inline transformation coverage, taxonomy reconciliation, automated bulk collection and NSE/BSE adapters remain future scope.

## Common interface and failure behavior

`financial-filing-intelligence run --file request.json` returns JSON with component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. Public SDK: `platform_filings.engine.analyze(request)`. Objects reject unexpected fields; numeric financial inputs must be exact strings or integers (no bool/float/nonfinite). Decimal calculations use a local 60-digit context. Audio measurements and bond prices/risk use explicitly tested binary64 arithmetic. JSON duplicate keys/nonfinite constants and requests over 10 MiB are rejected. SDK errors raise; CLI invalid/unavailable inputs exit 2 with a generic redacted message. No running HTTP service is deployed.

The example request is an executable contract fixture. Change source IDs/citations, currencies, units and all assumptions deliberately. Financial methods do not establish data authenticity or accounting/economic comparability. Offline operations do not silently contact a data vendor. Preserve the input hash, original files and availability assumptions for reproduction.

## Research and rights

The following primary references informed format/convention choices. Implementation scope above is authoritative for this release; feature parity or complete standards compliance is not claimed. No third-party transcript/audio/data corpus is redistributed.

- [SEC data APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)
- [SEC access policy](https://www.sec.gov/about/webmaster-frequently-asked-questions)
