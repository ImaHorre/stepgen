\# StepGen Dashboard UI – Claude Implementation Specification (v1)



This document defines strict implementation rules for the StepGen UI prototype.

It complements UI\_PRD\_v1.md and Vision.md.



This version builds a working Streamlit dashboard using mock data only.

No solver integration is implemented yet.



---



\# 1. Technical Stack



Framework: Streamlit

Language: Python 3.11+

Dependencies:

\- streamlit

\- pandas

\- numpy

\- matplotlib

\- seaborn

\- pyyaml



No database.

No authentication.

No async.

No background workers.



---



\# 2. Repository Structure



The UI must follow this structure:



stepgen\_ui/

│

├── app.py

├── pages/

│   ├── overview.py

│   ├── design\_editor.py

│   ├── model\_results.py

│   ├── operating\_map.py

│   ├── experiments.py

│   ├── compare.py

│   ├── defect\_sandbox.py

│   └── sweep\_explorer.py

│

├── components/

│   ├── plots.py

│   ├── metrics.py

│   ├── loaders.py

│   └── layout.py

│

├── mock\_data/

│   ├── design\_config\_mock.yaml

│   ├── sweep\_results\_mock.csv

│   ├── operating\_map\_mock.csv

│   └── experiments\_master\_mock.csv

│

└── docs/

&nbsp;   ├── UI\_PRD\_v1.md

&nbsp;   └── UI\_CLAUDE\_SPEC\_v1.md



No logic duplication between pages.

All data loading must go through components/loaders.py.



---



\# 3. Global UI Layout Rules



All pages must:



\- Use st.set\_page\_config(layout="wide")

\- Use a sidebar for navigation

\- Use consistent header formatting

\- Use metric cards at top when relevant



Metric cards must use st.metric() with:

\- Display value in human-readable units

\- Units formatted for humans:

&nbsp;   - Flowrate: mL/hr or µL/hr (never m³/s)

&nbsp;   - Pressure: mbar

&nbsp;   - Length: µm or mm

&nbsp;   - Diameter: µm

&nbsp;   - Frequency: Hz

\- SI units may be used internally but never shown raw.



---



\# 4. State Model



Use st.session\_state for:



\- selected\_design

\- selected\_device

\- selected\_operating\_point

\- edited\_design\_config

\- defect\_parameters



State must persist across page switches.



No global variables.

No file writes during session.



---



\# 5. Data Contracts (Strict)



\## 5.1 design\_config\_mock.yaml



Must contain:



fluids:

&nbsp; mu\_continuous

&nbsp; mu\_dispersed

&nbsp; gamma

geometry:

&nbsp; main:

&nbsp;   Mcw

&nbsp;   Mcd

&nbsp;   Mcl

&nbsp; rung:

&nbsp;   mcw

&nbsp;   mcd

&nbsp;   mcl

&nbsp;   pitch

operating:

&nbsp; Po\_in\_mbar

&nbsp; Qw\_in\_mlhr



All units in YAML must be human-readable:

\- µm converted to meters internally.

\- mbar for pressure.

\- mL/hr for flow.



---



\## 5.2 sweep\_results\_mock.csv



Columns:

\- Mcw\_um (float)

\- mcl\_um (float)

\- Nmc (int)

\- Q\_oil\_total\_mlhr (float)

\- Q\_uniformity\_pct (float)

\- window\_width\_mbar (float)

\- delam\_index (float)

\- fits\_footprint (bool)



---



\## 5.3 operating\_map\_mock.csv



Columns:

\- Po\_mbar

\- Qw\_mlhr

\- active\_fraction

\- reverse\_fraction

\- Q\_uniformity\_pct

\- f\_mean\_hz



---



\## 5.4 experiments\_master\_mock.csv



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



\# 6. Plot Standards



All plots must:



\- Use consistent color palette

\- Label axes with units

\- Use grid lines

\- Avoid clutter

\- Return matplotlib Figure objects



Common plotting functions go in components/plots.py.



---



\# 7. Defect Sandbox Rules



User Inputs:

\- defect\_fraction (0–1)

\- defect\_location\_fraction (0–1)

\- resistance\_multiplier



Mock effect:

\- Increase reverse\_fraction

\- Increase uniformity %

\- Slightly shift pressure curve



No physics required.

Just deterministic modification of mock arrays.



---



\# 8. Interaction Flow



Design Editor:

Edit → Save to session\_state → Recompute mock derived metrics → Refresh UI.



Sweep Explorer:

Select row → Save candidate to session\_state → Show details.



Compare:

Select experiment run → Filter by operating point → Overlay predicted vs measured.



All interactions must be deterministic and testable.



---



\# 9. Mock Data Generation Rules



If mock files do not exist:

\- Generate synthetic data automatically

\- Save into mock\_data/

\- Use realistic microfluidic ranges:

&nbsp;   - Nmc: 5k–50k

&nbsp;   - Flowrate: 0.1–50 mL/hr

&nbsp;   - Frequency: 0.5–10 Hz

&nbsp;   - Diameter: 2–50 µm



No random behavior unless seeded.



---



\# 10. Code Quality Rules



\- Use type hints everywhere.

\- No duplicated plotting logic.

\- No deeply nested conditionals.

\- Each page under 300 lines.

\- Reusable components mandatory.



---



\# 11. Out of Scope



\- Real solver integration

\- Database

\- Authentication

\- Parallel device modeling

\- CAD export



---



\# End of Claude Implementation Spec

