"""Qualitative lifecycle support model. No client data or quantitative assumptions."""
from dataclasses import dataclass, replace

PHASES = ('Prepare', 'Introduce', 'Sustain', 'Phase down', 'Support the tail', 'Close')
DESCRIPTIONS = {
    'Prepare': 'Define assortment, source supply and establish inventory before opening customer ordering.',
    'Introduce': 'Open customer ordering and establish initial stock at selected locations.',
    'Sustain': 'Replenish the intended footprint and maintain customer supply.',
    'Phase down': 'Coordinate separate purchasing, stocking and customer-supply boundaries.',
    'Support the tail': 'Use remaining stock and approved routes to support permitted customer orders.',
    'Close': 'End new supply, resolve remaining inventory and obligations, and verify closure.',
}
NODES = ('upstream', 'regional', 'outlet')
CHANNELS = ('outlet', 'independent')

@dataclass(frozen=True)
class Controls:
    purchase: bool = True
    supplier_available: bool = True
    stock_upstream: bool = True
    stock_regional: bool = True
    stock_outlet: bool = True
    replenish_regional: bool = True
    replenish_outlet: bool = True
    inventory_upstream: bool = True
    inventory_regional: bool = True
    inventory_outlet: bool = True
    outlet_open: bool = True
    independent_open: bool = True
    regional_to_outlet: bool = True
    regional_to_independent: bool = True
    upstream_to_outlet: bool = False
    upstream_to_independent: bool = False
    committed_inbound: bool = False
    outstanding_obligations: bool = False
    closure_verified: bool = False

PRESETS = {
    'Prepare': Controls(inventory_upstream=False, inventory_regional=False, inventory_outlet=False,
                        outlet_open=False, independent_open=False),
    'Introduce': Controls(),
    'Sustain': Controls(),
    'Phase down': Controls(purchase=False, stock_outlet=False, replenish_outlet=False, inventory_outlet=False,
                           committed_inbound=True),
    'Support the tail': Controls(purchase=False, stock_regional=False, stock_outlet=False,
                                replenish_regional=False, replenish_outlet=False,
                                inventory_regional=False, inventory_outlet=False,
                                regional_to_outlet=False, regional_to_independent=False,
                                upstream_to_outlet=True, upstream_to_independent=True),
    'Close': Controls(purchase=False, supplier_available=False, stock_upstream=False,
                      stock_regional=False, stock_outlet=False, replenish_regional=False,
                      replenish_outlet=False, inventory_upstream=False, inventory_regional=False,
                      inventory_outlet=False, outlet_open=False, independent_open=False,
                      regional_to_outlet=False, regional_to_independent=False,
                      closure_verified=True),
}

@dataclass(frozen=True)
class Order:
    status: str
    source: str | None
    path: tuple[str, ...]
    explanation: str


def trace_order(c: Controls, channel: str) -> Order:
    """Trace one hypothetical order, without allocating or decrementing stock.

    Inventory flags indicate assumed available-to-fulfill stock, not physical counts.
    Approved upstream routes abstract the physical path. No route is inferred.
    """
    if channel not in CHANNELS:
        raise ValueError(f'Unknown customer channel: {channel}')
    if not getattr(c, f'{channel}_open'):
        return Order('Ordering closed', None, (), 'New customer supply is not permitted for this channel.')
    if channel == 'outlet' and c.inventory_outlet:
        return Order('Supported in scenario', 'outlet', ('outlet_sale',), 'Existing outlet stock can support the order, even without routine stocking.')
    if getattr(c, f'regional_to_{channel}') and c.inventory_regional:
        path = ('regional_outlet_order', 'outlet_sale') if channel == 'outlet' else ('regional_independent',)
        return Order('Supported in scenario', 'regional', path, 'Regional inventory and an approved customer-order route are available.')
    if getattr(c, f'upstream_to_{channel}') and c.inventory_upstream:
        path = ('upstream_approved', 'approved_outlet', 'outlet_sale') if channel == 'outlet' else ('upstream_approved', 'approved_independent')
        return Order('Supported in scenario', 'upstream', path, 'Upstream inventory can support the order via the explicitly approved fulfillment route.')
    return Order('Open — fulfillment gap', None, (), 'Ordering is permitted, but no modeled source has both available inventory and an approved route. Future replenishment is not assumed to fill this order today.')


