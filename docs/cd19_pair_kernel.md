# CD19 coculture: verified single-pair kernel

Implemented increment. This is a constant-rate, one-effector/one-target stochastic kernel, not a population assay or a validated leukemia model.

## States and event rates

`CoculturePair` starts free or already engaged. A free pair encounters at rate `encounter_per_min`; in a population this would be beta/V for one available pair, not the total population encounter rate. An engaged pair experiences competing killing at `kill_per_contact_min * recognition` and separation at `detach_per_contact_min`. Separation returns the pair to free, allowing another encounter. Killing is irreversible and leaves the effector idle because no second target exists in this kernel.

All times are minutes. Recognition lies in [0,1] and is an effective coefficient, not measured CD19 density. At recognition zero the pair can still engage and separate. No spontaneous death, growth, antigen modulation or effector loss is included.

A single exponential wait at the total outgoing rate and a categorical event draw implement the continuous-time Markov process. The next event is cached across observation requests; sampling output more frequently does not resample waiting times. Events exactly at the observation horizon are applied once. Finite nondecreasing observation times are required. Impossible event-time advancement at floating-point precision raises an error rather than looping.

The API exposes state, event history and free/engaged/post-kill time budgets. It deliberately has no CSV, population scheduler or spatial coordinates yet. Random draws use an explicitly open-interval uniform construction from mt19937_64. Reproducibility is tested within the build; bitwise equivalence across all compiler/math-library combinations is not promised.

## Verification

Ten new GoogleTest cases cover invalid rates/recognition/times, zero encounters, zero killing, unrecognized occupancy, absorbing states, irreversibility, ordered state transitions and time conservation, observation-cadence invariance, event-horizon boundaries and distinct random streams.

Two distributional checks use 20000 fixed independent seeds each, with acceptance fixed in test code at six binomial standard errors plus .002 absolute probability:

- Initially engaged, killing hazard h and separation hazard d: probability of killing as first event before t equals h/(h+d) * (1-exp(-(h+d)*t)). Setting encounter rate zero excludes subsequent encounters from this comparison.
- Initially free with repeated encounters: sampled free/engaged/killed probabilities agree with an independent deterministic RK4 solution of F'=-aF+dB, B'=aF-(d+h)B, D'=hB. The integration uses dt=.001 min over 3 min. This is a verification reference, not experimental evidence.

These checks verify specific properties and distributions; they do not establish biological adequacy or absence of all software defects. Full build and test results are recorded after execution.

## Next increment

Add a population scheduler with explicit target/effector IDs, exclusive pair occupancy and heterogeneous recognition. Test zero effectors, target conservation, encounter-rate scaling beta*E_free*N_free/V, and reduction to this one-pair process. A population must use a global competing-event construction; independently advancing isolated pairs would violate resource exclusivity.

## Completed checks

Release build completed without new compiler warnings; all 140 GoogleTest cases (10 new) and 73 Python tests passed. git diff --check passed. No population campaign or experimental comparison was run.
