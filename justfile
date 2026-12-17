# List the recipes
default:
    @just --list

# Run the tests (args go to unittest, e.g. `just test -k Init`)
test *args:
    python3 -m unittest discover -s tests {{args}}
