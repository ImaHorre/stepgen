\# StepGen Vision (v1 Internal Platform)



\## 0. Purpose



StepGen is an internal, closed-loop design–experiment learning platform for

microfluidic step-emulsification devices.



It connects:



1\. Design intent

2\. Physics-based prediction

3\. Manufacturing reality

4\. Experimental measurement

5\. Diagnostic interpretation

6\. Iterative improvement



v1 focuses on a single ladder topology:

\- One oil main channel (dead-end manifold)

\- One water main channel

\- Many identical microchannels (“rungs”)



Parallelization modes (multi-inlet, stacked layers, graph networks) are explicitly v2+.



---



\# 1. The Core Loop



\## Phase A — Design



User defines:

\- Target droplet size OR exit geometry

\- Fabrication constraints

\- Footprint constraints

\- Stability / uniformity limits

\- Operating points (soft test + throughput)



Model computes:

\- Nmc (from pitch + Mcl)

\- Pressure profiles (mixed BC)

\- Rung flows

\- Regime classification (active / reverse / off)

\- Uniformity metrics

\- Operating window width

\- Mechanical heuristics

\- Droplet size prediction



Output:

\- Candidate design spec (JSON/YAML)

\- Predicted performance metrics

\- Plots + tables

\- Schematic footprint preview (non-CAD)



---



\## Phase B — Manufacture



Reality introduces:

\- Depth drift

\- Width drift

\- Local defects

\- Device-to-device variation



We distinguish:



Design Spec (intended)

vs

As-Built Spec (measured averages)



As-built overrides are scalar geometry corrections in v1.



---



\## Phase C — Test



Each device produces:



\- Droplet diameter (per location)

\- Frequency (per location)

\- Mean and spread metrics

\- Operating parameters (Po, Qw)

\- Fluid identity

\- Repeat runs



All experiments are normalized into a canonical master CSV.



This CSV is the source of truth for experimental data.



---



\## Phase D — Compare \& Diagnose



The system overlays:



Predicted vs Measured:

\- Mean droplet diameter

\- Mean frequency

\- Spatial spread

\- Operating window

\- Reverse/off behavior



Mismatch categories:



\- Fabrication drift

\- Fluid property misestimation

\- Threshold misestimation

\- Defect regions

\- Model structural limitations



Goal:

Explain discrepancies physically — not empirically “fit away” errors.



---



\# 2. System Architecture (v1)



\## 2.1 Physics Engine (StepGen Core)



Modules:

\- Linear ladder solver

\- Mixed boundary solver

\- Threshold/hysteresis rung model

\- Droplet size power-law model

\- Metrics engine

\- Operating map extractor

\- Sweep engine

\- Layout preview



Config-driven.

Stateless.

Deterministic.



---



\## 2.2 Data Layer



Source of truth:

\- Master experimental CSV (folder tree extraction output)



Supporting files:

\- designs/<design\_id>/design.yaml

\- designs/<design\_id>/as\_built.yaml (optional)

\- runs/<timestamp>/scenario.json

\- runs/<timestamp>/outputs/\*



No database required in v1.



File-based structure is sufficient.



---



\## 2.3 UI Layer (Primary: Streamlit)



\### Design-First Workflow



User loads or creates a "Design Draft".



Immediately visible (no solver run required):



\- Nmc

\- Active area estimate

\- Footprint fit status

\- Manufacturing constraint checks

\- Estimated throughput (heuristic preview)

\- Droplet prediction from geometry



Errors and warnings shown early:

\- Footprint exceeded

\- Feature width below manufacturing limit

\- Depth beyond allowed

\- Invalid resistance formula range



---



\### Sweep Builder



User selects which parameters to sweep:

\- Checkbox per parameter

\- Define start/stop/step



Everything else fixed to draft.



UI previews:

\- Total sweep size

\- Estimated compute cost

\- Hard constraint pruning summary



---



\### Solver Execution



Upon run:

\- Config snapshot saved

\- Outputs written to run folder

\- Plots rendered live



---



\### Experiment Overlay Mode



User selects:

\- Design

\- Device instance

\- Run(s)

\- Operating point(s)



UI overlays:

\- Predicted vs measured droplet diameter

\- Predicted vs measured frequency

\- Spatial variation

\- Reverse band behavior



---



\### Defect Modeling (v1)



User specifies defect region in human terms:



\- Location (fraction of device length)

\- Extent (number of rungs or mm)

\- Resistance multiplier



System converts internally to rung index range.



Solver re-runs with heterogeneous rung resistances.



Overlay prediction vs measurement.



---



\# 3. Droplet Model Interaction



Two modes:



1\. Target Diameter Mode

&nbsp;  - User specifies D target

&nbsp;  - Model suggests geometry



2\. Geometry Mode

&nbsp;  - User specifies exit width/depth

&nbsp;  - Model predicts D



User may override expectation, but model remains consistent.



Calibration (optional future):

\- Fit k,a,b from experiment set



Manual adjustment in v1.



---



\# 4. Success Criteria (v1)



\- Load any design and instantly see derived geometry metrics.

\- Run solver and view predicted pressure/flow distribution.

\- Overlay measured data from master CSV.

\- Explain mismatches using geometry override or defect modeling.

\- Run controlled sweeps grounded in a real baseline design.

\- Save scenario snapshots for later review.



---



\# 5. Explicit Non-Goals (v1)



\- CAD/GDS generation

\- Multi-inlet network solver

\- Full automated parameter inference

\- Enterprise database system

\- Machine learning surrogate models



---



\# 6. Evolution Roadmap (High-Level)



v2:

\- Graph-based hydraulic solver (parallelized ladders)

\- Multi-manifold architectures

\- Stacked layers

\- Improved defect inference tools



v3:

\- Automated parameter calibration

\- Surrogate model acceleration

\- Scalable parallel network modeling



---



\# 7. Guiding Philosophy



The system should:



\- Encourage physical reasoning.

\- Surface constraints early.

\- Make mismatches interpretable.

\- Separate fabrication error from model error.

\- Preserve scientific traceability.

\- Remain lightweight and internal.



StepGen is not just a simulator.



It is a learning engine for distributed droplet generation systems.

