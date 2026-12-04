# Roundabout Entry Expert System

A rule-based decision-support system for roundabout entry, built with CLIPS and Python. It evaluates simulated traffic observations against an explicit knowledge base and produces explainable entry decisions, validated through automated regression tests and reproducible performance benchmarks.

**Technology stack:** CLIPS 6.4 · Python 3.12 · clipspy 1.0.6 · Tictac 6.12

## Overview

The system models entry into a signed, unsignalized roundabout. Its decision logic considers circulating vehicles, pedestrian crossings, obstacles, entry availability, vehicle speed, visibility, and the quality of perception data.

- **Symbolic reasoning:** 12 decision rules executed by the native CLIPS inference engine.
- **Explainability:** a single decision per frame, with explicit reasons for refusal when applicable.
- **Conservative validation:** entry is prohibited by default and allowed only after all required conditions are satisfied.
- **Reproducible evaluation:** six scenarios, 180 input frames, automated validation, and statistical performance reports.

## Quick Start

The repository includes a self-contained Windows x64 runtime. No global Python or CLIPS installation is required to use the bundled launcher.

```powershell
git clone https://github.com/vasibreban27/SE-Rundabout-ExpertSystem.git
cd SE-Rundabout-ExpertSystem
.\RULARE.cmd --scenariu s5
```

Execute commands from the repository root. Scenario IDs range from `s1` to `s6`; omit `--scenariu` to run all scenarios. The `.cmd` scripts pause before exiting.

| Command | Purpose |
| --- | --- |
| `.\RULARE.cmd` | Execute and verify all scenarios |
| `.\RULARE.cmd --scenariu s5` | Execute a single scenario |
| `.\unelte\VERIFICARE.cmd` | Validate decisions and restrictions against expected results |
| `.\unelte\TESTE.cmd` | Run the regression suite |
| `.\unelte\MASURATORI.cmd` | Benchmark all scenarios with one warm-up and 30 measured repetitions |

### Example output

The CLI currently emits Romanian messages. The following excerpt from scenario 5 illustrates the decision format and final verification summary:

```text
Cadrul 23: INTERZIS - asteapta, nu patrunde: intersectia este blocata.
Cadrul 24: PERMIS - poate patrunde in sensul giratoriu.
Cadrul 25: INTERZIS - asteapta, nu patrunde: vehicul cu prioritate in sens.
...
Cadrul 28: PERMIS - poate patrunde in sensul giratoriu.
Cadrul 29: PERMIS - poate patrunde in sensul giratoriu.
Cadrul 30: INTERZIS - automobilul este deja in sens; intrarea nu se mai aplica.
Scenariul 5: 30 cadre verificate, 3 PERMIS / 27 INTERZIS.
```

`PERMIS` means entry is allowed by the model. `INTERZIS` means entry is denied due to a restriction, insufficient information, or an inapplicable maneuver. Frame 30 illustrates the latter: the vehicle is already inside the roundabout.

### Direct execution

For automated runs without an interactive pause:

```powershell
.\runtime\python.exe -B src\ruleaza.py --scenariu s5
.\runtime\python.exe -B src\ruleaza.py --verifica
.\runtime\python.exe -B tests\teste.py
.\runtime\python.exe -B src\ruleaza.py --masuratori --k 30 --incalzire 1
```

With a separately installed compatible Python environment:

```bash
python -m pip install -r src/requirements.txt
python src/ruleaza.py --scenariu s5
```

The rules can also be executed from a standalone CLIPS console, with the working directory set to the repository root:

```clips
(batch* "src/go")
```

Native execution defaults to `scene1`; change `?*perceptsDir*` in [`src/headers.clp`](src/headers.clp) to select another scenario. It stops after frame 30. The native batch uses the CLIPS `time` clock; use the Python runner for high-resolution benchmarking.

## Architecture

```mermaid
flowchart LR
    A["Synthetic traffic snapshots"] --> B["PERCEPT-MANAGER"]
    B --> C["Temporary beliefs (ag_bel)"]
    C --> D["CLIPS inference engine"]
    E["Decision rules (R01-R12)"] --> D
    D --> F["Decision and restriction codes"]
    F --> G["Console output and verification"]
    F --> H["CSV / JSON reports"]
```

The Tictac module structure coordinates perception loading and inference. For each frame, `ag_percept` facts are converted into temporary `ag_bel` facts. CLIPS evaluates the knowledge base through forward chaining, emits the decision, and clears temporary state before processing the next frame.

Rule salience controls initialization, restriction evaluation, final validation, output, and cleanup. Python embeds the native engine through clipspy and handles orchestration, validation, timing, and reporting; the traffic decision logic remains entirely in CLIPS.

### Perception model

The current implementation consumes interpreted, synthetic observations rather than raw sensor streams. The following components describe a conceptual physical implementation, not integrated hardware.

