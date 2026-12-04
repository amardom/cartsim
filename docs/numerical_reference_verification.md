# Numerical reference verification

## Question and contract

Does the implemented spatial time-stepping reproduce known continuous-time limits, with the expected error as the timestep decreases?

These are seven executable GoogleTests of the production C++ classes, not a replacement simulator or fitted reference curves. They run automatically with the normal CTest suite. Four preselected steps are used: 0.1, 0.05, 0.025 and 0.0125 min. No engine code, random-stream definition, biological mechanism or default timestep was changed.

The earlier [full-model sensitivity experiment](spatial_timestep_sensitivity.md) measures how ensemble outputs change. It cannot by itself establish the source or order of numerical error. The present reference problems supply that missing control: continuous references, derived bounds, known splitting bias and negative controls. Neither exercise substitutes for the other.

## Reference problems and acceptance rules

| Test | Independent reference | What must hold |
|---|---|---|
| Fixed contacting target, no motion/loss/birth/release | Continuous attack time tau, with exponential rate lambda=k*q | Every committed death lies in [tau,tau+dt], up to roundoff; the live-target time-integral has the same error |
| Clearance after that death | Exact hold/linear-volume law starting at tau | At the same physical time, excluded-volume fraction error is nonnegative and at most dt/shrink_minutes |
| Ballistic entry into one target | Entry time (18-5-3)/6 min, then continuous attack clock | Every committed death is delayed by at most 2*dt; no tumble is explicitly checked on each reference trajectory |
| Effector loss in free space | Exponential survival exp(-loss*T), position x0+v*direction*min(tau_loss,T) | Loss event times are identical across partitions and positions match the continuous stopped trajectory |
| Attack versus loss | Compare the two continuous waiting times | Winner is unchanged by dt; if attack wins, death is committed no later than min(tau_attack+dt,tau_loss) |
| First isolated division | Continuous exponential first-event CDF | Empirical CDF matches 1-exp(-g*t) at every grid time; quantized/censored mean matches the derived discrete mean |
| Division versus attack, both rates 2/min | Continuous two-clock race, P(birth first)=1/2 | Measured probability matches the exact split-scheme law 1/(1+exp(2*dt)); discrepancy from 1/2 is bounded by derived splitting bias plus sampling uncertainty |

Lengths are micrometres, times minutes, rates inverse minutes, and volume fractions/probabilities dimensionless. The ballistic problem uses target radius 5, effector radius 3 and speed 6. Clearance uses hold=0.23 min and shrink=0.61 min so neither duration simply coincides with the chosen grids. These are verification settings, not calibrated biological times.

The contact clock reference uses its continuous waiting time before the spatial loop; its absolute exponential law already has separate distribution tests. It shares the first waiting time with the spatial simulation to remove Monte Carlo noise from pathwise temporal-error checks. This deliberately restricted first-event coupling does not imply coupled full-model paths at different dt.

### Why first order is expected

For permanent contact with rate lambda, endpoint commitment gives tau_dt=dt*ceil(tau/dt). Therefore

    0 <= tau_dt-tau <= dt
    E[tau_dt-tau] = dt/(1-exp(-lambda*dt)) - 1/lambda
                  = dt/2 + lambda*dt^2/12 + O(dt^4).

This is a pathwise bound and a closed-form ensemble reference. It also bounds integrated single-target burden error. A Lipschitz volume law then gives volume-fraction error <= dt/shrink_minutes. Contact arrival assessed at step start adds at most one further dt in the straight-line reference. These are upper bounds, not assertions that every error ratio must equal two.

For the first isolated division, stopped before any daughter can divide, p=1-exp(-g*dt) is exactly the probability of at least one continuous birth in a step. At grid times its first-event survival is exp(-g*t). For grid-aligned horizon T, the mean endpoint-quantized first-birth time censored at T is

    E[min(tau_dt,T)] = dt*(1-exp(-g*T))/(1-exp(-g*dt)).

The continuous mean is (1-exp(-g*T))/g. Their difference tends to zero linearly. This reference is intentionally not unrestricted Yule population growth: spatial daughter placement can inhibit later births.

For the competing division/attack problem, stop at the first event, before daughter dynamics matter. With g=k=2/min, combat before birth gives

    P_dt(birth first)
      = sum_{j>=0} exp(-4*j*dt)*exp(-2*dt)*(1-exp(-2*dt))
      = 1/(1+exp(2*dt)).

The contacting effector can geometrically obstruct a daughter. The analytic race law uses unobstructed placement; for this geometry an isotropic trial is blocked with probability at most 3/16, so all 32 trials fail with probability at most (3/16)^32 (about 5.5e-24) at a first division attempt. Any such blocked realization explicitly fails the reference test rather than being discarded. This negligible geometric correction is separate from the much larger time-splitting bias and Monte Carlo allowance.

The continuous probability is 1/2. The signed bias is -tanh(dt)/2 = -dt/2+O(dt^3). This exposes actual first-order operator-splitting bias even though each separate first-event exponential probability is exact. The executable test uses 16,384 preselected seeds per step and stops at the first event. The no-event probability at its 10-min safety horizon is exp(-40), negligible relative to the sampling bound; any unresolved realization explicitly fails.

### Roundoff and Monte Carlo error are separate

