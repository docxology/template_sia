# Changelog

All notable changes to this project are documented here.

## [Unreleased]

### Fixed

- Rebased figure links when hydrating manuscript snapshots. The targeted
  `--figure-sections-only` mode keeps the other published files intact.
- Added byte and size checks for the published artifact manifest, including
  the figure registry and the test reports. See [verification](docs/verification.md).
- Regenerated the PDF, HTML, manifest, statistics and validation reports
  with Template 13bf006c. The [snapshot checks](docs/verification.md)
  verify both the output bytes and the validation report's manifest digest.
- Document that the vendored Docker assets are reference-only and must be
  materialized at `infrastructure/docker/` before Compose use, add the root
  `.python-version` runtime pin, and test the Dockerfile dependency `COPY`
  inputs and materialized Compose build context offline.

## [0.2.0] - 2026-12-25

### Added
- Standardized docxology public-repository documentation, release metadata, tests/CI records and verification.
