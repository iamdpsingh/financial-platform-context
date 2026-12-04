# Applied Modern Web Guidance

Read accessibility, responsive-table and security guides on 2026-12-04 before building the interface.

- accessibility: “Use one `<main>` landmark per page”. Native landmarks, heading hierarchy, skip-to-heading focus, scoped/captioned table and labeled disclosure controls preserve a useful keyboard/assistive-tech outline. No redundant ARIA widgets or application JavaScript.
- responsive-table: “Add a `tabindex="0"` attribute to the container”. The named keyboard-scrollable region, sticky headers, container-query card transformation and per-cell text labels preserve access on narrow screens. The mobile caption is explicitly block-level so it does not retain an intrinsic table-caption column width after transformation.
- security: “Mask or omit them at the edge” for logs/reports. Server escapes all data, disallows scripts via CSP (stronger `script-src 'none'` because no scripts exist), enforces exact loopback Host/origin and same-origin resources, discards size-bounded CSP reports and never logs credentials/URLs. Real IAM introspection refuses redirects and fails closed on outages/revocation.

No cookies are used, so cookie directives do not apply. No public origin is exposed: TLS/HSTS and a production auth/session flow are deferred. There is no SharedArrayBuffer requirement, so unnecessary COEP isolation is omitted. Browser QA uses enforced-CSP rendering separately from a CSP-bypass context used only to inject axe-core. Zero axe findings/keyboard checks do not certify disabled-user or screen-reader usability.
