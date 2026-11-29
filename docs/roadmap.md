# Roadmap decisions

Decided 2026-11-29 (owner): the Phase 33 "billions of Monte Carlo runs" simulator is dropped. At
20,000 simulations the Monte Carlo error on a 20% chance is about 0.3 percentage points; more runs
do not make the inputs better, and the engine's limit is information, not sample count. A lap-by-lap
strategy simulator can still be built later at a modest size as an engineering project, but it is
not part of the plan to beat a bookmaker.

Work that can improve accuracy against a market: Phase 17 (regime model, plus the champion gate and
the fast predict), Phase 21 (Benter blend with market odds, needs an odds source), Phases 31-32
(penalties, injuries, upgrades, measured against past results), Phase 23 (incident rates) and the
final 2026 evaluation in Phase 30. Phases 18-20, 22, 24-29 are optional or depend on having market
odds and a real edge first.
