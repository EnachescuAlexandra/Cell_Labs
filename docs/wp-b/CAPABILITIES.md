# Verified capabilities

Status is proposed. Counts describe execution tests, with production mounts pending.

| Roadmap family | Status | Evidence |
| --- | --- | --- |
| 1 Elementary / Rule 30 | implemented/tested | Eight triplets, Boolean oracle, fixed/toroidal widths 1/2/7, trace |
| 2 Brian's Brain | legacy regression verified | Five-generation comparison |
| 3 Cyclic CA | legacy regression verified | Five-generation comparison |
| 4 Langton | deferred | No agent strategy |
| 5 Forest Fire | legacy regression, stochastic partial | Seeded fixture and resume tests, additional edge oracles pending |
| 6 Sandpile | unsupported | Numeric strategy absent |
| 7 Traffic | deferred | Final gate unmet |
| 8 Predator–Prey | deferred | Final gate unmet |
| 9 SIR | deterministic implemented/tested | Independent one-step grid oracle and resume tests |
| 10 Schelling | deferred | Final gate unmet |
| 11 Voter | implemented/tested for radius-one Moore | Independent majority grid oracle and replay |
| 12 Crystal Growth | legacy regression verified | Five-generation comparison |
| 13 Diffusion | unsupported | Numeric strategy absent |
| 14 Falling Sand | deferred | Stretch gate unmet |
| 15 Ecosystem | deferred | Stretch gate unmet |
| Extra Game of Life | legacy regression verified | Five-generation comparison |

Seven of fifteen nominal families have execution coverage including the three existing families 2, 3 and 12, existing family 5 and new families 1, 9 and 11. Stochastic Forest Fire is a variant of family 5. Game of Life is counted separately. Production integration of the new router and panel is pending.

ReferenceStrategy reports its supported categorical actions, policies and topologies. Numeric fields, agents, movement, interactions, custom offsets and stable_iterate are unsupported. New full-state API execution is blocked until C supplies the semantic validation adapter. The execution layer exposes a categorical temporary state interface. It does not claim compatibility with a final StateCodec contract.
