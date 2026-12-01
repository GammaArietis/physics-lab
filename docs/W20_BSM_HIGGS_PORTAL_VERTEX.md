# W20 — Higgs portal amplitude and singlet vacuum audit

The W20 run retains all 15 W17/W19 configurations. Twelve yield a portal
correction to the amplitude for any kinematically open tree-level
`h → f f̄` channel. The three W19 upstream failures retain that status.
The partial-width correction divided by the tree-level width ranges from
−1.22626 × 10⁻¹⁰ to −1.22611 × 10⁻²⁰ over the archived configurations.
These are relative contributions evaluated at the archived Higgs mass and
the W19 fixed electroweak vev. W20 computes no total width or experimental
comparison.

## Calculation

Write the portal potential as `λ_HS S² H†H`. At zero singlet background,
the `hSS` coupling has magnitude `2 λ_HS v`. The real singlet has no direct
coupling to the external fermions. For this portal-only correction at fixed
fermion mass and vev, the corresponding one-loop 1PI vertex contribution
vanishes and the external Higgs supplies the entire contribution. The
amplitude receives `δZ_h / 2` relative to tree level, and the partial width
receives `δZ_h` from the interference with the tree amplitude. This also
avoids multiplying by a second residue factor when using the OS field
counterterm.

The code computes

```text
δZ_h = −(2 λ_HS² v² / (16 π²)) × B₀′(m_h²; m_S, m_S)
B₀′(p²; m_S, m_S) = ∫₀¹ dx x(1−x) / [m_S²−p² x(1−x)]
```

W20 checks the integral against its closed form and the archived W19
counterterm. At fixed portal coupling it approaches `1/(6 m_S²)`. This
gives the \(1/m_S^2\) decoupling of the relative width correction. The
real-valued calculation requires `m_h < 2m_S`. The relative shifts are
stored directly so tiny corrections survive floating-point rounding.

## Limit exposed in W19

With an explicit Dirac mass `M` and a singlet Yukawa `y_S`, the mass in a
constant singlet background is `M + y_S S`. For `N` Dirac species including
color and weak multiplicity, the one-loop potential in MSbar gives

```text
T_S = ∂V₁/∂S |₀ = −4 N y_S M³ [log(M²/μ²) − 1] / (16 π²).
```

Every successful case has a nonzero result and nonzero log-scale derivative.
This identifies a missing singlet one-point condition in the full-theory
W19 calculation, which stored a zero singlet tadpole counterterm. Keeping
`⟨S⟩=0` requires a linear scalar counterterm and a renormalization condition.
The same determinant generates an \(S^3\) term. A completion of the full
model needs the allowed scalar operators, a vacuum prescription and
consistent mass and vertex matching. The large full-theory MSbar tadpoles
quoted in the JSON are scheme-dependent and do not give physical vev shifts
without those conditions. This finding limits the earlier W19 closure claim
to the explicit reduced calculations in its report.

The frozen W17/W19 report pair is checked via canonical JSON SHA-256. W20
inherits its input conventions, including the fixed W19 vev. The archived
SMDR bridge field `gf_gev_minus_two` stores the mantissa of the printed
quantity in units of \(10^{-5}\,\mathrm{GeV}^{-2}\). W20 does not use this field.

## Reproduction

```bash
PYTHONPATH=src python tools/run_gauge_yukawa_bsm_higgs_vertex.py
python -m pytest tests/test_gauge_yukawa_bsm_higgs_vertex.py
```

[Machine-readable report](validation/gauge_yukawa_bsm_higgs_vertex_2026-12-01.json)

References

- [Craig, Englert and McCullough, Higgs wave-function corrections (2013)](https://arxiv.org/abs/1305.5251)
- [Sensitivity to new physics, the no-mixing singlet limit (2026)](https://doi.org/10.1140/epjp/s13360-026-08503-w)
- [Martin, effective potential with field-dependent masses (2002), Eq. 1.2](https://arxiv.org/abs/hep-ph/0111209)
