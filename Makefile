PYTHON ?= python3

.PHONY: fetch-naics fetch-concordance fetch-epa build-napcs build-psc prepare-data train calibrate evaluate predict run-tests

fetch-naics:
	$(PYTHON) data_sources/fetch_naics_2022.py

fetch-concordance:
	$(PYTHON) data_sources/fetch_naics_concordance.py

fetch-epa:
	$(PYTHON) data_sources/fetch_epa_factors.py

build-napcs:
	$(PYTHON) data_sources/build_napcs_seed_data.py

build-psc:
	$(PYTHON) data_sources/build_psc_seed_data.py

prepare-data:
	$(PYTHON) training/prepare_training_data.py

train:
	$(PYTHON) training/train_baseline.py

calibrate:
	$(PYTHON) training/calibrate_model.py

evaluate:
	$(PYTHON) training/evaluate_model.py

predict:
	$(PYTHON) inference/predict.py --text "AWS EC2 Reserved Instance monthly" --vendor "AWS" --amount 1240

run-tests:
	$(PYTHON) -m pytest -q
