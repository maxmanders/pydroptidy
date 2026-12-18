project_name := "pydroptidy"

# Always resolve from PyPI, even when the shell points uv at another index,
# so uv.lock never records a private registry
export UV_DEFAULT_INDEX := "https://pypi.org/simple"
export UV_INDEX_URL := "https://pypi.org/simple"

src_path := justfile_directory() / "src"
build_path := justfile_directory() / "_build"
coverage_path := build_path / "coverage"
lambda_build_path := build_path / "lambda"
lambda_package_path := lambda_build_path / "artifact"
lambda_requirements := lambda_build_path / "requirements.txt"
lambda_artifact_zip := lambda_build_path / (project_name + ".zip")

# Must match the deployed function's runtime and architecture
lambda_python := "3.15"
lambda_platform := "x86_64-manylinux2014"

default:
    @just --list

clean:
    rm -rf {{ build_path }}
    find {{ src_path }} -name "*.pyc" -delete
    find {{ src_path }} -type d -name __pycache__ -delete

build-dirs:
    mkdir -p {{ build_path }} {{ coverage_path }}

setup: clean
    uv sync --locked

# Add a dependency, e.g. just add requests or just add --dev pytest-xdist
add *args:
    uv add {{ args }}

# Update uv.lock, e.g. just lock --upgrade
lock *args:
    uv lock {{ args }}

format:
    uv run ruff check --fix {{ src_path }}
    uv run ruff format {{ src_path }}

lint:
    uv run ruff check {{ src_path }}
    uv run ruff format --check {{ src_path }}

alias ruff := lint

unittest: build-dirs
    uv run pytest {{ src_path }} --cov
    uv run coverage html

# Fail if uv.lock uses a package index other than PyPI. Prints line numbers rather
# than URLs, so a private registry's hostname doesn't end up in public CI logs.
check-lock:
    #!/usr/bin/env bash
    set -euo pipefail
    bad=$(grep -noE 'https?://[^/"]+' uv.lock | grep -vE ':https://(pypi\.org|files\.pythonhosted\.org)$' | cut -d: -f1 | paste -sd, - || true)
    if [ -n "$bad" ]; then
        echo "uv.lock uses a package index other than PyPI on lines $bad; relock with: just lock" >&2
        exit 1
    fi

test: check-lock unittest lint

build:
    rm -rf {{ lambda_package_path }} {{ lambda_artifact_zip }}
    mkdir -p {{ lambda_package_path }}
    uv export --locked --no-dev --no-editable --no-hashes --quiet --output-file {{ lambda_requirements }}
    uv pip install \
        --quiet \
        --no-installer-metadata \
        --no-compile-bytecode \
        --python {{ lambda_python }} \
        --python-platform {{ lambda_platform }} \
        --target {{ lambda_package_path }} \
        --requirement {{ lambda_requirements }}
    find {{ lambda_package_path }}/{{ project_name }}/ -type d -name tests | xargs rm -rf
    rm -f {{ lambda_package_path }}/{{ project_name }}/settings/local.py
    cd {{ lambda_package_path }} && zip -q -r {{ lambda_artifact_zip }} .
