# Part lifecycle inventory planning game

A standalone Streamlit training game for a single synthetic part. Build network inventory ahead of launch, sustain service, then reduce inventory and stop purchases and replenishment at the right time. This is an illustrative proposed design, not a real operating model or service commitment.

## Deploy to Streamlit Community Cloud

1. Extract the ZIP into a new GitHub repository. Keep `app.py`, `model.py`, `diagram.py`, `requirements.txt`, and the hidden configuration folders at the repository root.
2. Commit the files. Open https://share.streamlit.io/ and create an app from that repository, selecting `app.py` and your branch (normally `main`). Python 3.12 recommended.
3. Deploy. No secrets, APIs, accounts, or datasets are needed by the app itself. Check your repository and deployment visibility before sharing.

Local run: `python -m pip install -r requirements.txt` then `python -m streamlit run app.py` from the repository root.

## The challenge

```text
Supplier → Upstream DC → Regional DC A → Store A1 → Customer A1
                      │                └→ Store A2 → Customer A2
                      └→ Regional DC B → Store B1 → Customer B1
                                       └→ Store B2 → Customer B2
```

- The 24-week synthetic demand forecast is visible from the start. Four stores have staggered launches and demand tails. Perfect foresight is intentional: the exercise teaches inventory positioning and lifecycle timing, not forecast error.
- Set inclusive introduction and termination weeks for routine receipts at all seven stocking nodes, final new supplier-purchase week, and independent ordering windows for the four customer streams. Customer demand is fixed regardless of when you choose to close supply. Enable or disable approved regional customer-order fulfillment separately for each region.
- Start the game. Each week, enter a purchase quantity for upstream, transfer quantities for each regional DC, and replenishment quantities for each of the four stores. Optional suggested orders are a transparent coverage heuristic, not an optimizer. You can edit every suggestion.
- Execute the week. Watch the colored moving squares and persistent sent/arrived/served labels on the network. Use the replay menu to inspect any completed week. Compare opening inventory, in-transit commitments, service and closing stock.
- Finish week 24 with high fill rate, minimal leftover stock and minimal carrying inventory. Restart with a different lifecycle plan to compare outcomes. Export the weekly results as CSV.

### Timing and flow rules

1. Receive all shipments due this week. Supplier purchases take two weeks to arrive; internal transfers take one week. All quantities are whole units. There is no instant inbound purchase receipt.
2. Realize customer demand. Serve from store inventory first. If the customer ordering window is open and regional customer-order fulfillment is enabled, the corresponding regional DC may cover the remainder from its own stock, within the same modeled week. This is an abstract approved fulfillment path, not a claim about a real transit route or SLA. No cross-region or direct upstream-to-customer fulfillment is modeled.
3. Dispatch the player's new replenishment requests against remaining source stock. Source shortages are allocated proportionally among sibling destinations, with stable tie-breaking. Unfilled quantities are not backordered. The supplier is assumed to have unlimited dispatch capacity during its authorized purchase window.
4. New routine shipments are authorized only when their **arrival** week lies inside the destination's stocking window; new supplier purchases also require the dispatch week to be at or before the final-buy date. This allows pre-launch ordering without premature receipts. Stock already on hand can be sold or transferred even after routine replenishment ends. Committed inbound stays in the pipeline. Plan dates are locked after starting; changing dates requires a new game.
5. Record closing balances and score, then move to the next week. Demand left unserved is counted as missed rather than backordered. There are no cancellations, reverse logistics, markdowns, or disposal actions. Final residual is a penalty, not an assumption of automatic disposition. Real closure requires additional verification.

The supply flow diagram distinguishes supplier inbound (orange), routine transfers (teal), and customer fulfillment (purple). A dashed purple regional-to-store link represents customer-order support without adding units to store inventory. Moving squares are illustrative direction markers, not individual units or physical transit progress. Static counts show actual dispatches and arrivals, which may be different shipments. Historical diagrams show closing inventory; the current view shows opening stock including arrivals due that week.

### Scoring

Game points = cumulative units served − 2 × cumulative units missed − current residual stock and in-transit units − 0.05 × cumulative closing on-hand unit-weeks. This is a synthetic training objective, not a financial model. Intermediate score includes a provisional residual penalty that falls as inventory is sold. Fill rate is served / all realized demand; demand outside the chosen supply window still counts against service. Inventory is conserved: cumulative supplier purchases = cumulative customer units served + on-hand + in-transit units.

### Suggested teaching scenarios

- **Too-late launch:** delay regional A's stocking introduction until after its stores' demand begins; observe missed orders even with known forecasts.
- **Early local exit:** set Store A1's stocking end before its customer-order end and keep regional A's customer-order route open. Watch shelf inventory sell through while regional stock serves the tail.
- **Premature final buy:** move the final-buy week earlier without prebuilding enough inventory. Observe downstream starvation and lost demand.
- **Overstock:** buy more than the remaining forecast before the cutoff; observe stranded residual and the score penalty.
- **Closed supply:** set a customer-order end earlier than the end of demand; observe missed demand despite available inventory.

## Tests

`python -m pip install -r requirements-dev.txt` then `python -m pytest -q`. GitHub Actions runs tests on pushes and pull requests. The suite checks dispatch and receipt timing, separate stocking and supply windows, routing, proportional shortage allocation, conservation over random full games, suggested orders, SVG markup/animation, and a Streamlit UI smoke test. Packaging environment: 27 tests passed; UI smoke test skipped because Streamlit was not installed. The UI is not claimed to have been live-deployed.

## Files

- `app.py`: Streamlit user interface, charts, game controls and CSV export
- `model.py`: deterministic simulation engine, forecast, rules, scoring, suggested orders
- `diagram.py`: standalone animated SVG network visualization
- `tests/`: model, diagram, UI tests
- `requirements*.txt`, `.streamlit/`, `.github/`: deployment and CI
