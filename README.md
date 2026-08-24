# Academic Paper RAG Analyzer

A retrieval-augmented generation (RAG) pipeline for turning academic PDFs into
structured, page-cited research reports.

Instead of returning only semantically similar passages, the project runs
targeted retrieval for the parts researchers usually care about: the research
question, methodology, equations, experimental setup, results, and limitations.
It then uses an LLM with a strict JSON schema to produce both a readable Markdown
report and machine-readable JSON.

[View an example analysis](examples/restrepo_ott_hunt_2005.md) of a classic
network-synchronization paper.

## Why this project?

General-purpose PDF chat tools can produce fluent answers without showing exactly
where each claim came from. This project is designed around traceability:

- PDF text is extracted page by page.
- Every chunk retains its source filename and page number.
- Different retrieval queries are used for methods, equations, results, and
  limitations.
- The final schema requires page citations for equations, operators, methods,
  topology-dynamics links, and findings.
- Potentially damaged equations are marked for visual verification.
- A local evidence-only mode is available for private documents.

## Features

- Batch analysis of all PDF files in a directory
- Page-aware chunking with configurable overlap
- Local embeddings using Sentence Transformers
- Hybrid BM25 + dense retrieval for terminology and semantic matching
- Lightweight page-diversity reranking
- Deterministic page-citation validation
- Heuristic detection of equation-like text
- Structured LLM output validated with JSON Schema
- Markdown and JSON report generation
- Evidence-only mode that does not call an LLM
- Interactive Streamlit interface with report and evidence downloads
- Docker packaging and automated GitHub Actions tests
- Configurable embedding model, LLM model, chunk size, overlap, and retrieval depth

## Architecture

```text
PDF files
   |
   v
Page-level text extraction (pypdf)
   |
   v
Overlapping chunks with source metadata
   |
   v
Sentence Transformer embeddings
   |
   +--> research-question retrieval
   +--> methods retrieval
   +--> formula retrieval + equation heuristics
   +--> results retrieval
   +--> limitations retrieval
   |
   v
Grounded evidence bundle
   |
   v
OpenAI Responses API + strict JSON Schema
   |
   +--> Markdown report
   +--> JSON report
```

### Code layout

```text
simple-rag/
├── network_rag/
│   ├── analysis.py       # grounded prompt and structured LLM call
│   ├── cli.py            # command-line orchestration
│   ├── models.py         # shared data models
│   ├── parsing.py        # page-aware PDF parsing and chunking
│   ├── reporting.py      # Markdown report rendering
│   ├── retrieval.py      # embeddings, targeted retrieval, equation hints
│   ├── schemas.py        # strict dynamics-on-networks JSON schema
│   └── validation.py     # deterministic citation-page checks
├── annotations/          # manually labeled benchmark
├── examples/             # example research-paper analysis
├── tests/                # unit tests
├── app.py                # interactive Streamlit demo
├── Dockerfile            # reproducible container image
├── evaluate.py           # benchmark evaluator
└── rag.py                # backward-compatible entry point
```

For a resume-ready summary and interview talking points, see
[`RESUME.md`](RESUME.md).

## Report structure

Each generated report contains:

1. Paper title
2. Research question
3. Dynamical-system type and state variables
4. Network type, construction, adjacency/Laplacian operators, and source pages
5. Governing equations, coupling terms, parameters, and visual-check flags
6. Stability, bifurcation, spectral, mean-field, and numerical methods
7. Explicit topology-dynamics relationships
8. Collective phenomena and critical thresholds
9. Main findings, assumptions, and limitations
10. Plain-language summary

Example excerpt:

```markdown
## Governing equations
- `dtheta_i/dt = omega_i + K sum_j A_ij sin(theta_j-theta_i)` (p. 4)
  - Network operator: adjacency matrix `A`
  - Used for: synchronization-onset analysis

## Topology-dynamics relationships
- **largest eigenvalue of A -> critical coupling** (p. 7):
  increasing the spectral radius lowers the predicted synchronization threshold.
```

The model is instructed not to invent missing methods, equations, numerical
values, or citations. Page citations improve auditability, but they should still
be checked before the output is used in formal research.

## Requirements

- Python 3.10 or newer
- An OpenAI API key for full report generation
- Internet access on first run to download the embedding model

## Installation

```bash
git clone https://github.com/hqian0903/simple-rag.git
cd simple-rag

python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
```

## Configuration

Set the API key as an environment variable. Do not put it directly in the code
or commit it to Git.

PowerShell:

```powershell
$env:OPENAI_API_KEY="your-api-key"
```

macOS/Linux:

```bash
export OPENAI_API_KEY="your-api-key"
```

## Usage

### Interactive Web app

Start the Streamlit interface:

```bash
streamlit run app.py
```

Open the local URL shown in the terminal, upload a PDF, adjust retrieval
settings, and click **Analyze paper**. The interface displays the generated
report and lets you download the Markdown, structured JSON, and retrieved
evidence. The API key field is optional when `OPENAI_API_KEY` is already set.

For a local-only demonstration, enable **Evidence-only mode**; this exercises
parsing and retrieval without calling an LLM.

### Command line

Create a `data/` directory and add one or more PDF papers:

```text
simple-rag/
├── data/
│   ├── paper-a.pdf
│   └── paper-b.pdf
├── rag.py
└── requirements.txt
```

Generate a report for every PDF:

```bash
python rag.py --data data --discipline "economics"
```

Reports are written to `reports/`:

