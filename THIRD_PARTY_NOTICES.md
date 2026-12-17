# Third-party materials

The two Bitol schemas and their upstream licenses were retained from the supplied developer baseline. These files are kept separately from DatumPact's execution profile.

| File | Source | License |
|---|---|---|
| [odps.json](schemas/odps.json) | [Bitol Open Data Product Standard v1.1.0](https://github.com/bitol-io/open-data-product-standard/blob/v1.1.0/schema/odps-json-schema-v1.1.0.json) | [Bundled license](schemas/ODPS-LICENSE) |
| [odcs.json](schemas/odcs.json) | [Bitol Open Data Contract Standard v3.2.0](https://github.com/bitol-io/open-data-contract-standard/blob/v3.2.0/schema/odcs-json-schema-v3.2.0.json) | [Bundled license](schemas/ODCS-LICENSE) |

The tests record SHA-256 digests of the bundled files. When upgrading, review upstream changes and any required notices, update digests and test compatibility. No endorsement by Bitol is implied.

The project references Jean-Georges Perrin's *Building Data Products* for design background. The book is not distributed. Synthetic examples and the QueryBinding profile are local to this project.

Python dependencies are resolved separately via [pyproject.toml](pyproject.toml) and [uv.lock](uv.lock). No third-party wheels or virtual environments are shipped here. Review their individual licenses before redistributing dependencies or container images.
