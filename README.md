# ESG Carbon Copilot

Local 2022-NAICS classification + official Census concordance + official EPA spend-based factors for Scope 3 purchased goods and services.

## What Changed

The project now uses this runtime pipeline:

1. Extract invoice line items from the uploaded PDF.
2. Predict a **2022 NAICS** code with a trainable local scikit-learn classifier.
3. Map that predicted **2022 NAICS** code to **2017 NAICS** using the official Census concordance.
4. Join the mapped **2017 NAICS** code to the official EPA Supply Chain GHG factor CSV.
5. Compute emissions deterministically:

```text
emissions_kg_co2e = amount_usd * factor_kg_co2e_per_2022_usd
```

The model only predicts:

```text
description text -> 2022 NAICS code
```

It does **not** predict factors, emissions, carbon credits, or totals.

## Why 2022 NAICS Is Canonical

- **2022 NAICS** is the current Census taxonomy and is the canonical label for the classifier.
- The current EPA factor CSV is still keyed on **2017 NAICS**, so the app must map 2022 -> 2017 before factor lookup.
- Both codes are persisted in the pipeline:
  - `predicted_naics_2022`
  - `mapped_naics_2017`

## Official Source Files

These are the source files and pages the refactor is built around:

- Census NAICS home: <https://www.census.gov/naics/>
- Official 2022 NAICS structure workbook: <https://www.census.gov/naics/2022NAICS/2022_NAICS_Structure.xlsx>
- Official 2022 -> 2017 concordance: <https://www.census.gov/naics/concordances/2022_to_2017_NAICS.xlsx>
- Census concordances page: <https://www.census.gov/naics/concordances/concordances.html>
- Official EPA factor CSV: <https://pasteur.epa.gov/uploads/10.23719/1531143/SupplyChainGHGEmissionFactors_v1.3.0_NAICS_CO2e_USD2022.csv>
- EPA methodology note: <https://pasteur.epa.gov/uploads/10.23719/1531143/documents/Aboutv1.3SupplyChainGHGEmissionFactors.docx>
- Census NAPCS workbook source: <https://www2.census.gov/programs-surveys/economic-census/technical-documentation/product-codes-descriptions/NAPCS_Codes_Descriptions.xlsx>
- PSC manual page: <https://www.acquisition.gov/content/psc-manual-april-2025.pdf>
- Structured PSC workbook used by the seed builder: <https://www.acquisition.gov/sites/default/files/manual/PSC%20April%202025.xlsx>
- USAspending API docs: <https://api.usaspending.gov/docs/endpoints>

## Repo Layout

```text
data_sources/
  fetch_naics_2022.py
  fetch_naics_concordance.py
  fetch_epa_factors.py
  fetch_training_data_usaspending.py
  build_psc_seed_data.py
  build_napcs_seed_data.py
taxonomy/
  naics_2022.csv
  naics_2022_to_2017.csv
  napcs_2022.csv
  psc_2025.csv
emissions/
  epa_factors_v1_3.csv
  factor_loader.py
  emissions_calculator.py
training/
  dataset_schema.py
  prepare_training_data.py
  train_baseline.py
  evaluate_model.py
  calibrate_model.py
  review_store.py
inference/
  preprocess.py
  predict.py
  candidate_mapper.py
data/
  final_invoice.csv
  reviewed_labels.csv
  train.csv
  val.csv
  test.csv
models/
  naics_classifier.joblib
  label_encoder.joblib
  naics_classifier_calibrated.joblib
  metadata.json
  calibration_artifacts.json
```

## Setup

Use the project virtual environment or create one:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Fetch Official Source Files

Run these exactly:

```bash
python data_sources/fetch_naics_2022.py
python data_sources/fetch_naics_concordance.py
python data_sources/fetch_epa_factors.py
python data_sources/build_napcs_seed_data.py
python data_sources/build_psc_seed_data.py
```

If a source URL changes, the scripts may fail with a download error. In that case:

1. Download the official file manually from the source page.
2. Place it in the matching folder.
3. Re-run the script or update the source URL constant in [config.py](/Users/vanshsutariya/Downloads/ESGCarbonEmission/config.py).

## Build Training Data

The project now uses one canonical dataset plus incremental reviewed corrections:

