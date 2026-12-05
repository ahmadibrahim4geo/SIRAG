# Contributing

Open a focused pull request into `main` from a development branch. Link the relevant plan or tracker entry and record your environment, fixture results, and any verification that still needs a supported host. Preserve the original research data and keep private files, credentials, and unlicensed assets out of the repository. [Implementation tracker](docs/IMPLEMENTATION_TRACKER.md)

Install the dependencies from [requirements-ci.txt](requirements-ci.txt) in an isolated Python 3.13 environment and use Node.js 22 or newer. Run `python scripts/run_validation.py` from the repository root. The [GitHub Actions workflow](https://github.com/ahmadibrahim4geo/SIRAG/actions/workflows/validate.yml) runs the offline suite, library fixtures, and academic rendering checks for pull requests into `main`.

The source code is available under the [MIT License](LICENSE). Distributed data and vocabulary retain the terms documented in [Data licenses](DATA_LICENSES.md) and [Third-party notices](THIRD_PARTY_NOTICES.md).
