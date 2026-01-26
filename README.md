# Automated PROSPER–GAP Integrated Production Modeling via OpenServer

## Overview

This repository presents a **fully automated, end-to-end framework** for building, calibrating, and solving integrated **PROSPER–GAP** production models using the **OpenServer API**.

The framework formalizes **real production engineering workflows** into a deterministic and reproducible automation pipeline. It reflects **how integrated production models are actually built, validated, and maintained in industrial environments**, rather than simplified or idealized academic examples.

The implementation is demonstrated on a **small, runnable example (3 flowing wells)**, while the same logic and architecture were originally developed and applied **several years ago** on **large-scale industrial assets with hundreds of wells**.

---

## Motivation and Background

When this work was originally developed, we searched extensively for a **reproducible, end-to-end example** of automated PROSPER–GAP modeling that could be:

- executed from scratch,
- reproduced by another engineer,
- and scaled beyond toy examples.

Despite available documentation and scattered code snippets, **no public repository was found** that demonstrated a **complete, working, and reproducible workflow** covering:
- topology creation,
- data ingestion,
- pipeline matching,
- PROSPER–GAP coupling,
- and deterministic solver execution.

As a result, the solution was built internally to solve real operational problems.  
Only years later, and after validating its robustness in practice, the decision was made to **share a simplified and anonymized version** of the approach.

This repository is therefore **not a proof of concept**, but a **reproducible extract of a real industrial solution**, adapted for public sharing.

---

## Key Capabilities

- Programmatic construction of GAP surface network topology  
- Automatic creation and linking of wells, joints, pipes, and separators  
- Integration of **externally calibrated PROSPER well models**  
- Automated **pipeline correlation matching**  
  - Beggs & Brill  
  - Mukerjee–Brill  
  - Hydro-3P  
  - Petroleum Experts  
- Robust OpenServer session handling (disconnect / reconnect safe)  
- Deterministic network solving without optimization routines  
- Spreadsheet-driven configuration (no topology hard-coded in Python)

---

## Repository Structure


GAP/
├── README.md
├── requirements.txt
│
├── data/
│   └── GAP_demo_inputs_fixed_3wells_FLOWING_FIELD_SAFE.xlsx
│
├── prosper/
│   ├── Xi-022.Out
│   ├── Xi-022.Tpd
│   ├── Xi-022.vlp
│   ├── Xi-062.Out
│   ├── Xi-062.Tpd
│   ├── Xi-062.vlp
│   ├── Xi-073.Out
│   ├── Xi-073.Tpd
│   └── Xi-073.vlp
│
├── src/
│   └── run_gap_demo.py
│


## Data and Units

### Input Data (`data/`)

The demonstration workflow uses a single Excel configuration file:
GAP_demo_inputs_fixed_3wells_FLOWING_FIELD_SAFE.xlsx


All parameters are provided in **FIELD units**, fully aligned with GAP internal expectations and solver requirements.

| Parameter | Units |
|---------|------|
| Length, TVD | ft |
| Inside diameter | inches |
| Temperature | °F |
| Heat transfer coefficient | BTU/h/ft²/°F |
| Heat capacities | BTU/lb/°F |
| Rates | STB/day, MSCF/day |

This explicit unit consistency avoids hidden conversions, eliminates ambiguity, and improves transparency and reproducibility of the modeling workflow.

> In industrial deployments, the same ingestion logic can be connected to databases, historians, or field data management systems instead of Excel files.

---

## PROSPER Models (`prosper/`)

Each well is represented by an **externally calibrated PROSPER model**, stored in the `prosper/` directory:

- `.Out` → Inflow Performance Relationship (IPR)
- `.vlp` or `.Tpd` → Vertical Lift Performance (VLP)

### Design Principle

> **This framework does not modify PROSPER well models.**

All well modeling, calibration, sensitivity analysis, and validation remain **independent engineering tasks** performed in PROSPER.  
The automation layer simply **consumes validated models**, mirroring standard industrial practice and preserving model ownership and responsibility.

---

## What Is Hard-Coded (Intentionally)

Certain elements are intentionally fixed in the demonstration to ensure **deterministic behavior** and reproducibility:

| Item | Rationale |
|----|----|
| Solver optimization disabled | Focus on physical consistency rather than numerical optimization |
| Candidate correlation list | Industry-standard multiphase flow correlations |
| Matching metric (`AVALS[][2]`) | GAP internal deviation measure |
| Demo network size | Keeps the repository runnable, reviewable, and transparent |