Pathwise time/volume assertions allow 2e-9 numerical roundoff; ballistic/stopped positions use 1e-10/1e-9 micrometre tolerances. These are verification-scale floating-point allowances, not accepted scientific discretization errors.

Random-sample assertions use probability bounds computed before execution, never thresholds fitted to the result:

- Bounded mean error or Bernoulli probability: Hoeffding radius R*sqrt(log(2/alpha)/(2*n)), where R is the variable range.
- Entire first-division CDF: Dvoretzky–Kiefer–Wolfowitz uniform radius sqrt(log(2/alpha)/(2*n)). The censored-time mean inherits at most T times that radius.
- alpha=1e-9 per bound; 1,024 fixed-contact seeds per q, 512 loss seeds, 4,096 first-division seeds and 16,384 competing-event seeds per step. Other pathwise controls use 64 or 128 fixed seeds. No seed selection uses observed outcomes.

These bounds assume independent ideal random replicates, as usual when treating separately seeded pseudorandom streams as Monte Carlo samples. They are regression-test safeguards, not biological confidence intervals. A uniform CDF bound covers all grid times jointly; it is not reused as independent evidence at every time. The birth/attack fine-step bias is smaller than the conservative sampling radius: the derived law and observed agreement support the controlled scheme, without claiming that Monte Carlo alone precisely estimates the finest bias.

## Measured results

All seven reference tests passed in Release and in Debug, and under AddressSanitizer plus UndefinedBehaviorSanitizer with leak detection and halt-on-UB enabled, without diagnostics in this run. The complete normal suite passed 233 C++ and 270 Python tests. The production spatial engine was unchanged.

| dt (min) | Mean death delay, q=1 (min) | Analytic mean delay (min) | Maximum volume error | Bound dt/0.61 |
|---:|---:|---:|---:|---:|
| 0.1 | 0.0509045 | 0.0508332 | 0.162103 | 0.163934 |
| 0.05 | 0.0245373 | 0.0252083 | 0.0812899 | 0.0819672 |
| 0.025 | 0.0120373 | 0.0125521 | 0.0403062 | 0.0409836 |
| 0.0125 | 0.00614132 | 0.00626302 | 0.0198144 | 0.0204918 |

The same pathwise death bound passed with q=0.25. Ballistic mean delays were 0.0790768, 0.0568112, 0.0204831 and 0.0140378 min; every individual path satisfied the 2*dt bound. Ratios need not be monotone because the entry time has a different phase on each grid. Loss survival was 0.0703125 against analytic exp(-2.6)=0.0742736; all sampled loss times were identical across the four partitions.

| dt (min) | Measured birth-first probability | Exact split-scheme probability | Absolute analytic bias from continuous 1/2 |
|---:|---:|---:|---:|
| 0.1 | 0.456482 | 0.450166 | 0.0498340 |
| 0.05 | 0.476868 | 0.475021 | 0.0249792 |
| 0.025 | 0.484924 | 0.487503 | 0.0124974 |
| 0.0125 | 0.492920 | 0.493750 | 0.00624967 |

Two deliberate defects were compiled into isolated copies, without changing the repository engine: recording death one step early, and bypassing the split at scheduled effector loss. The corresponding new tests failed on both mutants. This demonstrates detection of those faults; it is not an exhaustive mutation score.

Local raw evidence is retained in results/numerical_reference_tests.log and .xml, with per-step REFERENCE rows; mutation logs and summary are in results/numerical_reference_mutations/. Build/test logs are ignored generated artifacts.

## Reproduce

From the repository root:

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug
cmake --build build -j 4
ctest --test-dir build -R '^NumericalReference\.' --output-on-failure
ctest --test-dir build --output-on-failure

cmake -S . -B build-numerical-reference -DCMAKE_BUILD_TYPE=Release
cmake --build build-numerical-reference -j 4
build-numerical-reference/cartffront_tests --gtest_filter='NumericalReference.*' --gtest_output=xml:results/numerical_reference_tests.xml
```

For sanitizers use the existing separate sanitizer configuration described in the numerical quality audit. No plotting package, new numerical framework or runtime model option is needed.

## What can be claimed

The controlled production-engine problems reproduce exact loss timing and exhibit the derived first-order death/clearance and division-versus-attack splitting errors as dt tends to zero. Error bounds are attached to named observables and geometries, rather than inferring correctness from a passing test count.

These results do not certify convergence of the entire interacting spatial population, an order for every observable, or a biologically adequate default dt. In particular, branch changes, crowding, blocked births and altered random-draw consumption prevent transfer of these pathwise bounds to the full-model ensemble. The 48-case sensitivity result remains nonmonotone and does not become converged because these controls pass. Individual seed response/regrowth categories must not be described as dt-independent predictions.

For a quantitative full-model prediction, the numerical acceptance criterion must be defined with that prediction: choose the primary observable and a scientifically acceptable absolute error, allocate Monte Carlo precision substantially smaller than that error, then refine at least three steps on complete independently audited ensembles. Compare ensemble distributions/means with sampling uncertainty, increase replicate count if needed, and accept only when uncertainty-inclusive refinement differences are inside the declared margin. An interval merely containing zero does not establish equivalence. No such margin is invented from these synthetic results; calibration and experimental measurement precision will inform the final prediction tolerance.
