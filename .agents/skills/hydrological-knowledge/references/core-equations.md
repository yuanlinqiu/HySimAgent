# Core VIC equations for interpretation

Use this reference to explain water partitioning, parameter roles and conditional response directions against the VIC 5.1.0 Image baseline; **these are documented formulations, not the executable**.
Read the equation and variables first, then its mechanism, conditional directions and source-specific values, and finally its version qualifications.
Before interpreting a current parameter value, establish whether it is an original dataset value, a calibrated value or a manual edit.
The baseline manual is pinned to commit `14a371a8dbee7ea834152f8ac65e2d6d54a9c30a`; parameter meanings are documented in [O03](provenance/extracts/source_cards/O03.md#soil-and-baseflow-parameters).

**Evidence convention:** `Documented` identifies source equations, definitions and reported values; `Inference` identifies reasoning or semantic correspondence; `Unresolved` identifies an unestablished mapping or retained discrepancy.
In variable tables, a documented state/flux definition does not imply a verified current output identifier, and an inferred parameter correspondence does not establish implementation equivalence.
ATBD means O23, version 1.2, cover dated 2009-06-19, officially cited as Gao et al. (2010), a non-peer-reviewed technical document used here for equations and variable definitions.
Its E01-E46 labels are local extraction identifiers, not published equation numbers; all PDF page numbers below are physical pages. See [O23 identity and equation inventory](provenance/extracts/source_cards/O23.md#identity-version-and-evidence-package).
P02 is historical VIC-2L (1994), P03 its three-layer extension (1996), P11 historical routing (1998), P28 VIC 4.0.4, and P37 VIC 4.1.2.g; their values remain attached to those formulations.
The corresponding [P02](provenance/extracts/source_cards/P02.md#equations-tables-and-definitions-checked-t3-2026-11-11), [P03](provenance/extracts/source_cards/P03.md#equations-tables-and-definitions-checked-t3-2026-11-11), [P11](provenance/extracts/source_cards/P11.md#equations-tables-and-definitions-checked-t3-2026-11-11), [P28](provenance/extracts/source_cards/P28.md#equations-tables-and-definitions-checked-t3-2026-11-11) and [P37](provenance/extracts/source_cards/P37.md#equations-tables-and-definitions-checked-t3-2026-11-11) cards record the checked scope.
Existing module Skills and the actual version's code govern current configuration, interfaces and runtime behavior; neither was inspected for this reference, and no implementation conflict is declared resolved. Scientific disagreements retain both sources and their conditions; see the [conflict policy and register](provenance/extracts/cross_source_evidence_20261104.md#conflict-handling-and-implementation-authority).

## 1. Variable infiltration curve and direct runoff

### 1.1 Distribution of infiltration capacity

**Equation (Documented):**

```text
i = i_m * [1 - (1 - A)^(1/b_i)]
```

Sources: [ATBD p. 10, E12 (locator)](provenance/normalized/O23/atbd.md#pdf-page-10); [P02 p. 5, Eq. 13 (locator)](provenance/normalized/P02/paper.md#pdf-page-05); [P28 p. 3, Eq. 4 (locator)](provenance/normalized/P28/paper.md#pdf-page-03).

**Variables:**

| Symbol | Meaning | Units | VIC 5.1.0 parameter (or state/flux) | Status |
|---|---|---|---|---|
| `i`, `i_m` | Point capacity and maximum capacity over the represented area | Water depth; ATBD mm | Derived capacities, not `Ksat` | Documented definitions |
| `A` | Fraction of area with capacity below `i` | 1 | Subgrid distribution coordinate | Documented |
| `b_i` (`b` in P28) | Shape of the capacity distribution | 1 | `infilt`, O03 line 37 | Inference: semantic mapping |

**What it means (Inference, basis stated):**
The curve represents unequal storage capacities within one modeled area, so different fractions saturate at different amounts of supplied water. For a fixed interior area fraction and fixed `i_m`, increasing `b_i` lowers the capacity ordinate through the exponent `1/b_i`. Equivalently, a given relative capacity threshold covers more low-capacity area; this supports greater saturation-excess runoff under otherwise comparable storage and rainfall conditions, consistent with [P28 p. 3, paragraph 15 (locator)](provenance/normalized/P28/paper.md#pdf-page-03) and [O21 Definitions, line 21](provenance/normalized/O21/Definitions.md#b_infilt).

**Direction of effect (Inference, basis stated):**

| Parameter | Effect of increasing it | Basis | Conditions |
|---|---|---|---|
| `infilt` | More low-capacity area, earlier saturation of that area, and more direct runoff for comparable rainfall | E12 exponent; P28 p. 3; O21 Definitions line 21 | Hold soil capacity, antecedent state and precipitation support comparable; saturated-limit runoff can already be capacity-limited |
| `i_m` (derived) | Raises capacity at every fixed `A` | Multiplicative `i_m` in E12 | Fixed shape; `i_m` also depends on capacity and `b_i` in section 1.2 |

**Documented ranges and starting values:**

| Source and version | Statement | Locator |
|---|---|---|
| O21, pinned 5.1.0 manual | `b_infilt`: `1e-5` to `0.4`; `0.2` often used as a starting value | [Definitions line 21](provenance/normalized/O21/Definitions.md#b_infilt) |
| O08, historical 4.2.d | `b_inf`: greater than `0` to approximately `0.4` | [Soil calibration block 6](provenance/normalized/O08/calibrate_soil_4.2.d.md#block-0006) |
| P28, VIC 4.0.4 | `b`: `0.001-0.8`, sampled range | [p. 6, Table 2 (locator)](provenance/normalized/P28/paper.md#pdf-page-06) |
| P37, VIC 4.1.2.g | `INFILT`: `0.001-0.4`, sampled range | [p. 8, Table 3](provenance/normalized/P37/paper.md#pdf-page-08) |

**Conditions, versions and conflicts:**
The source-specific intervals describe different uses and are not combined into a new prior. [X19](provenance/extracts/cross_source_evidence_20261104.md#x19) preserves the Image example's conflicting mm/day label: the curve-shape meaning is dimensionless, not a rainfall rate. O03 and the Classic semantic supplement document the same role ([O22 SoilParam line 34](provenance/normalized/O22/SoilParam.md)).

### 1.2 Maximum capacity, porosity and soil thickness

**Equation (Documented):**

```text
ATBD E13 / P03 Eq. 8: i_m = (1 + b_i) * theta_s * abs(z)
P02 Eq. 17:           W1^c = i_m / (1 + b_i)
P28 Eq. 3:            Wi_max = thick_i * phi_i
```

Sources: [ATBD p. 10, E13 (locator)](provenance/normalized/O23/atbd.md#pdf-page-10); [P03 p. 5, Eq. 8 (locator)](provenance/normalized/P03/paper.md#pdf-page-05); [P02 p. 6, Eq. 17 (locator)](provenance/normalized/P02/paper.md#pdf-page-06); [P28 p. 3, Eq. 3 (locator)](provenance/normalized/P28/paper.md#pdf-page-03) and its [checked card](provenance/extracts/source_cards/P28.md#equations-tables-and-definitions-checked-t3-2026-11-11).

**Variables:**

| Symbol | Meaning | Units | VIC 5.1.0 parameter (or state/flux) | Status |
|---|---|---|---|---|
| `theta_s`, `phi_i` | Porosity of the represented soil region/layer | Volume fraction | Derived soil property; no direct field asserted | Documented definition; Unresolved direct input |
| `abs(z)` | Depth of the region to which the curve applies | Length; ATBD labels m | Candidate `depth` only for matching individual layer | Inference; cumulative-depth mapping Unresolved |
| `thick_i` | Individual layer thickness in P28 | m in its Table 2 | `depth[i]`, O03 line 47 | Inference: semantic mapping |
| `W1^c`, `Wi_max` | Maximum water storage in the specified region/layer | Water depth | Derived capacity, not layer thickness | Documented |
| `b_i`, `i_m` | Shape and maximum point capacity | 1; water depth | `infilt`; derived capacity | Inference for `infilt`; Documented quantities |

**What it means (Inference, basis stated):**
Thickness multiplied by porosity gives water-holding capacity on a consistent length basis; the factor `1+b_i` relates mean capacity to the maximum point capacity. Consequently, changing `b_i` at fixed mean storage capacity also changes `i_m`, so a fixed-`i_m` curve comparison is not a complete parameter perturbation. P03 applies the bare-evaporation curve to the thin surface layer but the runoff curve to the combined upper region; the relevant depth therefore depends on the process ([P03 pp. 5-6, Eqs. 8-12 (locator)](provenance/normalized/P03/paper.md#pdf-page-05)).

**Direction of effect (Inference, basis stated):**

| Parameter | Effect of increasing it | Basis | Conditions |
|---|---|---|---|
| `depth` | Increases maximum water storage | P28 Eq. 3; E13; O03 line 47 | Fixed porosity and same layer/region definition |
| `theta_s` / `phi_i` | Increases water-holding capacity | Multiplication by porosity | Fixed thickness; no density conversion assumed |
| `infilt` | Increases maximum point capacity at fixed mean capacity while changing its distribution | E13 and P02 Eq. 17 | Does not imply lower runoff; section 1.1 describes the distribution effect |

**Documented ranges and starting values:**

| Source and version | Statement | Locator |
|---|---|---|
| O08, historical 4.2.d | Individual soil depths typically `0.1-1.5 m` | [Block 7](provenance/normalized/O08/calibrate_soil_4.2.d.md#block-0007) |
| P28, VIC 4.0.4 | `thick1`: `0.01-0.5 m`; `thick2` and `thick3`: `0.1-2 m` each | [p. 6, Table 2 (locator)](provenance/normalized/P28/paper.md#pdf-page-06) |
| P37, VIC 4.1.2.g | `Depth1`: `0.01-0.5 m`; `Depth2`: `Depth1+0.1` to `Depth1+4 m`; `Depth3`: `0.1-4 m` | [p. 8, Table 3](provenance/normalized/P37/paper.md#pdf-page-08) |

**Conditions, versions and conflicts:**
Retain [X47](provenance/extracts/cross_source_evidence_20261104.md#x47): ATBD labels `z` in m and `i_m` in mm without displaying the conversion; P28's printed capacity identity likewise needs consistent units. [X05](provenance/extracts/cross_source_evidence_20261104.md#x05) supplies related dimensional context, not a repaired formula. P37's dependent `Depth2` bounds remain as printed, not reinterpreted as a cumulative interface depth; see the [checked inventory](provenance/extracts/source_cards/P37.md#table-3-complete-43-parameter-inventory).

### 1.3 Direct runoff below and above the capacity limit

**Equation (Documented):**

```text
P02 Eq. 18a, i_0 + P*Dt >= i_m:
Qd*Dt = P*Dt - W1^c + W1^-
P02 Eq. 18b, i_0 + P*Dt <= i_m:
Qd*Dt = P*Dt - W1^c + W1^- + W1^c * [1 - (i_0 + P*Dt)/i_m]^(1+b_i)

ATBD E19, P + i_0 <= i_m:
Q_d = P - z_2*(theta_s-theta_2) + z_2*theta_s*[1-(i_0+P)/i_m]^(1+b_i)
ATBD E19, P + i_0 >= i_m:
Q_d = P - z_2*(theta_s-theta_2)
```

Sources: [P02 p. 6, Eq. 18a-b (locator)](provenance/normalized/P02/paper.md#pdf-page-06); [ATBD p. 11, E19 (locator)](provenance/normalized/O23/atbd.md#pdf-page-11); [P03 p. 5, Eqs. 9-10 (locator)](provenance/normalized/P03/paper.md#pdf-page-05) retains explicit `Dt` with the combined-upper-region notation.

**Variables:**

| Symbol | Meaning | Units | VIC 5.1.0 parameter (or state/flux) | Status |
|---|---|---|---|---|
| `P`, `Qd`, `Dt` in P02 | Surface precipitation, direct runoff rate, interval | Length/time; length/time; time | Forcing and flux; time support | Documented |
| `P`, `Q_d` in E19 | Precipitation/throughfall and direct runoff as printed | ATBD water depth, mm | Forcing and flux | Documented; cross-form time support Unresolved |
| `W1^-`, `W1^c` | Initial upper store and maximum upper store | Water depth | State and derived capacity | Documented |
| `i_0`, `i_m`, `b_i` | Current-state capacity coordinate, maximum, shape | Water depth; water depth; 1 | Derived coordinates; `infilt` | Documented; Inference for parameter mapping |
| `z_2`, `theta_2`, `theta_s` | Combined upper-region depth, its mean moisture, porosity | Length; volume fractions | Not automatically individual `depth[2]` | Documented P03 definitions; direct mapping Unresolved |

**What it means (Inference, basis stated):**
The capacity-exceeded branch allocates water to the remaining upper storage deficit, with the remainder becoming direct runoff. Below that limit, the additional power term represents the heterogeneous area that can still accept water. At the shared endpoint the power term vanishes, so the two printed branches agree; this follows directly from Eq. 18 and E19. For vegetation, P02 substitutes throughfall for precipitation ([P02 p. 7, section 2.5 (locator)](provenance/normalized/P02/paper.md#pdf-page-07)).

**Direction of effect (Inference, basis stated):**

| Parameter or state | Effect of increasing it | Basis | Conditions |
|---|---|---|---|
| Antecedent storage | Reduces remaining storage and increases saturation-excess opportunity | `-W1^c+W1^-`; E19 deficit term | Update `i_0` consistently with the same state |
| `infilt` | Increases direct-runoff tendency through the capacity distribution | E12/E19; P28 p. 3; O21 Definitions line 21 | Comparable capacity, state and water input; not an isolated change of the exponent alone |
| Capacity through `depth` | Reduces the capacity-exceeded branch's runoff at fixed initial water amount | Negative `W1^c` term in Eq. 18a | Both comparisons remain on that branch; other fluxes held fixed |

**Documented ranges and starting values:**
The source-specific `infilt` and depth values are in [section 1.1](core-equations.md#11-distribution-of-infiltration-capacity) and [section 1.2](core-equations.md#12-maximum-capacity-porosity-and-soil-thickness); these equations supply no separate universal starting moisture.

**Conditions, versions and conflicts:**
P02 uses rates times `Dt`; E19 prints accumulated depths. Their upper-store and depth definitions must remain attached ([X47](provenance/extracts/cross_source_evidence_20261104.md#x47)). The separate bottom-layer overflow expression after P02 Eq. 22b mixes depth and rate ([X60](provenance/extracts/cross_source_evidence_20261104.md#x60)); it is not part of the direct-runoff equation above.

## 2. ARNO baseflow

### 2.1 Linear recession and nonlinear wet branch

**Equation (Documented):**

```text
P02 Eq. 21a, 0 <= W2^- <= Ws*W2^c:
Qb = Ds*Dm*W2^- / (Ws*W2^c)
P02 Eq. 21b, W2^- >= Ws*W2^c:
Qb = Ds*Dm*W2^- / (Ws*W2^c)
     + (Dm-Ds*Dm/Ws) * [(W2^- - Ws*W2^c)/(W2^c-Ws*W2^c)]^2

ATBD E20, 0 <= theta_3 <= W_S*theta_s:
Q_b = D_S*D_m*theta_3 / (W_S*theta_s)
ATBD E20, theta_3 >= W_S*theta_s:
Q_b = D_S*D_m*theta_3 / (W_S*theta_s)
      + (D_m-D_S*D_m/W_S) * [(theta_3-W_S*theta_s)/(theta_s-W_S*theta_s)]^2
```

Sources: [P02 p. 6, Eq. 21a-b and Figure 3 (locator)](provenance/normalized/P02/paper.md#pdf-page-06); [ATBD p. 11, E20 (locator)](provenance/normalized/O23/atbd.md#pdf-page-11). Both print the exponent as the literal `2`.

**Variables:**

| Symbol | Meaning | Units | VIC 5.1.0 parameter (or state/flux) | Status |
|---|---|---|---|---|
| `Dm`, `D_m` | Maximum baseflow at maximum lower storage | Length/time; ATBD mm/day | `Dsmax`, O03 line 39 | Inference: semantic mapping |
| `Ds`, `D_S` | Fraction of maximum baseflow at transition | 1 | `Ds`, O03 line 38 | Inference: semantic mapping |
| `Ws`, `W_S` | Fraction of maximum lower moisture at transition | 1 | `Ws`, O03 line 40 | Inference: semantic mapping |
| `W2^-`, `W2^c` | Initial lower-layer store and capacity | Water depth | State and capacity | Documented |
| `theta_3`, `theta_s` | Lower-layer volumetric moisture and porosity | Volume fractions | State and soil property | Documented; storage conversion must match depth |
| `Qb`, `Q_b` | Bottom-layer baseflow | Length/time | Flux | Documented |
| Literal `2`; modern `c` | Published power; configurable exponent role in manual | 1 | `c`, O03 line 41 | Documented comparison; arbitrary-`c` formula Unresolved |

**What it means (Inference, basis stated):**
The transition is the point `(Ws*W2^c, Ds*Dm)`, where a straight recession branch joins a rising nonlinear branch; Figure 3 places the fully wet endpoint at `(W2^c, Dm)`. The normalized linear slope is controlled by `Ds/Ws`, while the dimensional slope also includes `Dm/W2^c`. P02 explicitly states `Ds <= Ws`: the quadratic coefficient is then nonnegative, and equality removes the nonlinear contribution, producing the straight line shown in Figure 3. With a strictly positive quadratic coefficient, the wet branch steepens smoothly after the transition; substitution and differentiation of Eq. 21 give these properties.

**Direction of effect (Inference, basis stated):**

| Parameter | Effect of increasing it | Basis | Conditions |
|---|---|---|---|
| `Ds` | Raises the low-moisture slope and transition discharge | `Ds*Dm/(Ws*W2^c)` and transition ordinate | Fixed `Dm`, `Ws`, capacity and lower storage; retain P02's `Ds <= Ws` geometry |
| `Ws` | Moves nonlinear onset to wetter storage and lowers the linear slope | Transition abscissa; division by `Ws` | Fixed `Ds`, `Dm`, capacity; slope comparison below both thresholds |
| `Dsmax` | Scales both branches and raises the fully wet maximum | `Dm` multiplies both terms | Same relative moisture and curve shape |
| `c` | A larger positive power suppresses an interior normalized power term | P02's squared wetness term; [O03 line 41](provenance/normalized/O03/Params.md) defines the exponent role | Conditional mathematical comparison only if the selected formulation retains that term with free `c`; not a verified 5.1.0 expression |
| Bottom `depth` | Raises absolute storage at onset if capacity grows proportionally | `Ws*W2^c`; section 1.2 | Fixed porosity and `Ws`; does not alone determine a hydrograph peak time |

**Documented ranges and starting values:**

| Source and version | Statement | Locator |
|---|---|---|
| O21, pinned 5.1.0 | `Ds`: initial `0.001` may be used; typically small and less than `1` | [Definitions line 55](provenance/normalized/O21/Definitions.md#ds) |
| O21, pinned 5.1.0 | `Ws`: typically greater than `0.5`; initial `0.9` can be used | [Definitions line 176](provenance/normalized/O21/Definitions.md#ws) |
| O21, pinned 5.1.0 | `Dsmax` can be estimated as `Ksat` times cell slope; layer averaging may cover the baseflow layers; slope distances require matching units | [Definitions line 58](provenance/normalized/O21/Definitions.md#dsmax) |
| O08, historical 4.2.d | `Ds` and `Ws`: greater than `0` to `1`; `Dsmax`: greater than `0` to approximately `30 mm/day`, dependent on conductivity | [Blocks 3-5](provenance/normalized/O08/calibrate_soil_4.2.d.md#block-0003) |
| P37, VIC 4.1.2.g | `Ds`: `0.00005-1`; `Ws`: `0.0009-1`; `DsMAX`: `1-50 mm/day`; `c`: `1-4` | [p. 8, Table 3](provenance/normalized/P37/paper.md#pdf-page-08) |
| O03 and O22, pinned 5.1.0 | `c` is normally set to `2`, as manual wording | [Params line 41](provenance/normalized/O03/Params.md); [SoilParam line 38](provenance/normalized/O22/SoilParam.md) |

**Conditions, versions and conflicts:**
**Inference from the printed denominators:** the P02 wet-branch interval requires `0 < Ws < 1`; the tabulated endpoint `Ws=1` has an Unresolved limiting implementation convention. Keep the fixed historical square and the manual's configurable `c` separate; P02's unrelated atmospheric `c` is not this exponent. Historical mm/day versus mm/timestep wording remains [X51](provenance/extracts/cross_source_evidence_20261104.md#x51), and overflow remains [X60](provenance/extracts/cross_source_evidence_20261104.md#x60).

### 2.2 Historical alternative coefficients and the NIJSSEN2001 interpretation

**Equation (Documented):**

```text
P28 Eq. 1, 0 <= W3 <= d3:       Qb = d1*W3
P28 Eq. 1, d3 <= W3 <= W3max:   Qb = d1*W3 + d2*(W3-d3)^d4
```

Sources: [P28 p. 3, Eq. 1 (locator)](provenance/normalized/P28/paper.md#pdf-page-03) and its [T3 equation transcription](provenance/extracts/source_cards/P28.md#equations-tables-and-definitions-checked-t3-2026-11-11); [ATBD p. 11, E20 (locator)](provenance/normalized/O23/atbd.md#pdf-page-11) is a structural comparison, not the same coefficient definition.

**Variables:**

| Symbol | Meaning | Units | VIC 5.1.0 parameter (or state/flux) | Status |
|---|---|---|---|---|
| `d1`, `d2` | Linear and nonlinear coefficients | Table 2 prints day^-1 for both | No verified conversion to ordinary `Ds`, `Dsmax` | Documented labels; `d2` dimensions Unresolved |
| `d3`, `W3`, `W3max` | Threshold, actual lower store, maximum lower store | mm | Threshold/state/capacity; `d3` is not `Ws` | Documented; parameter transform Unresolved |
| `d4` | Nonlinear exponent | Dimensionless role | Candidate exponent counterpart of `c` | Inference by role; exact assignment Unresolved |
| `D1-D4` in the manual | Alternative meanings of `Ds`, `Dsmax`, `Ws`, `c`, respectively | Not fully supplied in the note | Same input names under NIJSSEN2001 | Documented reinterpretation, O03 line 69 |

**What it means (Inference, basis stated):**
P28 separates a linear lower-storage response from an additional power term activated above an absolute storage threshold. Increasing a coefficient scales its own contribution, whereas shifting the threshold changes when the additional contribution appears; this follows from Eq. 1. The roles resemble ARNO's two branches, but the absolute threshold and dimensional nonlinear coefficient are not fractions of capacity or maximum flow.

**Direction of effect (Inference, basis stated):**

| Parameter | Effect of increasing it | Basis | Conditions |
|---|---|---|---|
| Historical `d1` | Raises the linear contribution | `d1*W3` | Fixed lower storage |
| Historical `d2` | Raises the nonlinear contribution | `d2*(W3-d3)^d4` | Above threshold, positive exponent and consistent units |
| Historical `d3` | Delays nonlinear onset to a larger store | Branch condition and storage excess | Fixed storage, positive `d2` and `d4` |

**Documented ranges and starting values:**
P28, VIC 4.0.4, [p. 6 Table 2 (locator)](provenance/normalized/P28/paper.md#pdf-page-06), samples `d1=0-1 day^-1`, `d2=0-1 day^-1` as printed, `d4=1-4`, and `d3=0-(W3 x porosity)`.
The same table's footnote lists `d3` maxima of `933`, `944`, `938` and `811 mm` for its driest, dry, wet and wettest basins, respectively; these are separate historical values, not modern ARNO bounds.

**Conditions, versions and conflicts:**
**Unresolved:** NIJSSEN2001 reinterprets `Ds`, `Dsmax`, `Ws`, `c` as `D1-D4`, but neither [O03 line 69](provenance/normalized/O03/Params.md) nor [O22 line 66](provenance/normalized/O22/SoilParam.md) supplies the complete conversion to the published P28 values. **Inference from Eq. 1:** the nonlinear coefficient's dimensions depend on the power ([X65](provenance/extracts/cross_source_evidence_20261104.md#x65)); the meaning of the printed threshold upper bound remains Unresolved in [X66](provenance/extracts/cross_source_evidence_20261104.md#x66).

## 3. Interlayer drainage and soil-water movement

### 3.1 Moisture-dependent hydraulic drainage

**Equation (Documented):**

```text
P02 Eq. 20: Q12 = Ks * [(W1 - theta_r)/(W1^c - theta_r)]^(2/Bp + 3)
P28 Eq. 2:  Q_i,i+1 = ks_i * [(Wi - theta_ri)/(Wi_max - theta_ri)]^exp_i
O03:        expt = 3 + 2/lambda
O21:        n = 3 + 2*b   (b is the soiltext retention-curve slope)
```

Sources: [P02 p. 6, Eq. 20 (locator)](provenance/normalized/P02/paper.md#pdf-page-06); [P28 p. 3, Eq. 2 (locator)](provenance/normalized/P28/paper.md#pdf-page-03); [O03 Params line 42](provenance/normalized/O03/Params.md); [O22 SoilParam line 39](provenance/normalized/O22/SoilParam.md); [O21 soiltext original normalized lines 34 and 41 (project notes)](provenance/normalized/O21/soiltext.md).
The bare-soil class suffix `[N+1]` in P02 is suppressed here. Its Eq. 20 prints `W1` without a start/end superscript; the earlier added `^-` was a transcription error, corrected in [IR05](provenance/extracts/cross_source_evidence_20261104.md#ir05). This expression alone does not establish the time at which storage is sampled.
[ATBD pp. 10-11, E16-E18 (locator)](provenance/normalized/O23/atbd.md#pdf-page-10) supplies conductivity and transport context, but does not print this constitutive power law; the [O21 card](provenance/extracts/source_cards/O21.md#complete-sample-soil-texture-table) also records its manual exponent conversion.

**Variables:**

| Symbol | Meaning | Units | VIC 5.1.0 parameter (or state/flux) | Status |
|---|---|---|---|---|
| `Ks`, `ks_i` | Saturated hydraulic conductivity | Length/time; P28 mm/day | `Ksat`, mm/day | Inference: semantic mapping |
| `W1`, `Wi`, `W1^c`, `Wi_max` | Water storage and maximum storage in the draining region; P02 Eq. 20 does not mark a start/end time | Water depth | States and capacities | Documented symbols; sampling time not established by this expression |
| `theta_r`, `theta_ri` | Residual water term in the storage normalization | Same depth unit as `W` here | `resid_moist` is volumetric, not a direct substitution | Documented source convention; conversion Unresolved |
| `Bp`, `lambda` | Source-specific pore-size parameters | 1 | Related to exponent role, not `expt` itself | Documented definitions; exact cross-source identity Unresolved |
| `exp_i`, `n`, `expt` | Conductivity power | 1 | `expt` | Inference for paper mapping; Documented manual identities |
| `b` in `soiltext` | Retention-curve slope in log space | 1 | Used by the documented `n` relation; not `infilt` | Documented |
| `Q12`, `Q_i,i+1` | Drainage from an upper to an adjacent lower layer | Length/time | Interlayer flux | Documented |

**What it means (Inference, basis stated):**
The residual-normalized moisture ratio determines how strongly unsaturated drainage is reduced below saturated conductivity. At saturation the ratio reaches unity and the power-law flux reaches `Ks`; for an interior ratio, a larger positive exponent reduces drainage, directly from P02 Eq. 20 and P28 Eq. 2. Thus `Ksat` scales the flux while `expt` shapes its moisture dependence, and the residual term changes the reference interval rather than acting as a simple multiplier.

**Direction of effect (Inference, basis stated):**

| Parameter | Effect of increasing it | Basis | Conditions |
|---|---|---|---|
| `Ksat` | Increases instantaneous drainage proportionally | Leading factor in Eq. 20 / Eq. 2 | Same moisture ratio and exponent; subsequent storage feedback excluded |
| `expt` | Reduces unsaturated drainage; leaves the saturated endpoint unchanged | A number strictly between zero and one decreases under a larger power | Positive exponent; residual < current storage < capacity |
| Residual moisture | Lowers effective saturation and drainage at fixed actual storage | Derivative of `(W-r)/(Wmax-r)` has sign of `W-Wmax` | Compare residuals on the same depth basis, with fixed layer thickness and `Wmax` |
| `depth` through capacity | Lowers the normalized ratio at fixed water depth | Capacity in denominator; P28 Eq. 3 | Fixed residual depth and actual water amount; not fixed relative saturation |

**Documented ranges and starting values:**

| Source and version | Statement | Locator |
|---|---|---|
| O21/O03, pinned 5.1.0 | `expt` should exceed `3`; no universal `Ksat` starting value is supplied | [Definitions lines 61 and 69](provenance/normalized/O21/Definitions.md#expt); [Params lines 42-43](provenance/normalized/O03/Params.md) |
| P28, VIC 4.0.4 | `ks`: `1-10000 mm/day`; `exp`: `8-30`; the experiment shares each across layers | [p. 6, Table 2 and design (locator)](provenance/normalized/P28/paper.md#pdf-page-06) |
| P37, VIC 4.1.2.g | Each layer's `Ksat`: `1-10000 mm/day`; `Expt`: `5-30`; volumetric residual moisture: `0.02-0.109` | [p. 8, Table 3](provenance/normalized/P37/paper.md#pdf-page-08) |
| O21, pinned 5.1.0 | Residual moisture `0 mm/mm` is the documented Campbell special case | [Definitions lines 127-129](provenance/normalized/O21/Definitions.md#resid_moist) |

**Conditions, versions and conflicts:**
**Documented version change:** the 5.1.0 rc1 release note replaces a rate held constant from step-beginning upper moisture with exact integration, addressing excessive drainage for steep curves and high moisture ([O01 lines 73-77](provenance/normalized/O01/ReleaseNotes.md#vic-510-rc1)). Brooks-Corey versus Campbell naming and residual-water conventions remain [X45](provenance/extracts/cross_source_evidence_20261104.md#x45); the printed exponent relations do not establish that all pore indices are identical. P28's conflicting statements about whole-basin baseflow response to `exp` remain [X68](provenance/extracts/cross_source_evidence_20261104.md#x68); the table above concerns the local equation with fixed moisture.

### 3.2 Vertical redistribution and the meaning of a layer average

**Equation (Documented):**

```text
partial(theta)/partial(t)
  = partial[D(theta)*partial(theta)/partial(z)]/partial(z)
    + partial[K(theta)]/partial(z)
```

Sources: [ATBD p. 10, E16 (locator)](provenance/normalized/O23/atbd.md#pdf-page-10); [P03 p. 5, Eq. 2 (locator)](provenance/normalized/P03/paper.md#pdf-page-05).

**Variables:**

| Symbol | Meaning | Units | VIC 5.1.0 parameter (or state/flux) | Status |
|---|---|---|---|---|
| `theta` | Volumetric soil-water content | m3/m3 | Moisture state | Documented |
| `D(theta)` | Soil-water diffusivity | Length^2/time; ATBD mm2/day | No verified direct parameter; not automatically `phi_s` | Documented meaning; input mapping Unresolved |
| `K(theta)` | Unsaturated hydraulic conductivity | Length/time; ATBD mm/day | Derived conductivity, distinct from saturated `Ksat` | Documented; constitutive mapping conditional on section 3.1 |
| `z`, `t` | Vertical coordinate and time | ATBD m and day-based coefficients | Coordinate/time, not an input pair | Documented; mixed length convention Unresolved |
| `z1`, `z2`, `z3` in P03 | Positive interface depths; coordinate is negative downward | Length | Individual `depth` values require matching intervals | Documented; direct index mapping Unresolved |

**What it means (Inference, basis stated):**
The conductivity term represents gravity-related transport, while the diffusivity term permits redistribution according to moisture gradients. P03's discussion allows upward redistribution from a wetter lower region and no diffusion when the two regions have equal volumetric moisture ([p. 6 (locator)](provenance/normalized/P03/paper.md#pdf-page-06)). Its `theta2` averages the entire upper region down to `z2`, whereas the lowest region occupies the thickness between `z2` and `z3`; these meanings prevent interpreting every subscript as a modern individual layer ([P03 Eqs. 6 and 14](provenance/extracts/source_cards/P03.md#equations-tables-and-definitions-checked-t3-2026-11-11)).

**Direction of effect (Inference, basis stated):**

| Parameter or quantity | Effect of increasing it | Basis | Conditions |
|---|---|---|---|
| `D(theta)` | Strengthens the diffusive contribution for a fixed nonzero moisture gradient | Diffusive term; P03 p. 6 redistribution description | No universal upward/downward sign; gradient and coordinate convention matter |
| `Ksat` through `K(theta)` | Strengthens gravity drainage in the power-law interpretation | Section 3.1 leading conductivity factor | Fixed effective saturation; this PDE alone does not define `K(theta)` |
| Layer thickness | More water is associated with the same volumetric content | Layer-average/storage definitions, P03 Eqs. 6 and 14 | Match cumulative boundaries to individual thicknesses |

**Documented ranges and starting values:**
Thickness and conductivity intervals retain their separate sources in [section 1.2](core-equations.md#12-maximum-capacity-porosity-and-soil-thickness) and [section 3.1](core-equations.md#31-moisture-dependent-hydraulic-drainage); no range for a current `D(theta)` parameter is established by these passages.

**Conditions, versions and conflicts:**
P03 describes Clapp-Hornberger relations but does not print their complete constitutive laws here; [O21 Definitions line 124](provenance/normalized/O21/Definitions.md#phi_s) calls `phi_s` future/unimplemented in its historical wording, so this PDE is not evidence of an active 5.1.0 diffusion option. P03 Eq. 4's printed averaging denominator `z_i` remains [X80](provenance/extracts/cross_source_evidence_20261104.md#x80). Also, [ATBD E17, p. 11 (locator)](provenance/normalized/O23/atbd.md#pdf-page-11) prints a positive upper-boundary diffusion term where [P03 Eqs. 3/5, p. 5 (locator)](provenance/normalized/P03/paper.md#pdf-page-05) print a negative one; intended reconciliation is Unresolved under [X81](provenance/extracts/cross_source_evidence_20261104.md#x81), and those integrated expressions are not substituted for each other.

## 4. Evapotranspiration components and canopy resistance

### 4.1 Area-weighted ET and the five-component total

**Equation (Documented):**

```text
E = sum(n=1..N, C_n*(E_c,n + E_t,n)) + C_(N+1)*E_1
sum(n=1..N+1, C_n) = 1
```

Sources: [ATBD p. 8, E03 (locator)](provenance/normalized/O23/atbd.md#pdf-page-08); [P02 p. 7, Eq. 23 (locator)](provenance/normalized/P02/paper.md#pdf-page-07).
**Documented current component definition:** the pinned 5.1.0 [O08 FAQ Q8, lines 72-74](provenance/normalized/O08/FAQ.md) defines actual ET as grid-cell-averaged canopy evaporation, transpiration, soil evaporation, canopy snow sublimation and ground snow sublimation. It also explains that wet-canopy evaporation/sublimation with zero canopy resistance can allow actual ET to exceed the current-landscape PET.

**Variables:**

| Symbol | Meaning | Units | VIC 5.1.0 parameter (or state/flux) | Status |
|---|---|---|---|---|
| `C_n`, `C_(N+1)` | Vegetation-tile and bare-soil area shares | 1 | `Cv` for vegetation-tile share, O03 line 85 | Inference: semantic mapping |
| `N` | Vegetation surface classes/tiles in the historical sum | Count | `Nveg` role; class/tile identity needs care | Inference; universal class-count equality Unresolved |
| `E_c,n`, `E_t,n`, `E_1` | Canopy evaporation, transpiration, bare-soil evaporation | Same water-depth/time support | Component fluxes | Documented |
| `E` | Historical area-averaged total of these terms | ATBD mm; P02 length/time | ET flux/interval amount according to support | Documented; not a complete modern snow-component formula |

**What it means (Inference, basis stated):**
Each component contributes according to the area it represents, so a tile flux must be distinguished from a cell-average flux. The historical equation explains the liquid-water partition; FAQ Q8 adds the two snow-sublimation components to the modern total definition. A discrepancy between total ET and a three-component sum can therefore reflect omitted snow fluxes, based on those two documented definitions, rather than an unexplained water loss.

**Direction of effect (Inference, basis stated):**

| Parameter or quantity | Effect of increasing it | Basis | Conditions |
|---|---|---|---|
| A tile's `Cv` | Increases its contribution relative to the area it replaces | Linear weights in E03 / Eq. 23 | Other fractions compensate; total ET rises only if the replacing tile has larger ET |
| Any component flux | Increases the corresponding ET contribution | Positive component sum | Same area and time support; do not count a component twice |

**Documented ranges and starting values:**
The weights sum to `1` in ATBD E03 and P02 Eq. 23; this is a normalization identity, not a calibrated value. No universal component magnitude is given at these locators.

**Conditions, versions and conflicts:**
O07 distinguishes tile cover from within-tile canopy gaps and describes the clumped vegetation scheme ([ModelOverview lines 43-56](provenance/normalized/O07/ModelOverview.md#land-cover)); E03 does not enumerate those modern subareas. Multiple tiles may share a vegetation class ([O22 VegParam lines 21 and 27](provenance/normalized/O22/VegParam.md)); the class/tile qualification remains [X59](provenance/extracts/cross_source_evidence_20261104.md#x59).

### 4.2 Wet-canopy evaporation and exhaustion of intercepted water

**Equation (Documented):**

```text
E_c_star = (W_i/W_im)^(2/3) * E_p * r_w/(r_w+r_o)
W_im = K_L*LAI; K_L = 0.2 mm in P02 Eq. 2
E_c = f*E_c_star
f = min(1, (W_i+P*Dt)/(E_c_star*Dt))
```

Sources: [ATBD p. 8, E04 and capacity definition (locator)](provenance/normalized/O23/atbd.md#pdf-page-08), [p. 9, E07-E08 (locator)](provenance/normalized/O23/atbd.md#pdf-page-09); [P02 p. 4, Eqs. 1-2 (locator)](provenance/normalized/P02/paper.md#pdf-page-04), [p. 5, Eqs. 9-10 (locator)](provenance/normalized/P02/paper.md#pdf-page-05).

**Variables:**

| Symbol | Meaning | Units | VIC 5.1.0 parameter (or state/flux) | Status |
|---|---|---|---|---|
| `W_i`, `W_im` | Intercepted canopy water and its maximum capacity | Water depth | State and derived capacity | Documented; `i` here is not a soil-layer index |
| `K_L`, `LAI` | Historical capacity coefficient and leaf-area index | mm; 1 | Coefficient's current identity Unresolved; `LAI` | Documented historical definition; Inference for mapping |
| `r_w`, `r_o` | Aerodynamic water-vapour and architectural resistance | s/m | Derived resistance; `rarc`, O03 line 129 | Documented definitions; Inference for `rarc` |
| `E_p`, `E_c_star`, `E_c` | Potential, maximum wet-canopy and actual canopy evaporation | P02 length/time; ATBD calls them mm | Derived demand and fluxes | Documented; ATBD time-support ambiguity Unresolved |
| `f`, `P`, `Dt` | Wet fraction of the interval, precipitation rate, interval | 1; length/time; time in P02 | Derived fraction and forcing | Documented |

**What it means (Inference, basis stated):**
Relative canopy wetness controls evaporating coverage through the `2/3` power, while architectural resistance limits atmospheric transfer. The wet fraction caps evaporation by intercepted water plus concurrent precipitation when demand would exhaust that supply, as shown by P02 Eqs. 9-10. Larger LAI provides more interception capacity, but at fixed intercepted water also lowers relative canopy wetness; these are different effects of the same capacity identity.

**Direction of effect (Inference, basis stated):**

| Parameter or state | Effect of increasing it | Basis | Conditions |
|---|---|---|---|
| `rarc` | Reduces maximum canopy evaporation | Larger `r_w+r_o` denominator | Fixed `E_p`, `r_w` and wetness; supply limitation can cap actual evaporation |
| Canopy water | Raises maximum evaporation and available water | Wetness power and numerator of `f` | Within interception capacity; other terms fixed |
| `LAI` | Raises capacity; lowers instantaneous wetness factor at fixed water | P02 Eq. 2 and E04 | Does not establish the sign of integrated ET after storage and resistance adjust |

**Documented ranges and starting values:**
O21's pinned 5.1.0 [Definitions line 206](provenance/normalized/O21/Definitions.md#rarc) reports `rarc` typically approximately `2 s/m`; P37's VIC 4.1.2.g [Table 3, p. 8](provenance/normalized/P37/paper.md#pdf-page-08) samples `2-50 s/m`.
P37 [Table 3, p. 9](provenance/normalized/P37/paper.md#pdf-page-09) samples a monthly-LAI multiplier `0.1-1.16` against underlying LAI `0.01-7`; the multiplier is not an absolute LAI range. The `0.2 mm` capacity coefficient is historical P02/ATBD evidence, not a certified 5.1.0 constant.

**Conditions, versions and conflicts:**
ATBD's surrounding depth labels and rate-based `f` denominator are not a complete time-unit account; P02 supplies the explicit rate interpretation. Neither expression specifies its zero-demand denominator convention; no such numerical rule is supplied here.

### 4.3 Penman-Monteith potential evaporation as printed

**Equation (Documented):**

```text
E_p = [Delta*(R_n-G) + rho_a*c_p*(e_s-e_a)/r_a] / (Delta+gamma)
```

Sources: [ATBD p. 8, E05 (locator)](provenance/normalized/O23/atbd.md#pdf-page-08) and [O23 equation transcription](provenance/extracts/source_cards/O23.md#water-balance-and-evapotranspiration-equations).
[P02 p. 4, prose accompanying Eq. 1 (locator)](provenance/normalized/P02/paper.md#pdf-page-04) independently describes the Penman-Monteith potential evaporation with zero canopy resistance; it does not print a second complete version of E05 there.

**Variables:**

| Symbol | Meaning | Units | VIC 5.1.0 parameter (or state/flux) | Status |
|---|---|---|---|---|
| `R_n`, `G` | Net radiation and ground heat flux | W/m2 | Energy fluxes | Documented |
| `rho_a`, `c_p` | Air density and specific heat | kg/m3; J/(kg K) | Atmospheric properties | Documented |
| `e_s-e_a` | Vapour-pressure deficit | Pa | Atmospheric demand quantity | Documented |
| `Delta`, `gamma` | Saturation-vapour-pressure slope and psychrometric constant | Pa/K | Derived thermodynamic quantities | Documented |
| `r_a` | Resistance symbol in the printed numerator | s/m by its aerodynamic role | Not automatically `r_w`, `rarc` or `rmin` | Unresolved symbol correspondence |
| `lambda_v` | Latent heat defined in prose but absent from the equation | J/kg | Thermodynamic quantity | Documented definition; missing-factor interpretation Unresolved |
| `E_p` | Potential evaporation as labelled | ATBD mm | Demand term; exact energy-to-depth/time conversion Unresolved | Documented label; Unresolved dimensions |

**What it means (Inference, basis stated):**
The first numerator term expresses an available-energy contribution, while the second expresses an aerodynamic vapour-deficit contribution. Their relative sizes explain how radiation, heat exchange and atmospheric dryness can affect the printed demand term without invoking soil-water supply. This interpretation follows the two numerator terms; it does not insert the absent latent-heat factor or identify E05 with the modern landscape PET definition in [O08 FAQ Q8](provenance/normalized/O08/FAQ.md).

**Direction of effect (Inference, basis stated):**

| Quantity | Effect of increasing it | Basis | Conditions |
|---|---|---|---|
| `R_n-G` | Raises the printed energy contribution | `Delta*(R_n-G)` | Positive `Delta`, fixed other terms |
| Vapour-pressure deficit | Raises the printed aerodynamic contribution | `(e_s-e_a)/r_a` | Positive resistance, fixed thermodynamic coefficients |
| `r_a` | Lowers the aerodynamic contribution | Division by `r_a` | Positive deficit; no assertion that changing wind changes only this term |

**Documented ranges and starting values:**
ATBD v1.2 [p. 8 (locator)](provenance/normalized/O23/atbd.md#pdf-page-08) prints `gamma=66 Pa/K`; this is source-specific, not a 5.1.0 default or an inferred constant for every temperature/pressure condition.

**Conditions, versions and conflicts:**
[X46](provenance/extracts/cross_source_evidence_20261104.md#x46) retains both the missing `lambda_v` and `r_a/r_w` discrepancy. The expression is preserved for interpretation and cannot alone supply a dimensionally complete evaporation calculation; no corrected equation is asserted.

### 4.4 Transpiration during wet and dry parts of the interval

**Equation (Documented):**

```text
E09: E_t = [1-(W_i/W_im)^(2/3)] * E_p*r_w/(r_w+r_o+r_c)
E11: E_t = (1-f)*E_p*r_w/(r_w+r_o+r_c)
           + f*[1-(W_i/W_im)^(2/3)]*E_p*r_w/(r_w+r_o+r_c)
```

Sources: [ATBD p. 9, E09 and E11 (locator)](provenance/normalized/O23/atbd.md#pdf-page-09); [P02 p. 4, Eq. 5 (locator)](provenance/normalized/P02/paper.md#pdf-page-04) and [p. 5, Eq. 11 (locator)](provenance/normalized/P02/paper.md#pdf-page-05).

**Variables:**

| Symbol | Meaning | Units | VIC 5.1.0 parameter (or state/flux) | Status |
|---|---|---|---|---|
| `E_t`, `E_p` | Transpiration and potential evaporation | Consistent water-depth/time support | Flux and demand | Documented |
| `r_c` | Canopy resistance after limitations and leaf-area scaling | s/m | Derived; distinct from input `rmin` | Documented; input correspondence in section 4.5 |
| `r_w`, `r_o` | Aerodynamic and architectural resistance | s/m | Derived; `rarc` by meaning | Documented; Inference for mapping |
| `W_i/W_im`, `f` | Canopy wetness and wet fraction of the interval | 1 | Derived state/time fractions | Documented, section 4.2 |

**What it means (Inference, basis stated):**
Wet-canopy coverage reduces the fraction available for transpiration, while stomatal/canopy resistance supplies an additional limitation absent from the canopy-evaporation denominator. E11 allocates the interval between a dry-canopy term and a simultaneous canopy-evaporation/transpiration term. The `f=1` case reduces to E09, and `f=0` removes the wetness reduction; both limits follow by substitution and describe this historical partition.

**Direction of effect (Inference, basis stated):**

| Parameter or quantity | Effect of increasing it | Basis | Conditions |
|---|---|---|---|
| `r_c` or `rarc` | Decreases transpiration demand | Shared resistance denominator | Fixed demand, water supply and wetness |
| Relative canopy wetness | Suppresses the simultaneous transpiration term | Complement of the `2/3` power | Wet fraction and other factors fixed |
| `f` | Shifts more time to the reduced wet-canopy term | Weights `1-f` and `f` | Positive wetness and otherwise fixed terms |

**Documented ranges and starting values:**
Architectural-resistance and LAI values retain their source/version labels in [section 4.2](core-equations.md#42-wet-canopy-evaporation-and-exhaustion-of-intercepted-water); minimum-resistance and soil-water thresholds follow in [section 4.5](core-equations.md#45-canopy-resistance-and-soil-water-stress). No fixed transpiration fraction is documented here.

**Conditions, versions and conflicts:**
These are demand/partition equations, with soil-layer access addressed separately in section 4.6. The meaning of `E_p` retains [X46](provenance/extracts/cross_source_evidence_20261104.md#x46); it is not interchangeable without qualification with the current vegetation-dependent PET in [O07 line 56](provenance/normalized/O07/ModelOverview.md#land-cover).

### 4.5 Canopy resistance and soil-water stress

**Equation (Documented):**

```text
ATBD E10: r_c = r_0c*g_T*g_vpd*g_PAR*g_sm / LAI
P02 Eq. 6: r_c[n] = r_0c[n]*g_sm[n] / LAI[n,m]
P02 Eq. 7a: g_sm[n]^(-1) = 1,                         Wj >= Wj^cr
P02 Eq. 7b: g_sm[n]^(-1) = (Wj-Wj^w)/(Wj^cr-Wj^w),    Wj^w <= Wj < Wj^cr
P02 Eq. 7c: g_sm[n]^(-1) = 0,                         Wj < Wj^w
```

Sources: [ATBD p. 9, E10 (locator)](provenance/normalized/O23/atbd.md#pdf-page-09); [P02 p. 4, Eqs. 6-7 (locator)](provenance/normalized/P02/paper.md#pdf-page-04), as retained in its [T3 card](provenance/extracts/source_cards/P02.md#equations-tables-and-definitions-checked-t3-2026-11-11). P02 Eqs. 9-11 concern finite canopy water, not the piecewise soil-water factor.

**Variables:**

| Symbol | Meaning | Units | VIC 5.1.0 parameter (or state/flux) | Status |
|---|---|---|---|---|
| `r_0c`, `r_c` | Minimum resistance and resulting canopy resistance | s/m | Candidate `rmin`; derived `r_c` | Inference for role; exact leaf/canopy scaling Unresolved |
| `g_T`, `g_vpd`, `g_PAR` | Temperature, vapour-deficit and radiation factors | Multipliers; dimensionless by dimensional inference | No exact input mapping or factor functions supplied | Documented roles; Inference for units |
| `g_sm`, `g_sm^(-1)` | Resistance multiplier and its inverse in P02 | 1 | Derived stress factor | Documented P02 convention |
| `Wj`, `Wj^cr`, `Wj^w` | Layer water, critical water and wilting water | Water depth on a common basis | State; thresholds correspond to `Wcr_FRACT`, `Wpwp_FRACT` only after division by maximum storage | Documented; Inference for parameter correspondence |
| `LAI`, `n`, `m`, `j` | Leaf area, surface class, month, soil layer | 1; indices | `LAI`; separate index roles | Documented; Inference for mapping |

**What it means (Inference, basis stated):**
Higher minimum resistance or larger limiting multipliers increase canopy resistance, while more leaf area lowers resistance when the other factors stay fixed. Between wilting and critical storage, P02's inverse multiplier grows linearly with water availability, so drying reduces conductance and increases resistance. At or above critical storage, the moisture factor no longer penalizes transpiration; at wilting the inverse multiplier reaches zero, representing complete moisture limitation as a limiting interpretation rather than a finite resistance value. These statements follow E10, P02 Eqs. 6-7 and the resistance denominator in section 4.4; ATBD does not itself print the soil-water factor function.

**Direction of effect (Inference, basis stated):**

| Parameter | Effect of increasing it | Basis | Conditions |
|---|---|---|---|
| `rmin` | Increases canopy resistance and reduces transpiration demand | Multiplicative `r_0c`; E09 denominator | Same LAI and stress factors; preserve the minimum-resistance scaling convention |
| `LAI` | Lowers canopy resistance and raises resistance-limited transpiration | Division by LAI in E10 / Eq. 6 | Fixed stress and wetness; interception and soil-water feedbacks excluded |
| `Wcr_FRACT` | Moves stress-free onset to wetter storage and reduces inverse multiplier at fixed intermediate moisture | Denominator and upper branch of Eq. 7 | Same maximum storage; moisture stays between the compared wilting/critical limits |
| `Wpwp_FRACT` | Moves cessation toward wetter storage and reduces inverse multiplier | Both numerator and denominator of Eq. 7b | Same critical storage, maximum storage and intermediate actual moisture |
| Soil water | Relieves moisture limitation within the stress interval | Linear numerator in Eq. 7b | Other factors fixed; no additional relief above critical moisture |

**Documented ranges and starting values:**
O21, pinned 5.1.0, reports `rmin` typically approximately `100 s/m` ([line 209](provenance/normalized/O21/Definitions.md#rmin)); P37, VIC 4.1.2.g, samples `30-300 s/m` ([p. 8, Table 3](provenance/normalized/P37/paper.md#pdf-page-08)).
O21 [line 153](provenance/normalized/O21/Definitions.md#wcr_fract) describes critical moisture as `70%` of field capacity, with field capacity at `-33 kPa`, and [line 169](provenance/normalized/O21/Definitions.md#wpwp_fract) describes wilting water at `1500 kPa`; these are not numerical fractions of maximum storage.
P02 [p. 9, Table 2 (locator)](provenance/normalized/P02/paper.md#pdf-page-09) uses critical storage `0.46*Wj^c` and wilting storage `0.18*Wj^c`; its [p. 11 discussion (locator)](provenance/normalized/P02/paper.md#pdf-page-11) also describes `70%` of field capacity. These remain historical study statements under [X61](provenance/extracts/cross_source_evidence_20261104.md#x61).

**Conditions, versions and conflicts:**
[X73](provenance/extracts/cross_source_evidence_20261104.md#x73): P37 [p. 20](provenance/normalized/P37/paper.md#pdf-page-20) calls `g_sm` a resistance multiplier but assigns zero below wilting and one above critical; P02 assigns that behavior to its inverse. The index convention also shifts in P37; no identity of implementations is asserted. The maximum-storage denominator and the volumetric residual denominator differ ([O03 lines 58-59/63](provenance/normalized/O03/Params.md)); the initial-water wording ambiguity remains [X42](provenance/extracts/cross_source_evidence_20261104.md#x42). **Inference from Eq. 7b's denominator:** its intermediate branch requires distinct critical and wilting thresholds; an equal-threshold numerical rule remains Unresolved.

### 4.6 Root access and layer contributions

**Equation (Documented):**

```text
P02 Eq. 8: E_t[n] = f1[n]*E_t^1[n] + f2[n]*E_t^2[n]
```

Sources: [P02 p. 4, Eq. 8 and adjoining root-access rule (locator)](provenance/normalized/P02/paper.md#pdf-page-04); [ATBD p. 9, text following E11 (locator)](provenance/normalized/O23/atbd.md#pdf-page-09) describes root-fraction-weighted contributions across its soil layers; [P03 pp. 6-7 (locator)](provenance/normalized/P03/paper.md#pdf-page-06) supplies the upper/lower-region vegetation context, not another identical numbered equation.
**Documented historical rule:** P02 first supplies transpiration from an unstressed lower layer if its root fraction is at least `0.5`, otherwise an unstressed upper layer with root fraction at least `0.5`; Eq. 8 applies otherwise. These thresholds belong to P02, not a verified 5.1.0 allocation algorithm.

**Variables:**

| Symbol | Meaning | Units | VIC 5.1.0 parameter (or state/flux) | Status |
|---|---|---|---|---|
| `f1`, `f2` | Fractions of roots in P02's hydrologic layers | 1 | `root_fract` is a root-zone fraction | Inference for role; zone-to-layer equality Unresolved |
| `E_t^1`, `E_t^2` | Layer-specific transpiration terms | Length/time | Flux contributions/potential contributions in the historical rule | Documented |
| `root_depth` | Thickness of each defined root zone; sum gives penetration depth | m | `root_depth`, O03 line 91 | Documented manual quantity |
| `n` | Surface-cover class | Index | Vegetation tile context | Documented historical index |

**What it means (Inference, basis stated):**
Root distribution connects transpiration demand to water available in different parts of the soil column, so identical total water can support different transpiration when its depth distribution differs. Within Eq. 8's weighted regime, moving root fraction toward a layer with the larger transpiration term raises total transpiration, directly from the weighted sum. P03 replaces bare evaporation by layer transpiration and precipitation by throughfall in vegetated balances; deeper water contributes when roots reach it ([P03 p. 6 (locator)](provenance/normalized/P03/paper.md#pdf-page-06)).

**Direction of effect (Inference, basis stated):**

| Parameter | Effect of increasing it | Basis | Conditions |
|---|---|---|---|
| Root fraction in a wetter, less-stressed layer | Can shift uptake toward that layer and raise supported transpiration | Eq. 8; P03 vegetation discussion | Fractions redistributed consistently; remain in the weighted regime |
| `root_depth` | Changes which soil water is accessible and how zone fractions overlap layers | [O21 Definitions lines 136-144](provenance/normalized/O21/Definitions.md#root_zone) | Deeper access benefits transpiration only where additional available water and demand exist |

**Documented ranges and starting values:**
P37, VIC 4.1.2.g, [p. 9 Table 3](provenance/normalized/P37/paper.md#pdf-page-09) samples each root-zone thickness over `0.1-3 m` and each root fraction over `0-1`. **Inference from the table's marginal limits:** these intervals alone do not establish admissibility of arbitrary joint root distributions.

**Conditions, versions and conflicts:**
O03 [lines 91-92](provenance/normalized/O03/Params.md) and O22 [VegParam lines 34-35](provenance/normalized/O22/VegParam.md) define root zones independently of hydrologic layers. O21 describes redistribution when layer depths change, but the historical equations do not certify the current allocation algorithm.

### 4.7 Bare-soil evaporation over saturated and unsaturated area

**Equation (Documented):**

```text
E_1 = E_p * [integral(0..A_s, 1 dA)
             + integral(A_s..1, i_0/{i_m*[1-(1-A)^(1/b_i)]} dA)]
```

Sources: [ATBD p. 10, E14 (locator)](provenance/normalized/O23/atbd.md#pdf-page-10); [P02 p. 5, Eq. 14 (locator)](provenance/normalized/P02/paper.md#pdf-page-05); [P03 p. 6, Eq. 12 (locator)](provenance/normalized/P03/paper.md#pdf-page-06).

**Variables:**

| Symbol | Meaning | Units | VIC 5.1.0 parameter (or state/flux) | Status |
|---|---|---|---|---|
| `A_s`, `A` | Saturated bare-soil share and distribution area coordinate | 1 | Derived subgrid fractions | Documented |
| `i_0`, `i_m` | Capacity coordinate at current wetness and maximum capacity | Water depth | Derived quantities for the evaporating layer | Documented |
| `b_i` | Infiltration-distribution shape | 1 | `infilt` by meaning | Inference |
| `E_1`, `E_p` | Bare-soil evaporation and its potential demand | Consistent depth/time support | Flux and demand | Documented |

**What it means (Inference, basis stated):**
The saturated area contributes at potential evaporation, while the unsaturated area contributes a reduced fraction determined by its capacity coordinate. When the full bare surface is saturated, the first integral covers the whole area and evaporation reaches the potential term, consistent with [P02 p. 5, Eq. 12 (locator)](provenance/normalized/P02/paper.md#pdf-page-05). P03 moves this calculation to the thin top layer while keeping direct runoff tied to the combined upper region, so shallow drying can reduce bare evaporation without implying the entire upper soil store is dry.

**Direction of effect (Inference, basis stated):**

| Parameter or state | Effect of increasing it | Basis | Conditions |
|---|---|---|---|
| Shallow wetness | Increases the saturated share and available unsaturated contribution | E14; P02 Figure 2 / Eq. 14 | `i_0` and `A_s` correspond to the same state and fixed capacity curve |
| Potential demand | Scales bare evaporation | Multiplicative `E_p` | Fixed water state and surface conditions |
| `infilt` | Changes the area distribution used for evaporation | E14 denominator and E12 | No unconditional total-ET sign without the associated state and capacity changes |

**Documented ranges and starting values:**
The applicable shape and depth intervals are source-specific in [sections 1.1](core-equations.md#11-distribution-of-infiltration-capacity) and [1.2](core-equations.md#12-maximum-capacity-porosity-and-soil-thickness); no universal initial bare-soil wetness follows from this equation.

**Conditions, versions and conflicts:**
Retain the capacity units in [X47](provenance/extracts/cross_source_evidence_20261104.md#x47) and the potential-demand limitations in [X46](provenance/extracts/cross_source_evidence_20261104.md#x46). The modern overview also represents soil evaporation in canopy gaps ([O07 lines 49-54](provenance/normalized/O07/ModelOverview.md#land-cover)); the historical bare-tile expression is not a full enumeration of those areas.

## 5. Snow and frozen soil (qualitative only)

### 5.1 Snow accumulation, energy exchange and meltwater supply

**Documented:** Snow stores water, and the surface energy balance includes radiation, sensible and latent heat, precipitation heat and melt/refreezing energy; canopy interception, drip, mass release and sublimation provide distinct transfer pathways ([ATBD pp. 16-18, E37-E42 (locator)](provenance/normalized/O23/atbd.md#pdf-page-16); [O23 snow definitions](provenance/extracts/source_cards/O23.md#snow-and-frozen-soil-equation-definitions-only)).
**Documented:** Rain/snow partition depends on the minimum temperature permitting rain and maximum temperature permitting snow, quantities identified in P37's historical [Table 3, p. 9](provenance/normalized/P37/paper.md#pdf-page-09); no current numerical thresholds are assigned here.
**Documented:** Elevation bands apply meteorological differences by elevation and return area-weighted fluxes, while ground snow has a distinct surface energy-balance layer ([O07 ModelOverview lines 75-79 and 109-115](provenance/normalized/O07/ModelOverview.md#snow-model); [O22 SnowBand lines 27-29](provenance/normalized/O22/SnowBand.md)).
**Inference, basis stated:** These controls connect phase partition to stored snow, then energy availability to meltwater timing, and finally liquid-water delivery to the soil; the basis is the mass/energy roles in E37-E42, not an inferred universal melt coefficient.

### 5.2 Soil freezing, liquid availability and infiltration limitation

**Documented:** ATBD represents thermal exchange with phase-change energy, then uses ice content in moisture fluxes; its definitions distinguish liquid water, ice and thermal properties ([pp. 19-20, E43-E46 (locator)](provenance/normalized/O23/atbd.md#pdf-page-19)).
**Inference, basis stated:** Greater ice content can leave less mobile liquid water and less available storage, restricting infiltration and drainage, following those liquid/ice roles and the ATBD p. 20 moisture-transport description.
**Documented:** The pinned overview allows temperature heterogeneity to retain some moisture movement even when mean soil temperature is below freezing, so mean temperature alone does not define complete blockage ([O07 lines 128 and 152-156](provenance/normalized/O07/ModelOverview.md#frozen-soil-formulation)).
**Unresolved conditions:** E45's heat-capacity units/constituent index and E46's air-entry/exponent conventions remain [X49](provenance/extracts/cross_source_evidence_20261104.md#x49) and [X50](provenance/extracts/cross_source_evidence_20261104.md#x50); no snow or frozen-soil equation is expanded into a numerical prescription here.

## 6. Routing response (definitions only, link routing topic)

**Definitions (Documented):** P11's historical response framework and ATBD E27-E36 distinguish transport from runoff generation; current VIC documentation likewise separates routing from the land-surface simulation ([P11 pp. 8-10 (locator)](provenance/normalized/P11/paper.md#pdf-page-08); [ATBD pp. 13-15 (locator)](provenance/normalized/O23/atbd.md#pdf-page-13); [O07 lines 30-33](provenance/normalized/O07/ModelOverview.md#main-features)).

| Concept | Meaning and normalization | Source locator | Status |
|---|---|---|---|
| Linear response | Superposed inputs have superposed responses; the response is causal, stable and nonnegative in the documented framework | ATBD p. 13; P11 p. 8, assumptions preceding Eqs. 6-8 | Documented assumptions; Inference: superposition interpretation |
| Time invariance | The same input response applies when the input is shifted in time during the analyzed period | ATBD p. 13; P11 p. 8, assumptions preceding Eqs. 6-8 | Documented assumption; Inference: time-shift interpretation |
| Fast/slow separation | Total discharge has fast and slow components; `b/k` is their slow-to-fast water ratio, and the slow recession retains initial-condition memory | ATBD E27-E28, pp. 13-14; P11 Eqs. 6-8, p. 8 | Documented historical definitions |
| Total versus fast normalization | ATBD gives total continuous response integral `1`; its discrete fast-response sum is `1/(1+b/k)` with nonnegative ordinates | [ATBD p. 14, E32 (locator)](provenance/normalized/O23/atbd.md#pdf-page-14); [P11 p. 9, Eq. 12 (locator)](provenance/normalized/P11/paper.md#pdf-page-09) | Documented; these are different response objects |
| Routing VIC runoff | P11 routes already-generated surface runoff and baseflow with the normalized fast unit hydrograph | [P11 p. 10 coupling text (locator)](provenance/normalized/P11/paper.md#pdf-page-10) and its [checked card](provenance/extracts/source_cards/P11.md#equations-tables-and-definitions-checked-t3-2026-11-11) | Documented coupling description |
| Channel response | `C` denotes effective wave velocity, `D` diffusivity, and `h` a channel impulse response | [ATBD p. 15, E34-E36 (locator)](provenance/normalized/O23/atbd.md#pdf-page-15); P11 p. 9, Eq. 15 | Documented roles; current RVIC field mapping Unresolved |

**What it means (Inference, basis stated):** Response timing and spreading can alter the hydrograph while a correctly normalized, fully accounted response preserves its contributed water volume; the basis is the unit-response definition and its integral/sum, with matching area and time conventions.
Adding the conceptual slow reservoir again after VIC's soil-storage generation would add slow storage a second time; this follows P11's p. 10 coupling distinction and is not a claim about a checked current implementation.

**Conditions, versions and conflicts:** [X48](provenance/extracts/cross_source_evidence_20261104.md#x48) retains P11 Eq. 9's positive versus ATBD E29's negative current-flow term; [X64](provenance/extracts/cross_source_evidence_20261104.md#x64) retains P11 Eq. 14's equality versus ATBD E33's inequality at the effective-precipitation lower bound.
E35-E36 have no identical printed P11 counterpart in the checked passages, and no historical coefficient is assigned to RVIC 1.1.1. Detailed interpretation belongs to the existing [routing topic](provenance/extracts/topics/routing-interpretation.md); this link is a reading destination, not additional equation evidence imported into T4.

## Appendix: symbol-to-parameter map

This map consolidates [O23 M1-M8](provenance/extracts/source_cards/O23.md#vic-510-correspondence-basis), the checked P02/P28 definitions and the pinned [O03 parameter manual](provenance/normalized/O03/Params.md).
`Documented` in this table identifies a manual definition or source quantity; `Inference` identifies correspondence by meaning; `Unresolved` means the exact conversion or current implementation is not established.
For a current parameter, retain its formulation, units and provenance alongside the name; identical symbols in different processes need not denote the same quantity.

| Source symbol / family | VIC 5.1.0 name or state/flux | Units / distinction | Status | Basis |
|---|---|---|---|---|
| `b_i`, P28 `b` | `infilt` | Dimensionless shape; not capacity or conductivity | Inference; example unit Unresolved | M1; section 1.1; [X19](provenance/extracts/cross_source_evidence_20261104.md#x19) |
| `D_m`, `Dm` | `Dsmax` | mm/day after consistent rate conversion | Inference | M1; P02 Eq. 21; O03 line 39 |
| `D_S`, `Ds` | `Ds` | Fraction of maximum baseflow at transition | Inference | M1; P02 Eq. 21; O03 line 38 |
| `W_S`, `Ws` | `Ws` | Fraction of maximum lower storage at transition | Inference | M1; P02 Eq. 21; O03 line 40 |
| Published power `2` | `c` exponent role | Fixed historical power versus configurable manual quantity | Documented comparison; formula generalization Unresolved | M1; O03 line 41; section 2.1 |
| P28 `d1-d4` | No verified ordinary-ARNO transform | Absolute threshold/coefficient convention | Unresolved | P28 Eq. 1; [X65](provenance/extracts/cross_source_evidence_20261104.md#x65), [X66](provenance/extracts/cross_source_evidence_20261104.md#x66) |
| Manual alternative `D1-D4` | `Ds`, `Dsmax`, `Ws`, `c` under NIJSSEN2001 | Reinterpreted names, not ordinary-ARNO values | Documented names; conversion Unresolved | O03 line 69; O22 SoilParam line 66 |
| `i`, `i_0`, `i_m` | Derived capacity coordinates | Water depth | Documented states/derived quantities | E12-E14; P02 Eqs. 13/17 |
| `W1^c`, `W2^c`, `Wi_max` | Maximum layer/region water storage | Water depth, not thickness | Documented | P02 Eq. 17/21; P28 Eq. 3 |
| `Wj`, `Wi`, `theta_i` | Soil-water state on source-specific basis | Water depth or volume fraction; not interchangeable | Documented; conversion conditional | P02/P03 definitions; [X05](provenance/extracts/cross_source_evidence_20261104.md#x05) |
| `theta_s`, `phi_i` | Porosity; no direct input assigned | Volume fraction | Documented quantity; input mapping Unresolved | M2; E13; P28 Eq. 3 |
| Layer thickness, `thick_i`, ATBD `D1` in E26 | Candidate `depth[i]` | m; `D1` here is thermal-layer thickness, not alternative baseflow D1 | Inference | M2; O03 line 47; [ATBD pp. 12-13 (locator)](provenance/normalized/O23/atbd.md#pdf-page-12) |
| P03 `z2`, `z3` | Cumulative boundaries, not individual `depth[2/3]` | Length; lower thickness is the interval between boundaries | Unresolved direct assignment | P03 Eqs. 6/14; [X80](provenance/extracts/cross_source_evidence_20261104.md#x80) |
| `Ks`, `ks_i` | `Ksat` | mm/day in the manual | Inference | M5 supplemented by P02 Eq. 20 / P28 Eq. 2; O03 line 43 |
| `K(theta)` | Unsaturated hydraulic conductivity | Length/time; not equal to `Ksat` except at saturation in the cited power law | Documented quantity; conditional Inference | E16; section 3.1 |
| `exp_i`, `n` | `expt` | Dimensionless conductivity power | Inference for paper mapping; Documented manual identity | O03 line 42; P28 Eq. 2; [X45](provenance/extracts/cross_source_evidence_20261104.md#x45) |
| `Bp`, `lambda`, soiltext `b` | Pore/retention indices related to exponent role | Not `infilt`; no general identity asserted | Unresolved cross-source equivalence | P02 Eq. 20; O03 line 42; O21 soiltext line 41 |
| `theta_r`, `theta_ri` | Candidate `resid_moist` role | Historical storage term versus modern residual water / layer volume | Inference for role; conversion Unresolved | O03 line 63; O21 Definitions lines 127-129 |
| `D(theta)` | Hydraulic diffusivity; no direct `phi_s` equality | Length^2/time | Unresolved input mapping | M5; E16; O21 Definitions line 124 |
| `C_n`, `Cv[n]` | `Cv` | Tile fraction; distinct from canopy fraction | Inference | M3; O03 lines 78-85 |
| `N` | Candidate `Nveg` role | Class count and tile count can differ | Inference; universal equality Unresolved | M3; O22 VegParam lines 21/27; [X59](provenance/extracts/cross_source_evidence_20261104.md#x59) |
| `LAI` | `LAI` | Leaf-area index, not P37's sampled multiplier | Inference | M3; O03 line 131; P37 Table 3 |
| `r_o`, `r0` | `rarc` | Architectural resistance, s/m | Inference | M4; O03 line 129; E04/E09 |
| `r_0c`, `r0c` | Candidate `rmin` | Minimum stomatal/canopy terminology and scaling differ | Inference for role; exact scaling Unresolved | M4; O03 line 130; P02 Eq. 6; E10 |
| `r_c` | Derived canopy resistance | s/m; not the input `rmin` | Documented quantity | E10; P02 Eq. 6 |
| `r_w`, `r_a`, `r_h` | Derived aerodynamic resistances | s/m; water/printed-PM/heat meanings distinguished | Unresolved exact mutual correspondence | M6; E05/E06/E25; [X46](provenance/extracts/cross_source_evidence_20261104.md#x46) |
| `g_sm`, inverse `g_sm` | Moisture stress factor | Resistance versus conductance convention matters | Documented P02 function; P37 correspondence Unresolved | P02 Eq. 7; [X73](provenance/extracts/cross_source_evidence_20261104.md#x73) |
| `Wj^cr/Wj^c` | `Wcr_FRACT` (table alias `Wcr_fract`) | Fraction of maximum water, not volumetric water | Inference | O03 lines 58/302-306; [X42](provenance/extracts/cross_source_evidence_20261104.md#x42), [X61](provenance/extracts/cross_source_evidence_20261104.md#x61) |
| `Wj^w/Wj^c` | `Wpwp_FRACT` | Fraction of maximum water | Inference | P02 Eq. 7; O03 lines 59/307-310 |
| `f1`, `f2`, root weights | Candidate `root_fract` role | Root-zone versus hydrologic-layer fractions | Inference for role; exact allocation Unresolved | M3; P02 Eq. 8; O03 line 92 |
| Root penetration / zone thickness | `root_depth` | m; sum of zones gives total penetration | Documented manual definition; Inference for historical role | O03 line 91; O21 Definitions line 141 |
| `W_i`, `W_im` in canopy equations | Canopy water and capacity | Water depth; not soil `Wi` | Documented | E04/E08; P02 Eqs. 1-2 |
| `E`, `E_c`, `E_t`, `E_1`, `Q_d`, `Q_b` | ET components and runoff/baseflow | Rates or interval amounts depend on source | Documented flux meanings; exact output identifiers not assigned | E03/E15; P02 Eqs. 23-24; FAQ Q8 |
| `alpha` on vegetation | Candidate `albedo` | Dimensionless; snow albedo is a separate context | Inference for matching surface | M6; O03 line 133 |
| Thermal `k`, `k_sat`, `C_s` | Thermal conductivity / heat capacity | Not hydraulic `Ksat` | Documented distinction; detailed mapping Unresolved | M6; E43-E45; [X49](provenance/extracts/cross_source_evidence_20261104.md#x49) |
| `psi_e` / prose `psi_c`, frozen-soil `B_p` | Candidate `bubble` / pore-exponent roles | ATBD air-entry potential in m; `bubble` in cm | Unresolved signs, exponent and conversion conventions | M7; O03 lines 42/50; [X50](provenance/extracts/cross_source_evidence_20261104.md#x50) |
| Routing `b`, `k`, `C`, `D`, `UH`, `h` | Separate response quantities; no VIC soil/vegetation mapping | Reservoir, wave and response roles; routing `b` is not `infilt` | Unresolved current RVIC correspondence | M8; ATBD E27-E36; P11 routing definitions |
