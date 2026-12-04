"""Run assertions in disposable source copies. Invoke from the repo root."""
from pathlib import Path
import subprocess

out = Path("build/formal")
out.mkdir(parents=True, exist_ok=True)
for source, checks in [("project.v", "pins"), ("flash_player.v", "player")]:
    rtl = (Path("src") / source).read_text()
    if rtl.count("endmodule") != 1:
        raise ValueError(f"Expected exactly one module in {source}")
    if source == "project.v":
        rtl = rtl.replace("(* keep *) ttgf_le_poisson_steve_art fish_art ();", "")
    assertions = Path(f"formal/{checks}.svh").read_text()
    (out / source).write_text(rtl.replace("endmodule", assertions + "\nendmodule"))
subprocess.run(["sby", "-f", "-d", str(out / "proof"), "formal/player.sby"], check=True)