| Proposed component | Observations |
| --- | --- |
| Camera and object classifier | Vehicles, pedestrians, obstacles, signs, marked crossings |
| LiDAR and temporal tracking | Distances, motion, trajectory conflicts, estimated time to conflict (`ttc_s`) |
| Wheel-speed sensors / odometry / CAN | Ego-vehicle speed (`speed_kmh`) |
| Sensor fusion and local map | Entry zone, available space, usable visibility |
| Diagnostics and coverage assessment | Perception subsystem health and coverage (`sensors1`) |

`sensors1` represents the aggregate perception subsystem, not an individual physical sensor.

## Knowledge Base

The decision rules are implemented in [`src/DRIVER-AGENT.clp`](src/DRIVER-AGENT.clp). Thresholds and templates are defined in [`src/headers.clp`](src/headers.clp).

| ID | CLIPS rule | Behavior |
| --- | --- | --- |
| R01 | `init-entry` | Initialize each decision as prohibited. |
| R02 | `incomplete-context` | Reject entry when essential data is missing or invalid, sensor health is degraded, or coverage is incomplete. |
| R03 | `unconfirmed-roundabout` | Reject entry when the roundabout has not been confirmed. |
| R04 | `outside-entry-area` | Reject entry validation outside the entry line. |
| R05 | `entry-speed-too-high` | Reject entry above 15 km/h. |
| R06 | `insufficient-visibility` | Reject entry when usable visibility is below 40 m. |
| R07 | `blocked-entry` | Reject entry when the required entry space is blocked. |
| R08 | `circulating-vehicle-conflict` | Reject entry when a circulating vehicle has a conflicting path and an estimated time to conflict of 5 s or less. |
| R09 | `pedestrian-on-crosswalk` | Reject entry when a pedestrian on a marked crossing conflicts with the ego vehicle's path. |
| R10 | `obstacle-on-entry-path` | Reject entry when an obstacle conflicts with the entry path. |
| R11 | `incomplete-object` | Reject entry when an observed vehicle, pedestrian, or obstacle lacks required attributes. |
| R12 | `validate-roundabout-entry` | Allow entry only when all mandatory conditions are satisfied and no restrictions exist. |

R01 establishes default denial, R02–R11 collect restrictions, and R12 grants permission after validation. Multiple restrictions can coexist.

## Evaluation Scenarios

Each scenario contains 30 synthetic snapshots at a nominal interval of 0.2 s. The interval orders the inputs; it is not a physical simulation timestep.

| Scenario | Coverage | Frames allowing entry |
| --- | --- | --- |
| [s1](scenes/scenariul%201) | Clear roundabout and speed reduction from 18 to 15 km/h | t8–t29 |
| [s2](scenes/scenariul%202) | Right-of-way for a circulating vehicle | t19–t29 |
| [s3](scenes/scenariul%203) | Multiple vehicles and the 5 s / 5.2 s conflict-time boundary | t25–t29 |
| [s4](scenes/scenariul%204) | Pedestrian crossing followed by a circulating vehicle | t21, t25–t29 |
| [s5](scenes/scenariul%205) | Blocked entry, temporary obstacle, and subsequent vehicle conflict | t24, t28–t29 |
| [s6](scenes/scenariul%206) | Reduced visibility, degraded sensors, partial coverage, and unknown speed | t25–t29 |

Frame 30 represents the vehicle already inside the roundabout in every scenario. Inputs are in [`percepts/`](percepts/); expected decisions and restrictions are in [`scenes/asteptat.csv`](scenes/asteptat.csv).

## Validation and Performance

Results below are drawn from the committed evaluation reports, not a live CI status.

| Validation metric | Recorded result |
| --- | ---: |
| Expected decisions and restriction codes matched | 180/180 |
| Regression tests passed | 58/58 |
| Additional test cases | 41 |
| CLIPS conflict-resolution strategies evaluated | 7 |
| Decisions verified across strategies | 1260 |
| Measured frame-processing durations | 5400 |
| Zero-duration measurements | 0 |

The regression suite covers boundary conditions, incomplete inputs, multiple restrictions, all seven CLIPS strategies, native batch execution, and output consistency.

### Benchmark results

Recorded on **02.12.2026, 21:02 +0200** with 30 measured repetitions per frame after 1 warm-up run(s) per scenario. All durations in the table are in milliseconds.

