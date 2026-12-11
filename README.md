# SupplyTrace

### Intelligent Multi-Document Investigation System for Pharmaceutical Supply Chain Intelligence

An NLP examination project designed to investigate pharmaceutical supply chain information across heterogeneous FDA data sources, connect evidence, identify contradictions and generate reliable, traceable answers.

## Project Objectives

- Intelligent document processing and classification
- Pharmaceutical entity and relationship extraction
- Adaptive lexical, semantic and relational retrieval
- Multi-document investigation and reasoning
- Contradiction detection and evidence verification
- Explainable and traceable answer generation

## Technology Stack

Python · SQLite · spaCy · Scikit-learn · PyMuPDF · NumPy

## Dataset

| Source | Format | Records |
|---|---|---:|
| FDA Drug Recalls | JSON | 18,205 |
| FDA Drug Shortages | JSON | 1,596 |
| FDA Regulatory Report | PDF | 1 |
| Total | | 19,802 |

All data originates from publicly available FDA sources.

## Current Implementation

- [x] Document ingestion and metadata management
- [x] Exact duplicate detection
- [x] TF-IDF and Logistic Regression classification baseline
- [x] Hybrid Named Entity Recognition
- [x] Relationship extraction and evidence alignment
- [x] SQLite knowledge storage
- [x] BM25 retrieval implemented from scratch
- [ ] Transformer-based semantic retrieval
- [ ] Relationship-oriented retrieval
- [ ] Adaptive retrieval and rank fusion
- [ ] Near-duplicate detection
- [ ] Fully incremental processing
- [ ] Transformer fine-tuning
- [ ] Multi-step investigation
- [ ] Contradiction detection
- [ ] Self-evaluating answer generation
- [ ] Independent evaluation and resource optimisation
- [ ] Interactive application interface

## Experimental Results

| Metric | Result |
|---|---:|
| Nonduplicate documents | 19,801 |
| Extracted entity mentions | 592,872 |
| Relationship records | 215,228 |
| Relationship types | 16 |
| Valid relationship evidence spans | 62,165 |
| BM25 vocabulary size | 171,909 |
| Total indexed tokens | 2,626,327 |
| BM25 index construction time | 1.996 seconds |

These results represent development-stage experiments, not final independently evaluated system performance.

## Project Structure

- `data/` — Raw and processed datasets
- `models/` — Trained model artefacts
- `src/ingest.py` — Document ingestion pipeline
- `src/classification/` — Document classification
- `src/extraction/` — Entity and relationship extraction
- `src/retrieval/` — Retrieval algorithms
- `src/reasoning/` — Multi-document reasoning
- `src/verification/` — Evidence and answer verification
- `schema.sql` — Initial database schema
- `requirements.txt` — Python dependencies

## Data Sources

- [FDA Drug Recalls](https://open.fda.gov/apis/drug/enforcement/)
- [FDA Drug Shortages](https://open.fda.gov/apis/drug/drugshortages/)
- [FDA Drug Shortages Report](https://www.fda.gov/media/193637/download)

## Development Status

Active development — academic NLP examination project.

Raw datasets, generated databases and trained model artefacts are excluded from version control. Complete data reconstruction and reproducibility instructions will be added before final submission.

## Author

Aditya Pawar

M.Sc. Applied Data Science and AI — SRH University Heidelberg
