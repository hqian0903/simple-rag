# Onset of Synchronization in Large Networks of Coupled Oscillators

> Demonstration report based on the repository's manually verified benchmark
> annotation. Page numbers refer to the PDF file used for annotation.

## Research question

What determines the transition from incoherence to coherence in a large,
heterogeneous network of phase oscillators, and when does degree-based
mean-field theory fail?

## System type

Network-coupled nonlinear phase oscillators (Kuramoto dynamics).

## State variables

- **theta_n** (node; p. 2): phase of oscillator `n`.
- **omega_n** (node parameter; p. 2): natural frequency of oscillator `n`.

## Network representation

- Types: undirected, unweighted, static.
- Construction: the analysis permits an arbitrary network satisfying the
  paper's high-degree approximation conditions.
- **A** (adjacency matrix; p. 2): `A_nm` determines whether oscillator `n`
  receives coupling from oscillator `m`.

## Governing equations

### Network Kuramoto dynamics

`d theta_n / dt = omega_n + k sum_m A_nm sin(theta_m - theta_n)` (p. 2)

- Type: network-coupled ordinary differential equation.
- Parameters: coupling strength `k`, frequencies `omega_n`.
- Network operator: adjacency matrix `A`.
- Used for: analyzing the onset of collective synchronization.

### Local order parameter

`r_n exp(i psi_n) = sum_m A_nm <exp(i theta_m)>_t` (p. 2)

- Meaning: the time-averaged coherent field experienced by node `n`.
- Used for: constructing the self-consistent theory.

### Critical coupling

`k_c = k_0 / lambda`, where `k_0 = 2 / (pi g(0))` (pp. 3–4)

- `lambda`: largest eigenvalue of `A`.
- `g(0)`: natural-frequency density at zero.
- Used for: predicting the instability threshold of the incoherent state.

## Methods

- **Time-averaged self-consistency** (pp. 2–3): separates locked and drifting
  oscillators and derives equations for local order parameters.
- **Spectral perturbation theory** (pp. 4–5): expands near onset using the
  leading adjacency eigenvalue and eigenvector.
- **Degree mean-field approximation** (pp. 5–6): replaces detailed spectral
  information with degree-distribution moments.
- **Linear stability analysis** (pp. 9–10): studies instability of incoherence
  and finite-size corrections.
- **Numerical simulation** (pp. 6–8): compares predictions on synthetic
  networks with uniform and power-law degree distributions.

## Topology-dynamics relationships

- **Largest adjacency eigenvalue → synchronization threshold** (pp. 3–4):
  `k_c` decreases as the spectral radius increases under the stated
  approximation conditions.
- **Leading-eigenvector localization → approximation quality** (pp. 4–5):
  localized eigenvectors reduce the reliability of perturbative global-order
  parameter formulas.
- **Degree heterogeneity → mean-field error** (pp. 7–8): degree-moment theory
  can underestimate the critical coupling in heterogeneous networks.

## Results

- The onset of coherence is controlled by the largest adjacency eigenvalue
  under the paper's high-degree conditions (pp. 4, 11).
- The time-averaged theory is the most accurate tested description, but it
  requires detailed adjacency and frequency information (p. 11).
- Finite-size fluctuations associated with low-degree nodes shift the observed
  transition toward stronger coupling (pp. 10–11).

## Assumptions and limitations

- The main derivation uses an undirected network and an even, unimodal natural-
  frequency distribution.
- The approximation works best when nodes have sufficiently many locked
  neighbors.
- Some predictions require the full adjacency matrix and individual oscillator
  frequencies.
- Strong localization of the leading eigenvector can degrade perturbative
  estimates.

## Plain-language summary

The paper shows that synchronization is governed not just by average degree but
by a specific spectral property of the whole network. This provides a direct
bridge between network topology and a macroscopic dynamical transition.

