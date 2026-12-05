# Formal verification of Steve

The GDS workflow runs two separate proofs. Neither edits the tapeout sources.
The properties job can run immediately. The equivalence job consumes the
same workflow run's routed netlist. A skipped job is not a pass.

## Reproduce locally

From the repository root on Debian 13 with Git, make, Python 3, Yosys 0.52
and Z3 4.13.3 installed, run the following in a POSIX shell.

```sh
mkdir -p build
git clone https://github.com/YosysHQ/sby.git build/sby
git -C build/sby checkout b21f778333efc1e7c33fe22b56d43f87e4f759d4
make -C build/sby install PREFIX="$PWD/build/tools"
export PATH="$PWD/build/tools/bin:$PATH"
python3 formal/properties.py
```

Download the matching GDS run's `tt_submission` artifact. Extract it so
`build/routed/tt_submission/commit_id.json` and `build/routed/src/project.v`
exist. The comparison checks all five RTL files against the checkout.

```sh
git clone https://github.com/google/globalfoundries-pdk-libs-gf180mcu_fd_sc_mcu7t5v0.git build/gf
git -C build/gf checkout 43beb45e4d323a76239de436db2df6732e9a689b
python3 formal/equivalence.py build/routed build/gf
```

## What is proved

Both checks use a synchronous, binary digital model of the ASIC with
`rst_n` sampled low on the first edge. The initial register contents are
unconstrained. Later reset, enable, switches and MISO are arbitrary. The
Arty wrapper, analog performance, propagation delays, metastability, and
physical correctness of the peripheral are outside these proofs.

* **Properties** — SymbiYosys runs SMTBMC base and induction checks with
  Z3. Depth 5 is the induction search bound. Require PASS from both parts.
  Separate assertion files are inserted into scratch copies of the top
  and player. They check pin directions, reset, start sampling, the initial
  SPI command/address, source and speed retention, ROM isolation, no
  prefetch underrun, PWM duration and high time, bitmap capture and
  stability, and stopping on an end marker. The proof maps the score ROM
  to constant logic so induction uses the actual score. It checks the
  closing rest and end marker, early release, and preservation of other
  events until their timers expire. The prefetch invariant counts
  the remaining SCK edges against the shortest event. No assumption
  requires flash to contain a stop word. An endless stream can play forever.
  The tests in `test/` still check musical content and real transactions.
* **Equivalence** — Yosys compares all 24 output bits and selected state
  witnesses for arbitrary input traces after reset. The comparison skips
  pre-reset output values. Two-step induction sufficed for the original
  fcccaf2 build. The proof includes the player segment registers behind the LCD mux and uses the routed aliases for scan coordinates. The reference player FSM is expanded to match the routed one-hot
  encoding. Net names and encoding can change after resynthesis. Investigate
  mapping changes before diagnosing an RTL bug. Never assume matching state.
  The miter proves this correspondence together with the outputs.
  Pinless artwork, power-only fillers and supply connections are excluded.
  The flow imports the used standard cells' nominal Liberty Boolean functions
  from the pinned upstream GF180 library. It does not simulate timing.
  A negative control must first produce a base-case counterexample when
  segment A is inverted only in the temporary reference. A tool error or
  inconclusive proof fails the job.

Inspect `build/formal/proof/` for SBY logs and counterexamples and
`build/formal/lec/{negative,proof}.log` for the equivalence runs.
