# Security boundaries

This is a local library/CLI for a trusted host/account, with no remote authorization boundary or deployed service. Source metadata, file paths and configuration come from the operator. Inputs are data; they are never shell commands or agent instructions. Do not commit private financial records, transcripts, recordings, credentials or runtime databases. Public synthetic examples contain no real issuer/person evidence.

Input JSON/arrays/text are bounded; financial decimals reject binary floats and nonfinite values. XML components use defusedxml and explicit DTD rejection. Disclosure ledgers use private local files, parameterized SQL, atomic writes and checksum verification. These checks do not encrypt data or protect against the trusted filesystem owner rewriting state. Other components are stateless and do not persist uploaded content. The audio component reads a caller-selected local file; it is not a file-access sandbox.

CLI errors are redacted; SDK callers must apply appropriate error handling. Use only sources and recordings you have rights/consent to process. A passing suite or dependency audit is not a security certification. Report vulnerabilities privately through the maintainer's owner profile; never include credentials/private datasets in public issues.
