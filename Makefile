-include .env
export

.PHONY: install resolve daily own transform test all pull push

install:
	pip install -r requirements.txt && pip install -e .

resolve:      ## resolve @handles in config/channels.yaml to channel IDs
	python -m ytpipe.cli resolve

daily:        ## public data: channels, new uploads, stats snapshot
	python -m ytpipe.cli daily

own:          ## your channel's private analytics
	python -m ytpipe.cli own

transform:    ## build the warehouse
	cd dbt && dbt seed --profiles-dir . && dbt build --profiles-dir .

test:
	pytest -q

all: daily own transform

# Sync with the GCS bucket the GitHub Action writes to (set GCS_BUCKET in .env)
pull:
	gcloud storage rsync -r gs://$(GCS_BUCKET)/raw data/raw

push:
	gcloud storage rsync -r data/raw gs://$(GCS_BUCKET)/raw
