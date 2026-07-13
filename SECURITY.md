# Security Policy

The Integration Hub is an NHS Wales platform that exchanges clinical (patient)
data between digital health systems. Security and patient-data protection are
treated as first-class requirements.

## Reporting a vulnerability

If you believe you have found a security vulnerability in this repository:

- **Do not** open a public GitHub issue, pull request, or discussion that
  describes the vulnerability.
- Report it privately to the DHCW Integration Hub team via your internal
  security-incident process (Azure DevOps internal wiki / DHCW security
  contact). If you are an external researcher, contact DHCW through the
  organisation's published responsible-disclosure channel.
- Include: affected component, a description of the issue, reproduction steps
  or proof of concept, and the potential impact.

Please allow a reasonable time for the issue to be triaged and remediated
before any public disclosure.

## Handling patient data (PHI/PII)

HL7 v2 messages processed by this platform contain patient demographics
(PID segment: NHS number, name, date of birth, address). When contributing:

- **Never log or emit raw message bodies** to stdout, Azure Monitor /
  Application Insights, audit events, alerts, or any other telemetry sink.
  Log only non-identifying metadata (correlation ID, message control ID,
  message type, validation status) or a hash. See `event_logger_lib`, which
  redacts message content by default.
- The raw body is persisted **only** in the access-controlled SQL message
  store (system of record).
- **Never include patient data in alerts** (email/Teams/webhook).
- **Never commit real patient data.** Test fixtures must use clearly synthetic
  data; NHS numbers must come from the reserved `999xxxxxxx` test range.

## Supported branches

Security fixes are applied to `main` and released from there.

## Automated checks

- Dependency vulnerabilities: `uv audit` runs as a blocking gate in CI, and
  Dependabot proposes updates to `pyproject.toml` / `uv.lock` and Dockerfiles
  (see `.github/dependabot.yml`).
- Static analysis: Bandit and Ruff run in CI.
- Container images are scanned with Trivy.
