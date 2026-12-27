# QuantLibMcp

Proof of concept: exposes [QuantLib](https://www.quantlib.org/) to LLM clients
via the [Model Context Protocol](https://modelcontextprotocol.io) (MCP), using
the official MCP Python SDK (`FastMCP`).

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│  Layer 1 — FastMCP tools (src/quantlib_mcp/server.py)    │
│  @mcp.tool() functions; plain JSON in, plain JSON out;   │
│  docstrings are the LLM-facing schema                    │
├─────────────────────────────────────────────────────────┤
│  Layer 2 — converter core (src/quantlib_mcp/converters/) │
│  string → QuantLib type dictionaries and functions       │
│  (copied + adapted from the QuantLibXlOil fork)          │
├─────────────────────────────────────────────────────────┤
│  Layer 3 — QuantLib (C++ core via the QuantLib Python    │
│  bindings)                                               │
└─────────────────────────────────────────────────────────┘
```

The converter dictionaries and functions are **copies**, seeded from the local
fork of `frame-consulting/QuantLibXlOil`
([github.com/sschlenkrich/QuantLibXlOil](https://github.com/sschlenkrich/QuantLibXlOil)),
not a shared dependency. There is no dependency on QuantLibXlOil or xloil;
the `@xloil.converter` / `@xloil.returner` / `@xloil.func` Excel layer was
deliberately not copied. Excel serial numbers are replaced by ISO 8601 date
strings (`"YYYY-MM-DD"`); JSON in, JSON out.

## Design principles

1. **Coarse, stateless tools.** Plain JSON values in, plain JSON out. LLMs
   never hold QuantLib object references. No tool depends on leftover process
   state; tools needing an evaluation date set it on every call.
2. **Self-describing errors.** Every invalid enum string raises a `ValueError`
   that enumerates the valid options, e.g.
   `Unknown daycounter: 'ACT/252'. Valid values are: ACTUAL360, ACTUAL364, ...`
   so an LLM client can self-correct without human help. The `valid_values`
   tool lists the accepted strings per parameter category.

## Installation

```bash
pip install -e ".[dev]"   # editable install + pytest
```

Requires Python >= 3.10. Dependencies: `QuantLib>=1.36`, `mcp[cli]>=1.2,<2`.
The mcp dependency is pinned to the 1.x line because mcp 2.x renamed
`FastMCP` to `MCPServer` (`mcp.server.mcpserver`) and changed other APIs;
this project targets the FastMCP API. Migrating to mcp 2.x later is a
small, isolated change in `server.py`.

## Running

```bash
quantlib-mcp        # stdio transport (default for MCP clients)
quantlib-mcp-http   # streamable-http transport (http://127.0.0.1:8000/mcp)
mcp dev src/quantlib_mcp/server.py   # MCP Inspector (browser UI)
```

### Client configuration (stdio)

```json
{
  "mcpServers": {
    "quantlib": {
      "command": "quantlib-mcp",
      "args": []
    }
  }
}
```

For the HTTP transport, point the client at `http://127.0.0.1:8000/mcp`
(after `quantlib-mcp-http`).

## Tools

| Tool | Purpose |
|------|---------|
| `valid_values(category)` | Accepted strings for `day_counter`, `calendar`, `frequency`, `business_day_convention`, `time_unit`, `weekday` |
| `day_count(start_date, end_date, day_counter)` | Day count between two ISO dates |
| `year_fraction(start_date, end_date, day_counter, ref_start_date?, ref_end_date?)` | Year fraction; optional ref dates for Act/Act ISMA |
| `is_business_day(calendar, date)` | Business-day check on a calendar |
| `adjust_date(calendar, date, convention="FOLLOWING")` | Adjust to a business day; returns input/adjusted dates |
| `advance_date(calendar, date, period, convention="FOLLOWING", end_of_month=false)` | Advance by a period (`'3M'`, `'1Y'`, ...), then adjust |
| `flat_curve_discount(rate, years, compounding="COMPOUNDED", frequency="ANNUAL", day_counter="ACT/365")` | Discount factor of a flat `ql.InterestRate` |
| `black_scholes_option(option_type, spot, strike, volatility, risk_free_rate, years)` | European option via `AnalyticEuropeanEngine`; returns npv, delta, gamma, theta, vega, expiry |

All dates in/out are ISO strings; enum-like parameters are case-insensitive
strings with display-name and shortcut aliases (e.g. `ACT/360` =
`ACTUAL360` = `ACTUAL/360`).

## Evaluation-date concurrency note

`black_scholes_option` sets `ql.Settings.instance().evaluationDate` to today
**on every call**, so no tool depends on leftover state. However,
`ql.Settings` is process-global mutable state: concurrent in-flight requests
inside one server process share it. This is harmless while every tool sets
the same value (today), but any future tool that accepts an explicit
evaluation date must serialize access (e.g. with a lock) or pass dates
explicitly instead of relying on the global setting.

## Design lineage

The tool-layer design was informed by the author's private Julia MCP server
`DiffFusionServerMcp.jl` (Oxygen.jl-based; made available read-only under
`.julia/DiffFusionServerMcp.jl/` in this workspace). Patterns **adopted**:

- an introspection tool so the LLM can discover valid inputs
  (reference: `find_constructors` / `explain_constructor`; here: `valid_values`),
- verbose LLM-facing tool docstrings that enumerate parameter values and
  edge cases,
- echo-of-inputs in return dictionaries alongside results,
- self-describing error responses (reference: structured `error_response`
  with error codes; here: `ValueError` messages listing valid values).

Deliberate **divergences** (per this project's design principles): stateless
coarse tools instead of the reference's session/alias object repositories
(`create_session`, `post_object` with `session_id` handles); no worker pool /
`BUILD_ASYNC` (QuantLib calls are sub-millisecond, and FastMCP manages
concurrency); FastMCP decorators instead of Oxygen `@tool`; no resources or
prompts in this PoC.

## Reconciling with QuantLibXlOil

`src/quantlib_mcp/converters/` contains **copies** of dictionaries and
conversion functions from the QuantLibXlOil fork, adapted to ISO dates and
self-describing errors (each module docstring lists its adaptations). They
are intentionally not imported from QuantLibXlOil. A later reconciliation —
e.g. extracting a shared converter core used by both projects — is possible
but out of scope for this PoC. When reconciling, keep the MCP-side
contract stable: ISO date strings at the boundary and error messages that
enumerate valid values.

### Adaptation notes (divergences from the fork / brief)

- `UNKNOWN` sentinel keys are kept in the dictionaries but excluded from
  lookup, so passing `"UNKNOWN"` raises the self-describing error.
- Calendar subset: `EURIBOR SWAP CALENDAR` → `TARGET`,
  `LIBOR SWAP CALENDAR` → `UnitedKingdom`, `NETHERLANDS` → `TARGET` proxy
  (the QuantLib Python bindings expose no Netherlands calendar); `NYSE`,
  `SOFR`, `US GOVERNMENTBOND`, `UK`, `GBR`, `TOKYO` added as aliases.
- QuantLib >= 1.44 renamed the Germany calendar markets (no market is named
  plain `"Germany"`; the `ql.Germany()` default is the Frankfurt stock
  exchange), so calendar aliasing tests assert equality of names rather
  than a literal `"Germany"`.
- `ql.Date.todaysDate()` is used for today's date (`ql.Date().today()` does
  not exist in the Python bindings).

## Tests

```bash
pytest
```

Covers ISO date round-trips, period parsing, day-counter and calendar
aliasing, exact 30/360 year fractions, self-describing error messages, and
the tool boundary (including a Black-Scholes npv check against the classic
textbook value).