These design choices **do not limit scalability**, but make all assumptions explicit and traceable.

---

## What Is *Not* Hard-Coded

The following elements are fully **data-driven** and controlled via input files:

- Network topology  
- Pipe geometry and thermal parameters  
- Operating conditions  
- Pipeline correlation selection  
- Well type and lift method  
- Separator pressures  

Changing the Excel input is sufficient to rebuild a **different network configuration** without modifying the Python code.



---

## Pipeline Correlation Matching

Pipeline hydraulics are calibrated automatically using the following procedure:

1. Multiple multiphase correlations are evaluated  
2. For each correlation, GAP `DOMATCH()` is executed  
3. The deviation metric (`Matching.AVALS[][2]`) is retrieved  
4. The correlation with the **minimum mismatch** is selected  
5. The selected correlation is assigned and finalized  

This approach removes subjective manual tuning and ensures consistent, auditable behavior across the entire network.

---

## Solver Behavior and Validation

The network is solved programmatically using:

GAP.SOLVENETWORK()

After convergence, the following solver diagnostics are checked:

Mass balance difference

Maximum pressure drop difference

Solver convergence flags

A successful run reports:
Differences within tolerance
confirming a stable and physically consistent solution.

## Scope and Limitations

This framework **does not replace engineering judgment**.

Simulation fidelity and solution quality depend primarily on:

- The calibration and validation quality of PROSPER well models  
- The accuracy, completeness, and representativeness of input data  

Optimization workflows (e.g., rate or pressure optimization) are **intentionally excluded** from this implementation.

The primary objective is to demonstrate **scalability, reproducibility, and transparency** in integrated production modeling — not automated decision-making or black-box optimization.

---

## Reproducibility and Industrial Relevance

The entire workflow can be executed **from scratch in a single run**, producing an identical network model given identical inputs.

This level of reproducibility is **uncommon in integrated production modeling**, where workflows are often partially manual, state-dependent, and difficult to audit.

Ensuring deterministic model construction represents a **core contribution** of this work and is critical for:

- Large-scale field development studies  
- Digital field twins  
- Automated surveillance pipelines  
- Model governance and peer review  

---



## Common Pitfalls and Lessons Learned

During the development and industrial application of this framework, several important lessons emerged:

### 1. Lift Curve Coverage Matters
Solver warnings frequently arise when operating conditions fall outside the VLP curve envelopes.

**Lesson:**  
VLP tables must be generated over sufficiently wide ranges of:
- Liquid rate  
- GOR  
- Water cut  

Automation cannot compensate for narrow or incomplete lift curve definitions.

---

### 2. Matching Is Not Calibration
Pipeline correlation matching (`DOMATCH()`) improves consistency but does **not replace proper hydraulic calibration**.

**Lesson:**  
Matching reduces residual error but assumes that geometry, roughness, and boundary conditions are physically reasonable.

---

### 3. Units Must Be Explicit
Implicit or mixed unit systems are a common source of silent modeling errors.

**Lesson:**  
All inputs are enforced in FIELD units to eliminate hidden conversions and ambiguity.

---

### 4. Solver Stability Depends on Topology
Disconnected or ambiguously linked network elements can lead to non-convergence or misleading results.

**Lesson:**  
Explicit programmatic construction of topology is more reliable than GUI-based assembly for large networks.

---

### 5. PROSPER Models Must Remain Independent
Coupling well calibration logic into automation scripts leads to fragile and opaque workflows.

**Lesson:**  
Separating well modeling (PROSPER) from network assembly (GAP) mirrors best industrial practice and improves maintainability.

---

## Why We Are Publishing This Now

This repository originates from an internal industrial project involving **more than 200 producing wells**, where manual construction and maintenance of integrated PROSPER–GAP models became operationally unsustainable.

At the time, no publicly available or vendor-supported repository existed that allowed a **fully reproducible, end-to-end reconstruction** of a GAP network directly from external data and validated well models.

Most examples were:
- GUI-driven and non-reproducible  
- Incomplete or overly simplified  
- Focused on isolated features rather than full workflows  

As a result, we were forced to design our own automation framework from first principles.

---

### Project Motivation

The original industrial drivers were practical and non-academic:

- Frequent network rebuilds due to changing well inventories  
- Scenario-based studies requiring identical starting conditions  
- Elimination of manual errors in large, evolving networks  
- The need to audit, review, and explain model behavior  