```text
reports/
├── paper-a.md
├── paper-a.json
├── paper-b.md
└── paper-b.json
```

### Local evidence-only mode

Use this mode when documents are private or when you want to inspect retrieval
quality before calling an LLM:

```bash
python rag.py --data data --evidence-only
```

It generates `*.evidence.json` files locally and does not send retrieved text to
the OpenAI API.

### CLI options

| Option | Default | Description |
|---|---:|---|
| `--data` | `data` | Directory containing PDF files |
| `--output` | `reports` | Directory for generated reports |
| `--discipline` | paper's field | Academic field supplied to the analyzer |
| `--embedding-model` | `all-MiniLM-L6-v2` | Sentence Transformer model |
| `--llm-model` | `gpt-5-mini` | OpenAI model used for report generation |
| `--chunk-size` | `450` | Approximate words per chunk |
| `--overlap` | `80` | Overlapping words between adjacent chunks |
| `--top-k` | `5` | Retrieved chunks per analysis category |
| `--dense-weight` | `0.65` | Dense-score weight in hybrid retrieval |
| `--evidence-only` | disabled | Skip LLM analysis and save local evidence |

## Output files

The Markdown output is intended for readers. The JSON output is intended for
downstream processing, comparison across papers, dashboards, or evaluation.

The JSON schema includes:

```json
{
  "title": "...",
  "research_question": "...",
  "system_type": "network-coupled phase oscillators",
  "state_variables": [
    {"symbol": "theta_i", "meaning": "phase of node i", "scope": "node", "pages": [4]}
  ],
  "network_representation": {
    "network_type": ["undirected", "unweighted"],
    "construction": "...",
    "operators": [
      {"symbol": "A", "operator_type": "adjacency matrix", "meaning": "...", "pages": [4]}
    ]
  },
  "governing_equations": [
    {
      "label": "network Kuramoto model",
      "expression": "...",
      "equation_type": "network-coupled ODE",
      "meaning": "...",
      "state_variables": ["theta_i"],
      "parameters": ["K", "omega_i"],
      "network_operators": ["A"],
      "used_for": "synchronization onset",
      "pages": [4],
      "needs_visual_check": false
    }
  ],
  "methods": [
    {"name": "...", "description": "...", "pages": [4, 5]}
  ],
  "topology_dynamics_links": [
    {
      "topological_quantity": "largest eigenvalue of A",
      "dynamical_quantity": "critical coupling",
      "relationship": "...",
      "pages": [7]
    }
  ],
  "phenomena": ["synchronization transition"],
  "results": [
    {"finding": "...", "value": "...", "pages": [12]}
  ],
  "assumptions": ["..."],
  "limitations": ["..."],
  "plain_language_summary": "..."
}
```

## Evaluation

The repository includes a manually annotated benchmark covering five foundational
dynamics-on-networks papers. The gold set records governing equations, network
operators, methods, findings, assumptions, and source pages.

Generate reports whose filenames match the benchmark IDs, then run:

```bash
python evaluate.py \
  --gold annotations/classic_network_dynamics_annotations.json \
  --predictions reports \
  --output evaluation_results.json
```

The evaluator reports:

- Equation recall
- Method recall
- Finding recall
- Citation-page precision, recall, and F1
- Output-schema completeness

The current matching metric uses normalized token overlap. It is intentionally
simple and reproducible; future versions should add human review and semantic
entailment scoring. A high score does not prove that a generated interpretation
is scientifically correct.

Run the unit tests locally:

```bash
python -m unittest discover -s tests -v
```

Tests also run automatically on pushes and pull requests through GitHub Actions.

## Docker

Build the image:

```bash
docker build -t dynamics-network-rag .
```

Run the Web app:

```bash
docker run --rm -p 8501:8501 \
  -e OPENAI_API_KEY="your-api-key" \
  dynamics-network-rag
```

Then open `http://localhost:8501`. The first analysis may take longer while the
Sentence Transformer model is downloaded. Omit the API-key environment variable
when using evidence-only mode.

## Known limitations

- `pypdf` may extract text in the wrong order from multi-column layouts.
- Scanned PDFs require OCR before they can be analyzed.
- Complex mathematical notation may lose symbols, superscripts, or layout.
- Formula detection is heuristic and is not a replacement for mathematical OCR.
- Semantic retrieval can miss evidence that uses unusual terminology.
- Page citations show where evidence was retrieved, but do not guarantee that
  every generated interpretation is correct.
- Page-diversity reranking is lightweight; it is not a learned cross-encoder.
- The current implementation has no persistent vector database.
- The benchmark is small and synchronization-heavy, and therefore should not be
  treated as a comprehensive evaluation of network dynamics.

## Privacy and cost

Full analysis sends only the retrieved evidence chunks—not necessarily the
entire paper—to the configured OpenAI API. API usage may incur cost. Review the
data policy that applies to your account and avoid sending confidential material
without authorization.

Use `--evidence-only` for a fully local retrieval workflow.

## Roadmap

- Cross-encoder reranking and retrieval ablation experiments
- Section-aware parsing for common academic-paper layouts
- Mathematical OCR for higher-fidelity LaTeX extraction
- Multi-paper comparison and literature-review synthesis
- Interactive PDF page preview beside extracted claims
- A larger benchmark spanning synchronization, epidemics, diffusion, and control

## Responsible use

This tool assists literature review; it does not replace reading the original
paper. Verify equations, numerical results, and citations against the PDF before
using them in academic work.

## License

No license has been selected yet. Add an open-source license before inviting
external reuse or contributions.
