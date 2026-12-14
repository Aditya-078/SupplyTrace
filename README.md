# SupplyTrace

### Intelligent Multi-Document Investigation System for Pharmaceutical Supply Chain Intelligence

**Author:** Aditya Pawar
**Programme:** M.Sc. Applied Data Science and AI
**University:** SRH University Heidelberg
**Module:** Natural Language Processing
**Submission:** December 2026

---

## 1. Project Overview

SupplyTrace is an evidence-oriented NLP investigation system designed to retrieve, connect and verify pharmaceutical supply chain information across heterogeneous FDA data sources.

Unlike a conventional chatbot or basic Retrieval-Augmented Generation (RAG) application, SupplyTrace combines classical information retrieval, transformer-based NLP, structured knowledge extraction, multi-step investigation and source-level verification.

The system uses structured and extractive answer synthesis rather than unrestricted generative language modelling.

### Key Features

- Multi-format document ingestion and provenance tracking
- Automatic document classification
- Exact and near-duplicate detection
- Hybrid pharmaceutical named entity recognition
- Relationship extraction with traceable evidence
- BM25 lexical retrieval implemented from scratch
- Transformer-based semantic retrieval
- Hybrid retrieval using Reciprocal Rank Fusion
- Fine-tuned DistilBERT query intent classification
- Adaptive retrieval and temporal filtering
- Multi-step investigation with intermediate evidence
- Natural Language Inference and conflict analysis
- Source-level claim and association verification
- Unsupported-query and insufficient-evidence handling
- Incremental document processing
- Interactive Streamlit research dashboard

---

## 2. System Architecture

### Offline Processing

```mermaid
flowchart TD
    A[FDA JSON and PDF Sources] --> B[Document Ingestion]
    B --> C[Metadata and Provenance]
    C --> D[Duplicate Detection and Classification]
    D --> E[SQLite Document Storage]
    E --> F[Named Entity Recognition]
    F --> G[Relationship Extraction]
    E --> H[BM25 Inverted Index]
    E --> I[Document Chunking]
    I --> J[MiniLM Embeddings]
    G --> K[Structured Knowledge]
    H --> L[Retrieval Infrastructure]
    J --> L
    K --> L
```

### Online Investigation

```mermaid
flowchart TD
    A[User Query] --> B[DistilBERT Intent Classification]
    B --> C[Adaptive Routing]
    C --> D[BM25 Retrieval]
    C --> E[Semantic and Hybrid Retrieval]
    C --> F[Structured and Temporal Retrieval]
    C --> G[Multi-Step Investigation]
    C --> H[Unsupported Query Handling]
    D --> I[Evidence Synthesis]
    E --> I
    F --> I
    G --> I
    I --> J[Source and Association Verification]
    J --> K[NLI and Conflict Analysis where applicable]
    K --> L[Traceable Investigation Result]
```

Verification mechanisms are selected according to the investigation type. Not every retrieved passage undergoes every verification procedure.

---

## 3. Dataset

The evaluation corpus consists of three FDA source types represented in two physical file formats.

| Source | Format | Records |
|---|---|---:|
| FDA Drug Recalls | JSON | 18,205 |
| FDA Drug Shortages | JSON | 1,596 |
| FDA Regulatory Report | PDF | 1 |
| **Total** | | **19,802** |

After exact duplicate detection, the searchable corpus contains 19,801 unique documents.

### Original Data Sources

