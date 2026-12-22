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

# Render the plugin icon from its SVG source (needs rsvg-convert, pngquant, oxipng)
icon:
    rsvg-convert -w 512 -h 512 assets/icon.svg | pngquant --quality 80-95 --speed 1 --strip - > .claude-plugin/icon.png
    oxipng -q -o max --strip all .claude-plugin/icon.png
