# Part Lifecycle Simulator

An interactive, anonymous, qualitative Streamlit prototype for exploring how a distributor supports a part from preparation through verified closure. This is an illustrative proposed model, not an approved operating model or a claim about any software platform.

## Deploy on Streamlit Community Cloud

1. Create a new GitHub repository (private if appropriate). Extract the ZIP and upload **all files**, including the `.streamlit` and `.github` directories, to the repository root. The file `app.py` should be at the root.
2. Commit to `main` and sign in at https://share.streamlit.io/ with GitHub.
3. Create an app using the repository, branch `main`, and main file `app.py`. Choose Python 3.12 in advanced settings if available. Deploy.

No secrets, database, API keys, or external datasets are required. Review the hosting visibility settings before sharing.

## Run locally

Python 3.12 recommended; from the extracted repository root:

```bash
python -m venv .venv
```

Activate with `.venv\Scripts\activate` on Windows or `source .venv/bin/activate` on macOS/Linux, then:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## Use the simulator

- Select **Prepare**, **Introduce**, **Sustain**, **Phase down**, **Support the tail**, or **Close** to load an illustrative scenario.
- Select the company-owned outlet or independent retailer channel to trace one hypothetical order. Animated dark arrows identify its chosen fulfillment path.
- Override purchasing, stocking designation, replenishment, assumed available stock, customer ordering, approved routing, outstanding obligations and verification in the sidebar. The phase is a preset, not a source-of-truth lifecycle code.
- Review the derived business status, scenario checks and closure readiness. Export scenario JSON or the editable network SVG for documentation.

### Suggested demonstrations

| Scenario | What to change | Expected result |
|---|---|---|
| Local stocking exit | Select Phase down; trace outlet order | Regional DC fulfills the order despite local stocking and new purchases being stopped. |
| Existing inventory after final buy | Select Phase down; trace independent order | Regional inventory still supports customer demand. |
| Upstream-supported tail | Select Support the tail | Order uses the approved upstream fulfillment route, not an assumed direct shipment. |
| Open but unavailable | On Support the tail, disable upstream available stock | Supply offer stays open, but there is a fulfillment gap. |
| Closure not complete | Select Close; enable outstanding obligations | Closure verification is rejected while obligations remain. |

## Model rules and limitations

- The simulation is a qualitative snapshot and traces one hypothetical customer order. It does not generate demand, move quantities, decrement inventory, calculate lead times, or simulate real-time operations.
- Routine stocking designation, available stock, replenishment authorization and the supply offer are separate controls. A designated node can be out of stock; a non-designated node can retain stock.
- Outlet orders prefer existing outlet inventory, then regional inventory through an approved route, then upstream inventory through an approved abstract route. Independent retailer orders never use outlet inventory.
- New purchasing and committed inbound are independent; neither implies immediate inventory availability.
- The closure result requires explicit verification plus resolution of modeled stocking, replenishment, purchasing, stock, customer supply and outstanding obligations. Real closure may require additional evidence.
- Presets are independent examples, not mandatory sequential transitions. Introduce and Sustain intentionally have the same qualitative flow permissions; their planning intent differs.
- Route and inventory assumptions must be validated for an actual business. No financial or service commitments are represented. Independent retailers make their own inventory decisions.

## Repository structure

```text
app.py                   Streamlit UI and scenario controls
model.py                 Pure Python decision engine and presets
diagram.py               Animated, fixed-layout SVG network
requirements.txt         Runtime dependencies
requirements-dev.txt     Test dependencies
.streamlit/config.toml   Theme
.github/workflows/       Automated tests on push / pull request
tests/                   Model, SVG and Streamlit UI smoke tests
```

## Tests

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

The model suite exercises all phase/channel combinations, route validity, supply/stock separation, closure checks, committed inbound, and SVG parsing. The Streamlit smoke test exercises phase selection and control overrides. CI installs the runtime and test dependencies before executing the suite.

Initial packaging validation: 29 model/SVG tests passed. Streamlit UI smoke test was skipped in the packaging environment because Streamlit was not installed there; GitHub Actions runs it with dependencies installed.
