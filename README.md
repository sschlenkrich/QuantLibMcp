# QuantLibMcp

Proof of concept: exposes [QuantLib](https://www.quantlib.org/) to LLM clients
via the [Model Context Protocol](https://modelcontextprotocol.io) (MCP), using
the official MCP Python SDK (`FastMCP`). The server is modeled on
`DiffFusionServerMcp.jl`: LLM clients create a **session**, post serialised
payloads that **BUILD QuantLib objects** into a session **object repository**
under aliases, reference those objects via `"{alias}"` strings, and read
computed values back with **method calls**.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│  Layer 1 — FastMCP tools (src/quantlib_mcp/server.py)    │
│  session / repository / introspection tools; plain JSON  │
│  in, plain JSON out; docstrings are the LLM-facing schema│
├─────────────────────────────────────────────────────────┤
│  Layer 2 — operations + serialization                    │
│  (operations.py, serialization.py, repository.py,        │
│  errors.py, resources.py — ports of the reference's      │
│  src/lib and src/resources)                              │
├─────────────────────────────────────────────────────────┤
│  Layer 3 — converter core (src/quantlib_mcp/converters/) │
│  string → QuantLib type dictionaries and functions       │
│  (copied + adapted from the QuantLibXlOil fork); used    │
│  by the $-wrappers to convert payload arguments          │
├─────────────────────────────────────────────────────────┤
│  Layer 4 — QuantLib (C++ core via the QuantLib Python    │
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

1. **Explicit state, stateless calls.** Repository state lives in named
   sessions (`session_id` + `alias`), never in implicit process state. Each
   session carries its own **evaluation date** (set at `create_session`;
   default: the system today, anchored at creation). Every BUILD and method
   call anchors the process-global `ql.Settings` evaluation date to the
   session's date before touching QuantLib, so operations in a session are
   reproducible and independent of when they run.
2. **Self-describing errors.** Invalid enum strings, unknown `$`-wrappers,
   unknown `{alias}` references and unknown methods all produce messages that
   enumerate the valid options — wrapped in coded error responses
   (`{"error_code", "message"}`, codes ported from the reference server).
   Converter `ValueError`s are wrapped into `BuildObjectError` (1007) with
   their message preserved, plus a hint pointing at the introspection tools.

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
| `create_session(evaluation_date?)` | Create a repository session; optionally anchor its evaluation date (ISO). Returns `session_id` + `evaluation_date` |
| `delete_session(session_id)` | Delete a session and all its objects |
| `list_aliases(session_id)` | Alias → typename map of a session |
| `get_object_tool(session_id, alias)` | Posted payload echo + built typename |
| `get_objects_tool(session_id, aliases)` | Batch get |
| `post_object_tool(session_id, alias, object, override=true, operation="BUILD")` | COPY (store raw JSON) or BUILD (construct a QuantLib object from the payload) |
| `post_objects_tool(session_id, aliases, objects, ...)` | Batch post; results per alias |
| `delete_object_tool(session_id, alias)` | Delete one object |
| `delete_objects_tool(session_id, aliases)` | Batch delete |
| `call_method_tool(session_id, alias, method, args?, kwargs?)` | Call a method on a stored object (NPV, delta, discount, adjust, ...); args use the same wrappers/references as BUILD. Results: known financial types flattened to data dicts, other owning SWIG objects auto-registered under `@` aliases and returned as `{alias}` references (see *Method-call results*) |
| `find_constructors(pattern)` | Regex-search public QuantLib constructor names |
| `explain_constructor(constructor)` | Kind, signature (when available) and docstring of a constructor |
| `list_resources_tool()` / `get_resource_tool(uri)` | Bridge tools (flag-gated, `config.SERVE_RESOURCE_TOOLS`) exposing the static resources to clients without resource support |

Static resources (also readable via MCP `resources/list` / `resources/read`):
`config://error-codes`, `config://success-codes`, `config://operations`,
`schema://payload-format`, `schema://workflow`, `example://black-scholes`.

## The repository payload format

BUILD payloads look like:

```json
{
  "typename": "QuantLib.FlatForward",
  "constructor": "FlatForward",
  "args": [{"$today": true}, 0.05, {"$daycounter": "ACT/365"}]
}
```

- `constructor` (required): a simple name is resolved as `ql.<name>`; any
  other string is an expression built from whitelisted names (`ql`, all
  converter functions of `quantlib_mcp.converters` (e.g.
  `qSettlementType("CASH")`, `qHestonProcessDiscretization("REFLECTION")`),
  and `eval_date` (the session's evaluation date)), public attribute access,
  calls, constants, containers and `+ - * /` operators — validated against an
  AST whitelist before evaluation (see the security note) —
  e.g. `"ql.ActualActual(ql.ActualActual.ISMA)"`,
  `"ql.EuropeanExercise(eval_date + 365)"`, or
  `"ql.Schedule(..., qDateGenerationRule('BACKWARD'), ...)"`. Converters
  without a dedicated `$` wrapper (see the table below) are used through
  these expressions.
- Argument values are converted recursively:

| Wrapper | Converts to | Example |
|---------|-------------|---------|
| `$date` | `ql.Date` (ISO) | `{"$date": "2026-12-27"}` |
| `$today` | the session's evaluation date | `{"$today": true}` |
| `$period` | `ql.Period` | `{"$period": "3M"}` |
| `$daycounter` | `ql.DayCounter` | `{"$daycounter": "ACT/365"}` |
| `$calendar` | `ql.Calendar` | `{"$calendar": "TARGET"}` |
| `$frequency` / `$timeunit` / `$weekday` / `$bdc` | ql enums | `{"$bdc": "FOLLOWING"}` |
| `$compounding` | SIMPLE/COMPOUNDED/CONTINUOUS/COMPOUNDEDTHENSIMPLE/SIMPLETHENCOMPOUNDED | `{"$compounding": "CONTINUOUS"}` |
| `$optiontype` | CALL/PUT | `{"$optiontype": "CALL"}` |
| `$dategenerationrule` | `ql.DateGeneration` enum | `{"$dategenerationrule": "BACKWARD"}` |
| `$exercisetype` | `ql.Exercise` enum | `{"$exercisetype": "EUROPEAN"}` |
| `$currency` | `ql.Currency` (111 codes incl. crypto) | `{"$currency": "USD"}` |
| `$settlementtype` / `$settlementmethod` | `ql.Settlement` enums | `{"$settlementtype": "CASH"}` |
| `$barriertype` | `ql.Barrier` enum | `{"$barriertype": "DOWNIN"}` |
| `$averagetype` | `ql.Average` enum | `{"$averagetype": "ARITHMETIC"}` |
| `$position` | `ql.Position` enum | `{"$position": "LONG"}` |
| `$capfloortype` | cap/floor/collar type int | `{"$capfloortype": "CAP"}` |
| `$protectionside` | `ql.Protection` enum | `{"$protectionside": "BUYER"}` |
| `$call` | nested BUILD (inline, not stored) | handles, payoffs, exercises |

- A plain string `"{alias}"` resolves to the object stored under that alias
  in the same session at BUILD/call time — post objects in dependency order.
- Plain scalars, lists and dicts pass through (recursively converted).
- GET returns the posted payload echo plus the built object's typename:
  QuantLib's SWIG objects have no round-trip serialiser like DiffFusion.jl's,
  so the payload **is** the serialised form. Use `call_method_tool` to read
  computed values (dates come back as ISO strings, day counters and
  calendars as display names) — see *Method-call results* below.

### Method-call results

`call_method_tool` serializes results through an ordered dispatch
(`jsonify_result` in `serialization.py`):

1. **Scalars and value types** pass through or convert: dates → ISO strings,
   periods → notation, day counters/calendars → display names.
2. **Flattened financial types** — an ordered registry
   (`_RESULT_FLATTENERS`, most specific first) converts known types to data
   dicts. Currently the CashFlow family: every CashFlow → `{type, date,
   amount}`; Coupons (via `ql.as_coupon`) add `rate`, `nominal`,
   `accrualStartDate`, `accrualEndDate`, `accrualPeriod`, `dayCounter`,
   `accruedAmount` (at the session's evaluation date); FloatingRateCoupons
   (via `ql.as_floating_rate_coupon`) add `index`, `fixingDate`,
   `indexFixing`, `spread`, `gearing`. So `swap.fixedLeg()` returns readable
   coupon dicts instead of opaque proxies. Field access is defensive:
   accessors that raise (e.g. `amount()` on a floating coupon with a missing
   historical fixing) come back as `null` with the reason in an `errors` map
   — one missing fixing never fails the whole leg. Extending flattening
   later = appending a registry entry (mind specificity order) plus tests.
3. **Auto-registration** — any other *owning* QuantLib (SWIG) object in the
   result is stored in the session repository under a deterministic
   **`@`-prefixed alias** encoding provenance — `@{parent}.{method}[{index}]`,
   e.g. `{@ytsh.currentLink}` or `{@swap.someMethod[0]}` — and returned as a
   `"{alias}"` reference string, immediately usable as an argument or call
   target like any user alias. Repeat calls overwrite the same aliases
   (no repository growth). Only owning proxies (`thisown`) are registered:
   non-owning proxies would dangle if their parent object is deleted.
   `get_object_tool` on an `@` alias returns `auto: true` plus `origin`
   metadata (parent, method, index); `list_aliases` shows `@` entries with
   their typenames; `delete_object_tool` removes them individually.
4. **Fallback** — non-owning proxies and unknown objects return
   `{"typename", "repr"}` as before.

Aliases starting with `@` are **reserved**: `post_object_tool` (BUILD and
COPY, single and batch) rejects them with error 1016 (`ReservedAlias`), so
`@` aliases always denote system-registered result objects. Note this makes
method-call results implicitly stateful (registered objects live in the
session until deleted) — an intentional, documented exception to principle 1
above, bounded by the deterministic alias scheme.

### Example workflow (Black-Scholes)

1. `create_session(evaluation_date="2026-12-27")` → `sid` (omit the date to anchor the system today)
2. post `spot` = `{"constructor": "SimpleQuote", "args": [100.0]}`
3. post `yc` = FlatForward over `{"$today": true}, 0.05, {"$daycounter": "ACT/365"}` (reference date = session date)
4. post `vol` = BlackConstantVol over `{"$today": true}`, `{"$calendar": "NULLCALENDAR"}`, 0.2, Act/365
5. post `process` = BlackScholesProcess with `$call`-wrapped
   `QuoteHandle("{spot}")`, `YieldTermStructureHandle("{yc}")`,
   `BlackVolTermStructureHandle("{vol}")`
6. post `option` = VanillaOption with `$call`-wrapped payoff and exercise
   (`{"$call": {"constructor": "ql.EuropeanExercise(eval_date + 365)"}}`)
7. `call_method_tool(sid, "option", "setPricingEngine", args=[{"$call": {"constructor": "AnalyticEuropeanEngine", "args": ["{process}"]}}])`
8. `call_method_tool(sid, "option", "NPV")` → ~10.45 (rate 5%) / ~9.41 (rate 3%)

The full payload sequence is served as `example://black-scholes`.

## Security note (constructor evaluation)

BUILD evaluates constructor expressions against the QuantLib module. Since
the raw-`eval` version of this server was demonstrably escapable
(`ql.__builtins__`, `function.__globals__`, `__class__` walks all reached
full builtins despite `{"__builtins__": {}}`), expressions are now parsed
with `ast` and validated node-by-node against a whitelist
(`serialization._validate_constructor_node`) **before** evaluation:

- **Allowed**: whitelisted names (`ql`, `QuantLib`, `eval_date`, the
  converter functions), public attribute access, calls (no `*args`/`**kwargs`
  expansion), str/int/float/bool/None constants, lists/tuples/dicts, and
  `+ - * /` operators (operands are validated recursively).
- **Rejected** with a self-describing `ValueError` (surfaced as coded error
  1007 on BUILD): dunder/private attributes (`__builtins__`, `__globals__`,
  `__class__`, ...), subscripts, f-strings, comprehensions, lambdas,
  conditionals, comparisons, boolean ops, walrus, starred args, `**`
  expansion, unknown names (`__import__`, `open`, `eval`, ...), and
  non-whitelisted operators.

Every resolution attempt is recorded in the `quantlib_mcp.audit` log
(INFO; rejections at WARNING), and BUILDs are logged with session id, alias
and constructor string. Server entry points route logs to stderr (stdout is
reserved for the MCP stdio protocol).

Residual risk and deployment guidance:

- The whitelist still permits calling public `ql.*` attributes — that is the
  intended capability, but it is not a formal sandbox. A determined attacker
  may find chains through public SWIG attributes; treat the server as
  executing QuantLib code on behalf of its clients.
- The HTTP transport is pinned to `127.0.0.1:8000` in code. **Do not expose
  it through a reverse proxy or bind it to a public interface without adding
  authentication first** — an exposed server lets any client execute
  QuantLib code on the host.
- With LLM clients, remember prompt injection: content the agent reads can
  manipulate it into emitting malicious tool calls, so "the user is trusted"
  does not fully cover the client.
- This remains a local proof of concept, not a hardened deployment. Stronger
  isolation (subprocess with dropped privileges, containers) is the answer if
  clients ever become untrusted.

## Evaluation-date note

Each session carries its own evaluation date, set at `create_session`
(optional ISO `evaluation_date`; default: the system today via
`ql.Date.todaysDate()`, which reads the server's local clock — anchored at
creation, so a session keeps its date for its whole lifetime). Every BUILD
and every `call_method_tool` call anchors the process-global
`ql.Settings.instance().evaluationDate` to the operating session's date
before touching QuantLib, and `$today` wrappers / `eval_date` expressions
resolve to the same date, so curves, processes and prices built in a session
are all consistent with it.

Because `ql.Settings` is process-global while sessions can carry different
dates, all QuantLib-touching operations run under a lock
(`operations._QL_LOCK`) after anchoring — concurrent requests in different
sessions cannot interleave their date settings with each other's pricing.
The trade-off is that QuantLib work is serialized across sessions.
To price the same portfolio as of another date, create a second session
with that `evaluation_date` and re-post the objects.

## Design lineage

This server is a direct port of the author's Julia MCP server
`DiffFusionServerMcp.jl` (Oxygen.jl-based; read-only under
`.julia/DiffFusionServerMcp.jl/` in this workspace), which exposes the
DiffFusion.jl simulation framework through a REST API and an MCP endpoint
sharing one operations layer. **Ported patterns**:

- session-based object repositories with aliases (`create_session`,
  `post_object_tool`, `get_object_tool`, `list_aliases`, batch variants),
- posting operations COPY / BUILD with `override` (BUILD_ASYNC deferred —
  see below),
- `"{alias}"` reference syntax resolved at BUILD time,
- coded error/success responses with the reference's numbering
  (1001–1014 + 1015 MethodCallError + 1016 ReservedAlias; 2001/2002/2004), error messages that
  preserve the underlying error and append recovery hints,
- introspection tools `find_constructors` / `explain_constructor`,
- static documentation resources plus flag-gated bridge tools
  (`SERVE_RESOURCE_TOOLS`) for clients without resource support
  (e.g. Mistral Le Chat/Studio),
- non-blocking, self-describing failure modes (unknown methods list the
  object's available attributes).

**Deliberate divergences**:

- **Construction via `eval()` + typed `$`-wrappers** instead of
  DiffFusion's `serialise`/`deserialise` framework — QuantLib's SWIG
  objects have no equivalent and cannot be pickled (user-specified design).
- **GET returns the payload echo + typename** instead of a round-trip
  serialised object, for the same reason.
- **No BUILD_ASYNC / worker pool / status probes in this round** (deferred
  by decision; the reference dispatches builds via `remotecall` onto a
  `WorkerPool` and probes `Future`s with `build_status_tool`).
- **`call_method_tool` added** — with the earlier coarse tools removed,
  this is the read-out path for computed values; it generalises the
  reference's GET-of-serialised-object.
- FastMCP decorators instead of Oxygen `@tool`; stdio/HTTP transports
  instead of the reference's combined REST + MCP server; no session
  resource templates (`session://...`); repositories start empty (the
  reference pre-populates static objects its serialisation format
  references).
- Coded errors are returned as normal tool results (protocol
  `isError: false`), exactly like the reference server.

## Reconciling with QuantLibXlOil

`src/quantlib_mcp/converters/` contains **copies** of dictionaries and
conversion functions from the QuantLibXlOil fork, adapted to ISO dates and
self-describing errors (each module docstring lists its adaptations). They
are intentionally not imported from QuantLibXlOil; the repository's
$-wrappers reuse them for payload argument conversion, and all converter
functions are additionally available in constructor expressions. The modules
mirror the fork's file layout (one module per domain). A later
reconciliation — e.g. extracting a shared converter core used by both
projects — is possible but out of scope for this PoC. When reconciling,
keep the MCP-side contract stable: ISO date strings at the boundary and
error messages that enumerate valid values.

Ported: all enum-value and instance-returning converters (~60 functions
across 32 modules), including the full currency set (111 codes) and the
fork's full calendar set (verified entry-by-entry against the QuantLib
Python bindings). Deliberately not copied:

- the `@xloil.converter` / `@xloil.returner` / `@xloil.func` Excel layer,
- class/function-returning converters (rounding methods, 1D/2D
  interpolators, VannaVolga double-barrier engine types, Fourier
  integration methods) — these resolve to Python classes/functions, which
  MCP clients pass via `$call` payloads or constructor expressions instead,
- the `qQuoteHandle` converters — redundant with the `$call` wrapper and the
  plain `QuoteHandle` constructor,
- the fork's `BESPOKECALENDAR(...)` / `JOINTCALENDAR(...)` string syntax and
  its name registries (stateful; the joint calendar *rule* enum is ported).

### Adaptation notes (divergences from the fork)

- `UNKNOWN` sentinel keys are kept in the dictionaries but excluded from
  lookup, so passing `"UNKNOWN"` raises the self-describing error.
- Calendar set: the fork's full dictionary (every entry verified against the
  QuantLib Python bindings) plus the MCP aliases; `EURIBOR SWAP CALENDAR` →
  `TARGET`, `LIBOR SWAP CALENDAR` → `UnitedKingdom`, `NETHERLANDS` → `TARGET`
  proxy (the QuantLib Python bindings expose no Netherlands calendar);
  `NYSE`, `SOFR`, `US GOVERNMENTBOND`, `UK`, `GBR`, `TOKYO` kept as aliases.
  The fork's `BESPOKECALENDAR`/`JOINTCALENDAR` entries are excluded (their
  classes need constructor arguments; the registry syntax is out of scope).
- The fork's `ratehelpers.py` defines a second `QL_BOND_PRICE_TYPE` with
  CLEAN/DIRTY **swapped** (CLEAN → Dirty, DIRTY → Clean) — a bug. The port
  keeps a single `qBondPriceType` in `bonds.py` with the correct mapping.
- `capfloor.py` keeps the fork's plain int mapping (0/1/2, equal to
  `ql.CapFloor.Cap/Floor/Collar` in the bindings).
- `QL_COMPOUNDING` (backing `$compounding`) now carries the fork's full
  five entries; the previous inline dictionary in `serialization.py` had
  three. `QL_OPTION_TYPE` (backing `$optiontype`) moved from
  `serialization.py` into `converters/payoffs.py`.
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

358 tests: converter-level tests (ISO round-trips, aliasing, exact 30/360
year fractions, self-describing errors, ~90 parametrized cases covering
every ported enum converter plus the instance-returning ones and the
expanded calendar set), repository/operations unit tests (coded errors
1001/1003/1004/1007/1011/1013/1016, COPY vs BUILD, override, batch, session
evaluation-date anchoring), serialization tests (wrappers incl. the ported
ones, `{alias}` refs, eval constructors incl. `eval_date` and converter
function calls, result JSON-ification), result-serialization tests (leg
flattening incl. defensive missing-fixing handling and forecasts, `@`-
auto-registration incl. determinism, index paths, the `thisown` guard and
parent-deletion survival, hard `@` reservation, entry metadata),
constructor-safety tests (24 blocked escape constructs, legitimate-pattern
regressions, audit logging), and
component tests walking the full Black-Scholes workflow through the tool
functions (npv ≈ 10.45 at r = 5%, ≈ 9.41 at r = 3%, exact T = 1.0 with a
fixed session date) plus introspection, resources and bridge tools.