- `data/final_invoice.csv`
  - the main training source for the local classifier
- `data/reviewed_labels.csv`
  - gold labels captured from human corrections in the app and appended during retraining

Canonical schema:

```text
id,description,vendor_name,naics_2022_code,naics_2017_code,category_group,source,label_quality,split
```

Prepare the split files:

```bash
python training/prepare_training_data.py
```

This writes:

- `data/train.csv`
- `data/val.csv`
- `data/test.csv`

Legacy weak/synthetic sources are still supported as a fallback path, but they are no longer part of the default runtime training flow when `data/final_invoice.csv` is present.

## Train the Baseline Model

The baseline local classifier is:

- preprocessing:
  - lowercase
  - whitespace collapse
  - punctuation normalization
  - vendor alias normalization
- features:
  - description word n-grams
  - description character n-grams
  - vendor text n-grams
- model:
  - Logistic Regression

Train:

```bash
python training/train_baseline.py
```

Calibrate:

```bash
python training/calibrate_model.py
```

Evaluate:

```bash
python training/evaluate_model.py
```

Outputs:

- `models/naics_classifier.joblib`
- `models/label_encoder.joblib`
- `models/naics_classifier_calibrated.joblib`
- `models/metadata.json`
- `models/calibration_artifacts.json`
- `models/evaluation_metrics.json`
- `models/evaluation_report.csv`

## Run Local Inference

CLI example:

```bash
python inference/predict.py --text "AWS EC2 Reserved Instance monthly" --vendor "AWS" --amount 1240
```

Sample output:

```json
{
  "predicted_naics_2022": "518210 — Computing Infrastructure Providers, Data Processing, Web Hosting, and Related Services",
  "mapped_naics_2017": "518210 — Data Processing, Hosting, and Related Services",
  "confidence": 0.6055,
  "factor_kg_co2e_per_2022_usd": 0.093,
  "requires_review": false
}
```

## Run the App

Extraction still uses the configured LLM parser, so add an API key in `.env`:

```bash
LLM_API_KEY=your-key-here
```

Then run:

```bash
python -m flask --app web_app run --port 5050
```

Open:

```text
http://localhost:5050/upload
```

## Runtime Flow in the App

For each line item:

1. extract description text from the invoice
2. preprocess the description and vendor text
3. predict top 2022 NAICS candidates
4. map the selected 2022 code to 2017 NAICS
5. look up the EPA factor by 2017 NAICS
6. compute emissions from spend
7. show:
   - line item
   - amount
   - predicted 2022 NAICS code and title
   - mapped 2017 NAICS code and title
   - EPA factor used
   - emissions result
   - confidence
   - review/edit controls

## Human Corrections and Retraining Loop

When a user changes the predicted NAICS code in the UI:

- the correction is appended to `data/reviewed_labels.csv`
- the corrected label is marked as:
  - `source=manual`
  - `label_quality=gold`
- those reviewed rows can be folded into the next training run with:

```bash
python training/prepare_training_data.py
python training/train_baseline.py
python training/calibrate_model.py
```

## USAspending Weak Labels

The weak-label ingester is in:

- [fetch_training_data_usaspending.py](/Users/vanshsutariya/Downloads/ESGCarbonEmission/data_sources/fetch_training_data_usaspending.py)

Default command:

```bash
python data_sources/fetch_training_data_usaspending.py
```

Or pass a custom payload JSON:

```bash
python data_sources/fetch_training_data_usaspending.py --payload-file my_payload.json
```

Rows produced there are marked:

- `source=usaspending`
- `label_quality=weak`

## Tests

Run:

```bash
python -m pytest -q
```

Current unit tests cover:

- factor loading
- 2022 -> 2017 mapping behavior
- inference output shape

## Known Limitations

- Ambiguous 2022 -> 2017 concordance rows are resolved with simple rules and flagged for review.
- The starter model is trained on a very small synthetic dataset, so evaluation metrics are only a smoke-test baseline.
- The calibrated model currently falls back to `train + validation` calibration when the validation set is too small per class.
- Extraction is still LLM-based; only the classifier is local in this version.
- Weak labels from USAspending, PSC, and NAPCS are helpful seed data, not perfect truth labels.