def stocking_footprint(c: Controls) -> str:
    if c.stock_outlet: return 'Locally stocked'
    if c.stock_regional: return 'DC-supported'
    if c.stock_upstream: return 'Upstream-supported'
    return 'No routine stocking'


def supply_offer(c: Controls) -> str:
    if c.outlet_open and c.independent_open: return 'Both channels open'
    if c.outlet_open: return 'Outlet orders only'
    if c.independent_open: return 'Independent orders only'
    return 'New supply closed'


def unresolved(c: Controls) -> tuple[str, ...]:
    checks = [
        (c.purchase, 'New supplier purchasing remains permitted.'),
        (any(getattr(c, f'stock_{n}') for n in NODES), 'Routine stocking designations remain.'),
        (c.replenish_regional or c.replenish_outlet, 'Replenishment permissions remain.'),
        (any(getattr(c, f'inventory_{n}') for n in NODES), 'Inventory remains to be resolved.'),
        (c.outlet_open or c.independent_open, 'At least one customer supply offer remains open.'),
        (c.committed_inbound, 'Committed inbound remains.'),
        (c.outstanding_obligations, 'Outstanding obligations remain.'),
    ]
    return tuple(message for condition, message in checks if condition)


def closure_complete(c: Controls) -> bool:
    return c.closure_verified and not unresolved(c)


def business_status(c: Controls) -> str:
    if closure_complete(c): return 'Closed — verified'
    if not (c.outlet_open or c.independent_open):
        if c.purchase or any(getattr(c, f'stock_{n}') for n in NODES):
            return 'Support planned / new supply closed'
        return 'New supply closed — closure pending'
    if c.purchase: return 'Active'
    return 'Active — residual supply'


def warnings(c: Controls) -> tuple[str, ...]:
    out = []
    for node in ('regional', 'outlet'):
        if getattr(c, f'replenish_{node}') and not getattr(c, f'stock_{node}'):
            out.append(f'{node.title()}: routine replenishment is enabled without a stocking designation.')
    for channel in CHANNELS:
        if trace_order(c, channel).status == 'Open — fulfillment gap':
            out.append(f'{"Outlet" if channel == "outlet" else "Independent"} customer ordering is open without an available modeled fulfillment path.')
    if c.closure_verified and unresolved(c):
        out.append('Closure cannot be verified while support or obligations remain unresolved.')
    return tuple(out)


def edge_states(c: Controls) -> dict[str, str]:
    """Active = scenario permits flow and source has stock; pending = enabled but no stock.
    Customer-order arrows require the destination channel to be open.
    """
    def edge(allowed, available=True):
        return 'active' if allowed and available else 'pending' if allowed else 'off'
    return {
        'purchase': edge(c.purchase, c.supplier_available),
        'inbound': edge(c.committed_inbound),
        'regional_replenishment': edge(c.stock_regional and c.replenish_regional, c.inventory_upstream),
        'outlet_replenishment': edge(c.stock_outlet and c.replenish_outlet, c.inventory_regional),
        'regional_outlet_order': edge(c.outlet_open and c.regional_to_outlet, c.inventory_regional),
        'regional_independent': edge(c.independent_open and c.regional_to_independent, c.inventory_regional),
        'upstream_approved': edge((c.outlet_open and c.upstream_to_outlet) or (c.independent_open and c.upstream_to_independent), c.inventory_upstream),
        'approved_outlet': edge(c.outlet_open and c.upstream_to_outlet, c.inventory_upstream),
        'approved_independent': edge(c.independent_open and c.upstream_to_independent, c.inventory_upstream),
        'outlet_sale': edge(c.outlet_open, trace_order(c, 'outlet').source is not None),
    }
