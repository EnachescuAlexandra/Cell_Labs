# Verified WP-B capabilities

Status is proposed. Production integration remains pending C/D ownership work.

| Roadmap family | Verified status | Evidence |
| --- | --- | --- |
| 1 Elementary / Rule 30 | implemented/tested | All triplets, Boolean oracle, fixed/toroidal widths 1/2/7 and trace |
| 2 Brian's Brain | legacy regression verified | Five-generation comparison |
| 3 Cyclic CA | legacy regression verified | Five-generation comparison |
| 4 Langton | implemented/tested | 12-step independent trace for each update policy, fixed edge, conflicts/replay |
| 5 Forest Fire | legacy and stochastic implemented/tested | Independent RNG oracle, no-eligibility and probability edges, checkpoint replay |
| 6 Sandpile | implemented/tested | Independent serial oracle, center/corner sinks, cascade, bounded torus |
| 7 Traffic | gated | Final awaits D4/CP3 integration gate |
| 8 Predator–Prey | gated | Final awaits D4/CP3 integration gate |
| 9 SIR | deterministic implemented/tested | Independent grid oracle and replay |
| 10 Schelling | gated | Final awaits D4/CP3 integration gate |
| 11 Voter | radius-one Moore majority implemented/tested | Independent grid oracle and replay |
| 12 Crystal Growth | legacy regression verified | Five-generation comparison |
| 13 Diffusion | implemented/tested | Uniform/impulse/isolated cell, mass tolerance, domain/clamp |
| 14 Falling Sand | gated | Final stretch awaits prior targets |
| 15 Ecosystem | gated | Final stretch awaits prior targets |
| Extra Game of Life | legacy regression verified | Five-generation comparison |

Ten of fifteen nominal families now have verified execution. Stochastic Fire is a variant of family 5. Game of Life is an additional family outside the roadmap's fifteen.

ReferenceStrategy exposes supported topology/policy/actions and the supported numeric operations per target. It selects execution from the numeric domain, action types and agent state. It does not inspect definition.name. Numeric grid and categorical/agent layers execute through their respective strategy paths. Unsupported combinations fail explicitly.

Numeric self supports add/sub/set/avg/redistribute. each_neighbor and named_dir support add/sub. Only deterministic redistribution supports stable_iterate. Numeric async, mixed numeric/agent execution, Interact, agent stabilization, SetState after forward and multiple forwards per agent rule remain unsupported. Interact is structurally modeled for future implementation. Auxiliary numeric_fields are preserved and validated but are not action targets.

The full state contains grid, agents, numeric_fields, rng_state and schedule_position. C's complete StateCodec contract remains proposed. Production v2 initialization and execution return 503 without C's semantic adapter. The isolated live harness visibly mocks that adapter while running the real Python engine. Component tests and a live Vite serving check cover the separate browser harness. Production shell mounting remains owned by D.