| Scenario | Allowed | Prohibited | Mean (ms) | Std. dev. (ms) | P95 (ms) | Max (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| s1 | 22 | 8 | 0.10546 | 0.04380 | 0.17760 | 0.79450 |
| s2 | 11 | 19 | 0.13250 | 0.04546 | 0.22340 | 0.41430 |
| s3 | 5 | 25 | 0.11542 | 0.02748 | 0.15980 | 0.43360 |
| s4 | 6 | 24 | 0.10960 | 0.02187 | 0.14920 | 0.26760 |
| s5 | 3 | 27 | 0.10712 | 0.01996 | 0.14370 | 0.20990 |
| s6 | 5 | 25 | 0.10821 | 0.03007 | 0.16090 | 0.49780 |

Environment: Windows-11-10.0.26300-SP0; Python 3.12.8; Intel64 Family 6 Model 142 Stepping 12, GenuineIntel; 8 logical processors. Reported clock resolution: 100 ns.

### Measurement methodology

The runner exposes Python's monotonic `time.perf_counter_ns()` clock to CLIPS. Timing includes conversion of perceptions into beliefs, inference, captured output, temporary-state cleanup, and callback overhead. It excludes file loading, rule loading, Python startup, physical console rendering, and sensor acquisition.

Frame-level statistics use the arithmetic mean, sample variance, sample standard deviation, minimum, and maximum. Scenario-level statistics aggregate all measured frames and also include the median and the nearest-rank 95th percentile (`ceil(0.95 * n)`). These are host-dependent experimental measurements, not real-time guarantees.

Reports and raw data are available in [`rezultate/`](rezultate/):

| Artifact | Contents |
| --- | --- |
| [`raport_masuratori.json`](rezultate/raport_masuratori.json) | Benchmark configuration and scenario-level statistics |
| [`raport_regresie.json`](rezultate/raport_regresie.json) | Recorded regression results |
| `timpi_sN.csv` | Per-frame timing statistics |
| `timpi_brut_sN.csv` | Individual timing observations |
| `decizii_sN.csv` / `log_sN.txt` | Decision verification and execution logs |

CSV files use semicolon delimiters and decimal points. Timing values are stored primarily in seconds; the frame-level CSV also provides the mean in milliseconds.

## Repository Structure

```text
.
├── src/            # CLIPS knowledge base, modules, and Python runner
├── percepts/       # Scenario input facts
├── scenes/         # Scenario specifications and expected results
├── tests/          # Automated regression suite
├── rezultate/      # Execution logs, timing data, and reports
├── documentatie/   # Technical report and LaTeX source
├── unelte/         # Verification, benchmarking, and maintenance utilities
├── runtime/        # Bundled Windows x64 Python/clipspy runtime
└── RULARE.cmd      # Windows launcher
```

## Documentation and Maintenance

- [Technical report (Romanian, PDF)](documentatie/Documentatie_Sens_Giratoriu.pdf)
- [LaTeX source](documentatie/Documentatie_Sens_Giratoriu.tex)
- [Maintenance utilities (Romanian)](unelte/README.md)

Execution updates decision logs and the verification report. Benchmarking replaces timing data and the aggregate measurement report; a single-scenario benchmark produces a partial aggregate report. To reproduce a complete evaluation, run verification, benchmarking, and regression testing in that order. Commands return exit code 0 on success and a nonzero code on failure.

To regenerate the report and this README from the stored evaluation results using a standard Python installation:

```powershell
python -m pip install -r unelte/requirements-documentatie.txt
python unelte/genereaza_documentatia.py
.\runtime\python.exe -B unelte\manifest.py --actualizeaza
.\runtime\python.exe -B unelte\manifest.py
```

Close the PDF before regenerating it on Windows. The documentation generator is not required for normal application execution.

## Scope and Limitations

This is an academic expert-system prototype, not a production autonomous-driving or vehicle-control system. It operates on synthetic perception facts and does not implement physical sensing, sensor fusion, trajectory estimation, or vehicle actuation.

The 15 km/h speed threshold, 40 m visibility threshold, and 5 s conflict-time threshold are model parameters, not universal statutory limits. A conflict time above 5 s does not transfer right-of-way to the entering vehicle. Traffic signals, police direction, emergency-vehicle priority, lane changes, and roundabout exits are outside the modeled scope.

## References and Contributors

The traffic rules draw on the Romanian road code (Emergency Ordinance No. 195/2002, Articles 56 and 57(3)–(4)) and its implementing regulation (Government Decision No. 1391/2006, Article 135(d) and (h)), as documented in the technical report. The Tictac 6.12 laboratory framework and the [Overtaking Expert System](https://github.com/BiancaMitroi/SE-OvertakingExpertSystem/tree/main/Overtaking-Expert-System) by Bianca Mitroi and Vlad Ursache provided the structural reference.

Further technical references and component licenses are available in the [technical report](documentatie/Documentatie_Sens_Giratoriu.pdf) and [`runtime/`](runtime/).

Developed by **Pal Roland** (s1–s3) and **Breban Vasile Sergiu** (s4–s6). Scenario ownership is recorded in [`scenes/echipa.json`](scenes/echipa.json). The rule base, integration, tests, and documentation are shared contributions.
