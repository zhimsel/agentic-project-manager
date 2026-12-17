# List the recipes
default:
    @just --list

# Run the tests (args go to unittest, e.g. `just test -k Init`)
test *args:
    python3 -m unittest discover -s tests {{args}}

# Install the git hooks (pre-commit)
setup:
    pre-commit install

# Run every check: the pre-commit hooks over all files, tests included
lint:
    pre-commit run --all-files
