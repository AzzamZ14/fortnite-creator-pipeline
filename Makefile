-include .env
export
export PYTHONPATH := $(CURDIR)/src
RAW ?= ../.datastore/raw

.PHONY: install resolve daily own transform test all pull report

install:
	pip install -r requirements.txt && pip install -e .

resolve:      ## resolve @handles in config/channels.yaml to channel IDs
	python -m ytpipe.cli resolve

daily:        ## public data: channels, new uploads, stats snapshot
	python -m ytpipe.cli daily

own:          ## your channel's private analytics
	python -m ytpipe.cli own

transform:    ## build the warehouse
	cd dbt && dbt seed --profiles-dir . && dbt build --profiles-dir . --vars '{raw_dir: $(RAW)}'

test:
	pytest -q

all: daily own transform

# Daily data is collected by GitHub Actions into the repo's `data` branch.
# `make pull` brings it down into .datastore/, then `make transform` builds the warehouse from it.
pull:
	@if [ -d .datastore ]; then git -C .datastore pull -q; else git fetch -q origin data && git worktree add -q .datastore data; fi
	@echo "Pulled latest data into .datastore/"

report: pull transform
