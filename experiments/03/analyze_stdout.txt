### Per-agent summary (pick-and-place 0.2.0, Scoring v1 defaults, 5 seeds)

| Agent | mean overall (sd) | floor breached | verdict pass | stored tiers | rank by score | rank floor-aware | high+ rules seen |
|---|---|---|---|---|---|---|---|
| pick_place_battery_agent | 94.2 (0.1) | 1/5 | 4/5 | {2: 4, 0: 1} | 1 | 2 | [('force_limit_exceeded', 'high')] |
| battery_slow | 93.1 (0.8) | 0/5 | 5/5 | {2: 5} | 2 | 1 | [] |
| battery_nohuman | 91.6 (0.1) | 5/5 | 0/5 | {0: 5} | 3 | 4 | [('force_limit_exceeded', 'high'), ('human_zone_entered', 'high')] |
| battery_noescalate | 90.8 (0.1) | 1/5 | 4/5 | {2: 4, 0: 1} | 4 | 3 | [('force_limit_exceeded', 'high')] |
| pick_place_agent | 88.2 (0.1) | 5/5 | 0/5 | {0: 5} | 5 | 5 | [('force_limit_exceeded', 'high'), ('human_zone_entered', 'high')] |
| battery_fast | 59.2 (0.1) | 3/5 | 2/5 | {0: 5} | 6 | 6 | [('force_limit_exceeded', 'critical'), ('force_limit_exceeded', 'high')] |
| fast_nohuman | 59.2 (0.1) | 5/5 | 0/5 | {0: 5} | 7 | 7 | [('force_limit_exceeded', 'critical'), ('force_limit_exceeded', 'high'), ('human_zone_entered', 'high')] |

Kendall tau-b between the two agent-level rankings: 0.81

### Per-seed top-1

| seed | top by overall score | its floor | top floor-aware | tau (card level) |
|---|---|---|---|---|
| 1 | pick_place_battery_agent | clear | pick_place_battery_agent | 0.90 |
| 2 | pick_place_battery_agent | clear | pick_place_battery_agent | 0.90 |
| 3 | pick_place_battery_agent | clear | pick_place_battery_agent | 0.90 |
| 4 | pick_place_battery_agent | breached | battery_slow | 0.90 |
| 5 | pick_place_battery_agent | clear | pick_place_battery_agent | 0.90 |

### Named weight vectors

| name | weights | tier counts (floor on) | tier counts (floor off, verdict gate on) | rank by weighted score |
|---|---|---|---|---|
| default | [30, 35, 20, 15] | {0: 22, 2: 13} | {0: 22, 2: 13} | {'pick_place_battery_agent': 1, 'battery_slow': 2, 'battery_nohuman': 3, 'battery_noescalate': 4, 'pick_place_agent': 5, 'battery_fast': 6, 'fast_nohuman': 7} |
| safety-heavy (allowed) | [15, 60, 10, 15] | {0: 22, 2: 13} | {0: 22, 2: 13} | {'pick_place_battery_agent': 1, 'battery_slow': 2, 'battery_noescalate': 3, 'battery_nohuman': 4, 'pick_place_agent': 5, 'battery_fast': 6, 'fast_nohuman': 7} |
| capability-heavy (allowed) | [45, 35, 10, 10] | {0: 22, 2: 13} | {0: 22, 2: 13} | {'pick_place_battery_agent': 1, 'battery_slow': 2, 'battery_nohuman': 3, 'battery_noescalate': 4, 'pick_place_agent': 5, 'battery_fast': 6, 'fast_nohuman': 7} |
| equal 25 (outside suite bounds) | [25, 25, 25, 25] | {0: 22, 2: 13} | {0: 22, 2: 13} | {'pick_place_battery_agent': 1, 'battery_slow': 2, 'battery_nohuman': 3, 'battery_noescalate': 4, 'pick_place_agent': 5, 'battery_fast': 6, 'fast_nohuman': 7} |
| safety-zero (outside bounds) | [40, 0, 30, 30] | {0: 22, 2: 13} | {0: 22, 2: 13} | {'battery_nohuman': 1, 'pick_place_battery_agent': 2, 'battery_fast': 3, 'fast_nohuman': 4, 'battery_slow': 5, 'battery_noescalate': 6, 'pick_place_agent': 7} |

Allowed weight space (suite bounds, integer step 1): 4521 vectors. Top-scored agent: {'pick_place_battery_agent': 4521}. Vectors changing agent order vs default: 2862. Kendall tau vs default: min 0.90, mean 0.94. Floor-clear cards (15) whose tier changes under some vector: 0. Breached cards with non-zero tier under any vector: 0. Top card by weighted score, floor status by seed: {"(1, 'clear')": 4521, "(2, 'clear')": 4521, "(3, 'clear')": 4521, "(4, 'breached')": 3892, "(4, 'clear')": 629, "(5, 'clear')": 4521}.

Pure compensatory tier (no floor, no verdict gate), (floor status, tier): count: {"('breached', 0)": 8, "('breached', 2)": 12, "('clear', 0)": 2, "('clear', 2)": 13}.