- [FDA Drug Recalls](https://open.fda.gov/apis/drug/enforcement/)
- [FDA Drug Shortages](https://open.fda.gov/apis/drug/drugshortages/)
- [FDA Drug Shortages Report](https://www.fda.gov/media/193637/download)

### Expected Raw Dataset Structure

```text
data/raw/
├── json/
│   ├── drug_recalls.json
│   └── drug_shortages.json
└── pdf/
    └── fda_drug_shortages_report_2025.pdf
```

The ingestion pipeline additionally supports CSV, TSV, HTML and plain text.

Original FDA records are preserved in document metadata to support provenance and deterministic verification.

The raw dataset snapshots are excluded from Git version control and must be obtained separately for full reconstruction.

The public APIs are continuously updated. Newly downloaded data may differ from the original experimental corpus. Exact benchmark reproduction therefore requires the original snapshots or the corresponding processed database.

---

## 4. Models and Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Knowledge storage | SQLite |
| Document parsing | PyMuPDF, BeautifulSoup |
| Classical NLP | TF-IDF, Scikit-learn |
| Classification baseline | Logistic Regression |
| Named entity recognition | spaCy en_core_web_sm |
| Domain extraction | Dictionaries and regular expressions |
| Lexical retrieval | Custom BM25 implementation |
| Semantic retrieval | all-MiniLM-L6-v2 |
| Query intent classification | Fine-tuned distilbert-base-uncased |
| Hybrid retrieval | Reciprocal Rank Fusion |
| Natural Language Inference | cross-encoder/nli-deberta-v3-small |
| Deep learning framework | PyTorch, Hugging Face Transformers |
| Numerical processing | NumPy, Pandas |
| Application | Streamlit |
| Visualisation | Plotly |

DistilBERT was fine-tuned locally for six query intent categories.

MiniLM and DeBERTa are used as pretrained models without additional pharmaceutical-domain fine-tuning.

---

## 5. Installation

### Prerequisites

- Python
- Git
- Sufficient disk space for the processed corpus and model files
- Internet access for initial pretrained model downloads
- NVIDIA GPU with compatible CUDA-enabled PyTorch recommended for reproducing transformer experiments

Development and transformer training were conducted on a laptop equipped with an NVIDIA RTX 3070 Ti GPU with 8 GB VRAM.

### Clone Repository

```bash
git clone https://github.com/Aditya-078/SupplyTrace.git
cd SupplyTrace
```

Repository access must be granted if the repository is private.

### Create Virtual Environment

```bash
python -m venv .venv
```

Windows Git Bash:

```bash
source .venv/Scripts/activate
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Linux or macOS:

```bash
source .venv/bin/activate
```

### Install Dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

Install a compatible PyTorch distribution for the target hardware if required.

See the official PyTorch installation instructions:

https://pytorch.org/get-started/locally/

---

## 6. Runtime Artifacts

Large generated artifacts are intentionally excluded from Git version control.

The following files are required to reproduce the prepared runtime environment:

```text
data/processed/
├── supplytrace.db
├── company_dictionary.json
├── drug_dictionary.json
└── embeddings/
    ├── embeddings.npy
    ├── chunk_ids.json
    └── manifest.json

models/
├── document_classifier_baseline.joblib
├── document_classifier_cleaned.joblib
├── intent_baseline.joblib
└── intent_distilbert/
    ├── config.json
    ├── model.safetensors
    ├── tokenizer.json
    └── tokenizer_config.json
```

The dictionaries are included in the repository.

The database, embedding index and trained model artifacts must be supplied separately and extracted into their corresponding directories.

The prepared runtime artifacts occupy approximately 730 MiB before compression.

MiniLM and DeBERTa pretrained weights must also be available through the Hugging Face model cache.

If these models are not already cached, download them before launching the application:

```bash
python -c "from sentence_transformers import SentenceTransformer, CrossEncoder; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2'); CrossEncoder('cross-encoder/nli-deberta-v3-small')"
```

The runtime artifacts and original dataset snapshots are necessary for exact experimental reproduction.

---

## 7. Running the Application

After installing dependencies and restoring the runtime artifacts:

```bash
python -m streamlit run app.py
```

Open the local Streamlit address displayed in the terminal, typically:

http://localhost:8501

The application provides investigation, document management, retrieval comparison, evidence inspection and experimental evaluation interfaces.

### Master Research Dashboard

The master dashboard contains nine research workspaces covering:

1. System overview
2. Data intelligence
3. Classification performance
4. Retrieval performance
5. End-to-end benchmark evaluation
6. Reasoning and verification
7. Live investigation
8. Resource optimisation
9. Experimental archive

---

## 8. Example Investigation Queries

### Exact Lookup

```text
Find recall D-0232-2019.
```

### Relationship Search

```text
What was the reason for recall D-0232-2019?
```

### Temporal Search

```text
Find recalls published between 2018 and 2020.
```

### Semantic Search

```text
How does the FDA prevent drug shortages?
```

### Multi-Step Investigation

```text
Find recalls and shortages associated with Etomidate Injection.
```

### Unsupported Query

```text
What is the area of a triangle?
```

The system supports specific investigation patterns rather than unrestricted natural-language reasoning.

Associations between recalls and shortages do not establish causation.

---

## 9. Experimental Results

### Corpus and Knowledge Extraction

| Metric | Result |
|---|---:|
| Total document records | 19,802 |
| Unique documents | 19,801 |
| Extracted entity mentions | 592,872 |
| Extracted relationships | 215,228 |
| Relationship types | 16 |
| Valid text-derived relationship evidence spans | 62,165 |
| Semantic chunks | 37,456 |
| Embedding dimensions | 384 |
| BM25 vocabulary size | 171,909 |

Extraction counts measure coverage, not independently annotated extraction accuracy.

### Query Intent Classification

The intent dataset contains 600 synthetic queries across six classes and 120 templates.

Training, validation and testing use template-group splitting.

| Model | Test Accuracy | Macro F1 |
|---|---:|---:|
| Rule-based | 55.56% | 47.22% |
| TF-IDF + Logistic Regression | 84.44% | 83.17% |
| Fine-tuned DistilBERT | 95.56% | 95.48% |

Results are based on a held-out test set of 90 queries.

The synthetic dataset and possible paraphrase overlap limit conclusions about generalisation to unrestricted real-world queries.

### Retrieval Ablation

Three retrieval methods were evaluated on 40 queries at five retrieval depths, producing 600 retrieval executions.

Results at K = 5:

| Method | Precision | Recall | Macro F1 | Mean Latency |
|---|---:|---:|---:|---:|
| BM25 | 18.00% | 76.48% | 26.74% | 24.88 ms |
| Semantic | 14.50% | 28.90% | 13.19% | 14.40 ms |
| Hybrid RRF | 21.50% | 60.68% | 23.62% | 48.43 ms |

BM25 achieved the highest recall and macro F1 at K = 5, while hybrid retrieval achieved the highest precision.

Hybrid retrieval achieved higher recall at larger retrieval depths.

### Frozen End-to-End Benchmark

The benchmark contains 60 investigation queries, with reference evidence established before prediction generation.

| Metric | Result |
|---|---:|
| Successful executions | 60/60 |
| Routing accuracy | 83.33% |
| Macro evidence precision | 72.80% |
| Macro evidence recall | 77.79% |
| Macro evidence F1 | 65.10% |
| Strict answer accuracy | 61.67% |
| Partial-credit answer score | 70.83% |
| Correct or partially correct answers | 80.00% |
| Strict abstention accuracy | 90.00% |
| Mean query latency | 142.81 ms |

Evidence metrics are calculated over the 50 positive-evidence queries. Answer-quality metrics cover all 60 queries.

Answer-quality assessment was AI-assisted and developer-confirmed, rather than independently human-annotated.

The frozen results describe the evaluated system version before subsequent routing corrections. Later development improvements have not been included in a confirmed full benchmark rerun.

---

## 10. Repository Structure

```text
SupplyTrace/
├── app.py
├── README.md
├── requirements.txt
├── schema.sql
├── SupplyTrace_Development_Report.ipynb
├── .streamlit/
├── docs/
│   ├── SupplyTrace_Technical_Report.pdf
│   └── AI_Usage_Documentation.pdf
├── data/
│   ├── raw/
│   ├── processed/
│   ├── intent/
│   └── evaluation/
├── models/
└── src/
    ├── ingest.py
    ├── classification/
    ├── preprocessing/
    ├── extraction/
    ├── intent/
    ├── retrieval/
    ├── reasoning/
    ├── verification/
    ├── evaluation/
    ├── experiments/
    ├── tests/
    └── ui/
```

### Important Implementation Files

| File | Responsibility |
|---|---|
| src/ingest.py | Document ingestion and provenance |
| src/extraction/extract_entities.py | Hybrid entity recognition |
| src/extraction/extract_relationships.py | Structured relationship extraction |
| src/extraction/extract_text_relationships.py | Text-derived relationships |
| src/retrieval/indexing.py | Chunking and embedding index preparation |
| src/retrieval/bm25.py | Custom lexical retrieval |
| src/retrieval/semantic.py | Dense semantic retrieval |
| src/retrieval/hybrid.py | Reciprocal Rank Fusion |
| src/retrieval/structured.py | Structured and temporal retrieval |
| src/retrieval/adaptive.py | Query-dependent retrieval routing |
| src/intent/train_transformer.py | DistilBERT fine-tuning |
| src/reasoning/investigator.py | Multi-step investigation |
| src/reasoning/pipeline.py | End-to-end investigation orchestration |
| src/reasoning/extractive.py | Extractive evidence synthesis |
| src/reasoning/nli.py | NLI and scope-aware conflict analysis |
| src/verification/verifier.py | Claim verification |
| src/verification/associations.py | Multi-step association verification |
| src/ui/master_dashboard.py | Research and evaluation dashboard |

---

## 11. Testing and Reproducibility

The repository includes development tests, model experiments, benchmark preparation scripts, reference reviews and recorded evaluation results.

### BM25 Development Tests

```bash
python -m src.tests.test_bm25
```

### Intent Model Comparison

```bash
python -m src.intent.evaluate_models
```

### Retrieval Ablation

```bash
python -m src.evaluation.retrieval_ablation
```

### End-to-End Benchmark

```bash
python -m src.evaluation.run_benchmark
python -m src.evaluation.score_benchmark
```

Run evaluation experiments in a separate working copy because these scripts may overwrite recorded evaluation artifacts.

The benchmark runner validates the frozen benchmark and corpus fingerprints.

Re-running the benchmark against the current implementation may produce different results because subsequent routing corrections were made after the original evaluation.

### Recorded Evaluation Artifacts

| File | Contents |
|---|---|
| data/evaluation/benchmark.json | Frozen evaluation queries and reference answers |
| data/evaluation/benchmark_manifest.json | Benchmark and corpus fingerprints |
| data/evaluation/benchmark_predictions.json | Recorded investigation outputs |
| data/evaluation/independent_results.json | Final benchmark metrics |
| data/evaluation/retrieval_ablation_results.json | Retrieval comparison results |
| data/evaluation/answer_quality_assessment.json | Answer-quality assessments |
| data/evaluation/answer_quality_review_final.md | Detailed answer review |
| data/evaluation/reference_review.json | Reference validation documentation |
| data/evaluation/verification_results.json | Claim verification development tests |
| data/evaluation/nli_results.json | NLI development experiments |
| data/evaluation/association_results.json | Association verification tests |
| data/evaluation/pipeline_conflict_results.json | Conflict analysis experiments |

The development notebook documents implementation stages and experimental findings.

The recorded evaluation artifacts should be preserved when reproducing experiments.

---

## 12. Limitations and Future Work

- The evaluation corpus is restricted to selected US FDA sources.
- The intent classification dataset is synthetic and AI-assisted.
- Entity and relationship extraction coverage does not establish extraction accuracy.
- Near-duplicate candidates require further validation.
- Semantic similarity does not guarantee factual equivalence.
- Temporal retrieval may return incomplete evidence because of retrieval-depth restrictions.
- Drug and company alias resolution remains limited.
- Multi-step investigation supports predefined decomposition patterns.
- Extractive synthesis may miss relevant information or select incomplete passages.
- NLI confidence thresholds are heuristic rather than calibrated.
- Conflict detection lacks a dedicated independently annotated benchmark.
- Benchmark references and answer assessments lack independent expert annotation.
- Incremental processing does not fully track extractor-version changes.
- Near-duplicate detection is not fully integrated into live document uploads.
- Controlled experiments for chunk size, embedding model choice, approximate indexing and context length remain future work.
- Model resource comparisons and end-to-end latency measurements do not constitute controlled model-size or isolated generation-latency experiments.
- Subsequent routing improvements require a complete benchmark rerun.

SupplyTrace is an academic research prototype and is not intended for clinical or regulatory decision-making.

---

## 13. Documentation

- [Technical Report](docs/SupplyTrace_Technical_Report.pdf)
- [AI Usage Documentation](docs/AI_Usage_Documentation.pdf)
- [Development Notebook](SupplyTrace_Development_Report.ipynb)
- [Frozen Benchmark](data/evaluation/benchmark.json)
- [Final Evaluation Results](data/evaluation/independent_results.json)
- [Retrieval Ablation Results](data/evaluation/retrieval_ablation_results.json)

---

## 14. AI Usage Declaration

SupplyTrace was developed with substantial AI assistance for implementation, debugging, research discussions, synthetic query generation, test generation and evaluation support.

The author contributed strategic decisions, architectural discussions, critical questioning, method selection, experiment execution, result inspection and implementation refinement.

Detailed AI usage and verification procedures are documented in the AI Usage Documentation.

---

## 15. Project Status

Completed academic NLP examination prototype.

The repository contains the application source code, development notebook, experimental results and technical documentation.

Large runtime artifacts and original dataset snapshots are maintained separately from Git version control.

---

## Author

**Aditya Pawar**

M.Sc. Applied Data Science and AI
SRH University Heidelberg

Natural Language Processing Examination Project — December 2026
