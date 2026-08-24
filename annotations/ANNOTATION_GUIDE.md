# Annotation Guide

This folder contains a small expert-oriented gold set for evaluating a
dynamics-on-networks paper analyzer.

## What is annotated

- The research question
- Network construction and network operators
- Governing or canonical equations
- Variable definitions and the role of topology
- Analytical and numerical methods
- Key topology-dynamics findings
- Assumptions and limitations
- One-based source PDF pages

## Evidence policy

An annotation should be included only when it is explicitly supported by the
paper. Interpretive statements are allowed only in the `purpose`,
`network_role`, or limitation fields and must be conservative.

Equations are normalized into readable plain text. They are not verbatim OCR
transcriptions. The `needs_visual_check` field identifies cases in which the
source should be visually inspected before equation-level scoring.

## Suggested evaluation tasks

1. **Retrieval Recall@K**: Does the retriever return at least one annotated page?
2. **Equation recall**: Does the output identify each canonical equation family?
3. **Variable accuracy**: Are variable meanings consistent with the paper?
4. **Operator classification**: Is adjacency vs. Laplacian usage distinguished?
5. **Method classification**: Are MSF, mean-field, perturbation, and simulation
   correctly classified?
6. **Citation accuracy**: Does each extracted claim point to an annotated page?
7. **Hallucination rate**: Does the system introduce unsupported equations,
   parameters, numerical results, or conclusions?

## Important caveat

The Arenas et al. record is a review-level annotation with representative page
ranges. Before using it for exact span-level scoring, narrow each formula and
claim to a line or bounding box through a dedicated visual annotation pass.
