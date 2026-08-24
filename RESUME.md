# Resume-ready project description

## Project title

**Dynamics-on-Networks Paper Analyzer | Python, RAG, OpenAI API, Streamlit**

## Concise version

- Built a domain-specific RAG system that converts research PDFs on complex
  systems and network dynamics into structured, page-cited reports covering
  governing equations, methods, network operators, results, and limitations.
- Implemented page-aware parsing, hybrid BM25/dense retrieval, evidence
  reranking, strict JSON-schema generation, and deterministic citation
  validation; packaged the system with Streamlit, Docker, and GitHub Actions.
- Created a manually annotated benchmark of five foundational network-dynamics
  papers and an evaluation pipeline for equation, method, finding, citation,
  and schema-completeness metrics.

## One-line version

Developed an auditable scientific-paper RAG pipeline for extracting equations,
methods, and topology-dynamics relationships with page-level citations.

## Interview talking points

1. **Why domain-specific retrieval?** A single similarity query often misses
   equations or limitations, so the pipeline retrieves separately for research
   questions, methods, formulas, results, and assumptions.
2. **Why hybrid retrieval?** BM25 preserves exact mathematical terminology and
   symbols, while dense embeddings recover semantically related explanations.
3. **How is hallucination controlled?** The LLM sees a bounded evidence bundle,
   must follow a strict schema, and its page citations are checked against the
   source document.
4. **How is quality measured?** A hand-labeled gold set supports reproducible
   recall, citation, and schema-completeness measurements.
5. **What would you improve next?** Add mathematical OCR, learned reranking,
   section-aware parsing, and a broader benchmark with epidemics, diffusion,
   control, and higher-order interactions.

