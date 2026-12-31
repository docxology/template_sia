## `infrastructure/docker/`

Reference container assets for the research template.

This directory is vendored for reference only under
`_template_resources/infrastructure/docker/` in the standalone checkout.
`docker-compose.yml` is written for the canonical project layout, where it
lives at `<project>/infrastructure/docker/docker-compose.yml` and resolves
`../../` to the project root. Running Compose directly from
`_template_resources/infrastructure/docker/` resolves `../../` to
`_template_resources/`, which is not a project root and contains none of the
dependency inputs, so the image build stops at the dependency-layer
`COPY pyproject.toml uv.lock .python-version ./`.

### Materialize before use

The build context must contain all three dependency inputs at its root:
`pyproject.toml`, `uv.lock`, and `.python-version`. This checkout pins `3.14`
in `.python-version`, matching the Dockerfile base image and
`requires-python`. From the standalone repository root:

```bash
mkdir -p infrastructure
cp -R _template_resources/infrastructure/docker infrastructure/docker
test -f pyproject.toml && test -f uv.lock && test -f .python-version
docker compose -f infrastructure/docker/docker-compose.yml --profile dev up -d --build
```

The development image uses Python 3.14 and checksum-verified uv 0.13.12. A
fork that changes the runtime must keep `pyproject.toml`, `uv.lock`, and
`.python-version` consistent at its project root. The build also requires
Docker and network access for the base image, apt packages, and uv installer.
Verify an actual container build and runtime before claiming operational
acceptance; the repository tests check these static inputs offline only.

### Start

See `docs/CLOUD_DEPLOY.md` in the template repository for the recommended
usage patterns.
