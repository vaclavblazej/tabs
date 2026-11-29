#!/usr/bin/env bash

if [ $# -ne 0 ]; then
    echo "usage: $0"
    exit
fi

uv run --no-project --with-requirements requirements.txt python -B latex.py
cd latex
latexmk -pdf main.tex
