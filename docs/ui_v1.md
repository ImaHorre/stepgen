\# StepGen Dashboard UI – PRD (v1 Skeleton)



Project Type: Internal R\&D Tool  

Status: UI Skeleton with Mock Data  

Purpose: Build a functional dashboard shell that mimics the full StepGen ecosystem (Design → Model → Results → Compare) using artificial/mock data before integration with the real solver and experimental database.



---



\# 1. Objective



Create a Python-based dashboard (Streamlit recommended) that:



\- Loads a device design

\- Displays design parameters (editable)

\- Displays mock model outputs

\- Displays mock experimental results

\- Compares model vs experiment

\- Allows “what-if” modification (e.g. defect region)

\- Demonstrates full workflow loop



This version does NOT connect to the real StepGen solver.  

All data may be synthetic or mock CSV files.



---



\# 2. Architecture (v1 Skeleton)



UI App (Streamlit)



Reads:

\- design\_config\_mock.yaml

\- sweep\_results\_mock.csv

\- operating\_map\_mock.csv

\- experiments\_master\_mock.csv



Generates:

\- Plots

\- Tables

\- Summary metrics

\- Comparison panels



No solver calls yet.  

No database connection yet.



---



\# 3. Navigation Structure



Sidebar Navigation:



\- Dashboard Overview

\- Design Editor

\- Model Results

\- Operating Map

\- Experimental Results

\- Compare Model vs Experiment

\- Defect Sandbox

\- Sweep Explorer



---



\# 4. Page Specifications



---



\## 4.1 Dashboard Overview



Purpose: High-level device summary.



Displays:

\- Design ID

\- Device version

\- Target droplet size

\- Nmc

\- Predicted throughput

\- Measured throughput

\- Window width

\- Uniformity

\- Reverse fraction

\- Status indicator (OK / Warning / Fail)



Plots:

\- Pressure distribution (mock)

\- Droplet diameter vs position (mock)

\- Frequency vs position (mock)



---



\## 4.2 Design Editor



Loads: design\_config\_mock.yaml



Editable fields:

\- Main channel width, depth, length

\- Microchannel width, depth, length

\- Pitch

\- Nmc (derived)

\- Exit width / depth

\- Fluid viscosities

\- Interfacial tension

\- Operating point (Po, Qw)



Derived fields (auto-update display):

\- Nmc = floor(Mcl / pitch)

\- Estimated footprint usage

\- Estimated production (user-entered Hz estimate)



Warnings:

\- Exceeds footprint area

\- Violates manufacturing constraints

\- Unrealistic aspect ratios



Buttons:

\- Save Design

\- Run Mock Simulation

\- Export Config



---



\## 4.3 Model Results



Loads: sweep\_results\_mock.csv



Columns:

\- Mcw\_um

\- mcl\_um

\- Nmc

\- Q\_oil\_total\_mlhr

\- Q\_uniformity\_pct

\- window\_width\_mbar

\- delam\_index

\- fits\_footprint



Displays:

\- Table of candidates

\- Pareto scatter: throughput vs window width

\- Uniformity vs throughput

\- Highlight selected candidate



---



\## 4.4 Operating Map



Loads: operating\_map\_mock.csv



Columns:

\- Po\_mbar

\- Qw\_mlhr

\- active\_fraction

\- reverse\_fraction

\- Q\_uniformity\_pct

\- f\_mean\_hz



Displays:

\- Heatmap (active\_fraction)

\- Heatmap (reverse\_fraction)

\- Heatmap (uniformity)

\- Cross-section plot at fixed Qw

\- Window extraction visualization



---



\## 4.5 Experimental Results



Loads: experiments\_master\_mock.csv



Columns:

\- design\_id

\- device\_id

\- run\_id

\- date

\- fluid\_id

\- Po\_in\_mbar

\- Qw\_in\_mlhr

\- position\_mm

\- diameter\_um

\- frequency\_hz



Displays:

\- Filter by design

\- Filter by device

\- Filter by fluid

\- Filter by date



Plots:

\- Diameter vs position

\- Frequency vs position

\- Mean ± std across positions

\- Device-to-device comparison



---



\## 4.6 Compare Model vs Experiment



Inputs:

\- Select design

\- Select operating point

\- Select device run



Displays:

\- Predicted diameter vs measured

\- Predicted frequency vs measured

\- Residual plot

\- Uniformity comparison

\- Reverse band comparison (if present)



Outputs:

\- % error (diameter)

\- % error (frequency)

\- Spread comparison

\- Notes field for user interpretation



---



\## 4.7 Defect Sandbox



Purpose: What-if modeling of localized resistance variation.



User Inputs:

\- % of rungs affected

\- Location along device (% length)

\- Resistance multiplier (e.g. 0.5x, 2x)

\- Operating point



Mock Output:

\- Shift in pressure profile

\- Change in uniformity

\- Change in reverse fraction

\- Local increase in frequency



Goal: UI placeholder for future solver integration.



---



\## 4.8 Sweep Explorer



Displays:

\- Sweep parameter ranges

\- Constraint filters

\- Sorting controls

\- Export selected candidate JSON



---



\# 5. Mock Data Contracts



\## design\_config\_mock.yaml



Contains:

\- fluids

\- geometry

\- operating

\- droplet\_model

\- footprint

\- manufacturing



Values should be realistic but artificial.



---



\## sweep\_results\_mock.csv



Columns:

\- Mcw\_um

\- mcl\_um

\- Nmc

\- Q\_oil\_total\_mlhr

\- Q\_uniformity\_pct

\- window\_width\_mbar

\- delam\_index

\- fits\_footprint



---



\## operating\_map\_mock.csv



Columns:

\- Po\_mbar

\- Qw\_mlhr

\- active\_fraction

\- reverse\_fraction

\- Q\_uniformity\_pct

\- f\_mean\_hz



---



\## experiments\_master\_mock.csv



Columns:

\- design\_id

\- device\_id

\- run\_id

\- date

\- fluid\_id

\- Po\_in\_mbar

\- Qw\_in\_mlhr

\- position\_mm

\- diameter\_um

\- frequency\_hz



---



\# 6. Success Criteria (UI v1)



\- Loads all mock data

\- Navigation works

\- Plots render correctly

\- Filters work

\- Comparison page functional

\- Defect sandbox interactive

\- No solver dependency



---



\# 7. Out of Scope (v1)



\- Real solver integration

\- Database integration

\- Authentication

\- Multi-user features

\- Parallelization modeling

\- CAD export



---



\# End of UI PRD v1