When the number of wells exceeded ~200, traditional GUI-based workflows no longer scaled.

Automation was no longer optional — it became an engineering necessity.

---

### Why This Was Not Published Earlier

This framework was initially developed **several years ago** and used exclusively in industrial settings.

It was not published earlier because:

- It was tightly coupled to proprietary datasets and internal workflows  
- The focus was on operational delivery, not dissemination  
- No suitable anonymized dataset existed at the time  

Only after extracting and generalizing the methodology — and validating that it remains applicable beyond a single asset — did public release become feasible.

---

### Why Share It at All?

We decided to publish this work because:

- We could not find a reference implementation that others could directly reproduce  
- Integrated production modeling remains opaque and difficult to audit  
- Reproducibility is rarely discussed, despite being critical at scale  

By sharing this framework, we aim to:

- Provide a concrete, executable reference implementation  
- Encourage transparent, data-driven modeling practices  
- Lower the barrier for reproducible industrial modeling  

This repository is not presented as *the* solution — but as **a working solution**, shaped by real operational constraints.

---

### A Note on Scope

The demonstration network included here (3 wells) is intentionally minimal.

However, the architecture, automation logic, and design choices are **identical** to those used in large-scale field applications with hundreds of wells.

Only the dataset size has changed — the engineering logic has not.

## What This Is NOT

This repository is intentionally **not** positioned as a generic automation toolkit, optimization engine, or black-box digital solution.

To avoid misinterpretation, it is important to clearly state what this framework does **not** attempt to do.

This framework is **NOT**:

- ❌ A replacement for PROSPER or GAP  
- ❌ A production optimizer or field-wide decision engine  
- ❌ A real-time digital twin or surveillance system  
- ❌ A GUI-based modeling workflow  
- ❌ A machine-learning–driven predictor  

No hidden heuristics, surrogate models, or AI layers are introduced.

All physical behavior originates exclusively from:
- Validated PROSPER well models  
- GAP’s native hydraulic and network solvers  

The automation layer **does not invent physics** — it only orchestrates it.

---

### What This Framework Explicitly Avoids

- Manual tuning through the GUI  
- Implicit assumptions hidden in clicks and dialogs  
- Non-repeatable modeling steps  
- Asset-specific hard-coded logic  

Every modeling decision is either:
- Data-driven  
- Explicitly scripted  
- Or deliberately fixed for determinism  

This separation is intentional and foundational.

---

## Architecture Overview

The automation workflow follows a clear, linear architecture that mirrors standard industrial practice while enforcing reproducibility.

### High-Level Data Flow

┌───────────────────────────────┐
│ Input Data (Excel / DB) │
│ │
│ - Network topology │
│ - Pipe geometry & thermal │
│ - Operating conditions │
│ - Matching targets │
└───────────────┬───────────────┘
│
▼
┌───────────────────────────────┐
│ Python Automation Layer │
│ (OpenServer API) │
│ │
│ - Item creation (WELL/PIPE) │
│ - Topology linking │
│ - Parameter assignment │
│ - Correlation matching │
└───────────────┬───────────────┘
│
▼
┌───────────────────────────────┐
│ PROSPER Models (External) │
│ │
│ - IPR (.Out) │
│ - VLP (.vlp / .Tpd) │
│ │
│ Fully calibrated and frozen │
└───────────────┬───────────────┘
│
▼
┌───────────────────────────────┐
│ GAP Network │
│ │
│ - Network assembly │
│ - Pipe matching (DOMATCH) │
│ - Solver execution │
│ - Mass balance validation │
└───────────────────────────────┘


---

### Design Principles Reflected in the Architecture

- **Single source of truth**  
  All variability originates from input data, not code changes.

- **Separation of responsibilities**  
  PROSPER handles well physics; GAP handles network physics; Python handles orchestration.

- **Rebuildability**  
  The entire network can be destroyed and reconstructed identically in one execution.

- **Auditability**  
  Every step is visible, logged, and scriptable.

---

### Why This Matters

In large-scale industrial environments, models must be:

- Explainable  
- Repeatable  
- Reviewable  

This architecture enforces those properties by design, not by convention.

The result is not a faster model —  
but a **trustworthy model**.


## Disclaimer

The demonstration dataset is **anonymized and simplified**.

Operational field data used in industrial deployments cannot be publicly disclosed.

This repository is intended for **educational, methodological, and reproducibility purposes** only.




