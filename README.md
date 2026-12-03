# Homework 6: Static analysis and CI

Python client and account manager project prepared for the static-analysis task.

## Local checks

Install the project and analysis tools with `python -m pip install -r requirements-dev.txt`, then run:

```bash
black --check --diff src
flake8 src --extend-ignore=CCR001
flake8 src --max-cognitive-complexity=7 --select=CCR001
pyrefly check
vulture src tests vulture_whitelist.py
bandit -r src
pytest -q
```

System tests start the bundled Java 17 server from `server/`. GitHub Actions installs Python and Java, runs these checks in order on pushes and pull requests, and uploads the console report as `static-analysis-report`.

See [report.md](report.md) for the findings, changes, and justified analyzer exceptions.
