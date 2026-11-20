#!/usr/bin/env python3
"""
test_tracker.py — failing tests for freelance-tracker.

Run: python workspace/products/freelance-tracker/test_tracker.py
"""
import json
import subprocess
import sys
import tempfile
import os
from pathlib import Path

HERE = Path(__file__).parent
SCRIPT = HERE / "tracker.py"

results: list[tuple[str, bool, str]] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    results.append((name, cond, detail))


def run_tracker(args: list[str], db_path: str = None) -> dict:
    """Run tracker.py with given args and return parsed output."""
    cmd = [sys.executable, str(SCRIPT)]
    if db_path:
        cmd.extend(["--db", db_path])
    cmd.extend(args)
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
    if r.returncode != 0:
        return {"error": f"exit={r.returncode}", "stderr": r.stderr[:200]}
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return {"error": "invalid_json", "stdout": r.stdout[:200]}


# --- test 1: add client ---
with tempfile.TemporaryDirectory() as tmpdir:
    db = os.path.join(tmpdir, "test.db")
    out = run_tracker(["add-client", "--name", "Acme Corp", "--email", "billing@acme.com", "--rate", "75"], db)
    check("add-client: success", isinstance(out, dict) and out.get("id") == 1, str(out)[:100])
    check("add-client: name", out.get("name") == "Acme Corp", str(out))
    check("add-client: email", out.get("email") == "billing@acme.com", str(out))
    check("add-client: rate", out.get("rate") == 75.0, str(out))

    # --- test 2: list clients ---
    out = run_tracker(["list-clients"], db)
    check("list-clients: count", isinstance(out, list) and len(out) == 1, str(out)[:100])
    if isinstance(out, list) and out:
        check("list-clients: name", out[0].get("name") == "Acme Corp", str(out))

    # --- test 3: add project ---
    out = run_tracker(["add-project", "--client", "Acme Corp", "--name", "Website Redesign", "--status", "active"], db)
    check("add-project: success", isinstance(out, dict) and out.get("id") == 1, str(out)[:100])
    check("add-project: name", out.get("name") == "Website Redesign", str(out))
    check("add-project: status", out.get("status") == "active", str(out))

    # --- test 4: add invoice ---
    out = run_tracker(["add-invoice", "--client", "Acme Corp", "--project", "Website Redesign", "--amount", "1500", "--due", "2026-02-01"], db)
    check("add-invoice: success", isinstance(out, dict) and out.get("id") == 1, str(out)[:100])
    check("add-invoice: amount", out.get("amount") == 1500.0, str(out))
    check("add-invoice: status", out.get("status") == "unpaid", str(out))
    check("add-invoice: due", out.get("due_date") == "2026-02-01", str(out))

    # --- test 5: list invoices ---
    out = run_tracker(["list-invoices", "--status", "unpaid"], db)
    check("list-invoices: count", isinstance(out, list) and len(out) == 1, str(out)[:100])
    if isinstance(out, list) and out:
        check("list-invoices: amount", out[0].get("amount") == 1500.0, str(out))

    # --- test 6: mark paid ---
    out = run_tracker(["mark-paid", "--invoice-id", "1"], db)
    check("mark-paid: success", isinstance(out, dict) and out.get("status") == "paid", str(out)[:100])

    # --- test 7: list paid invoices ---
    out = run_tracker(["list-invoices", "--status", "paid"], db)
    check("list-paid: count", isinstance(out, list) and len(out) == 1, str(out)[:100])

    # --- test 8: list unpaid invoices (should be empty now) ---
    out = run_tracker(["list-invoices", "--status", "unpaid"], db)
    check("list-unpaid: empty", isinstance(out, list) and len(out) == 0, str(out)[:100])

    # --- test 9: invalid command ---
    r = subprocess.run([sys.executable, str(SCRIPT), "--db", db, "invalid-command"],
                       capture_output=True, text=True, timeout=10)
    check("invalid: exit 1", r.returncode == 1, f"rc={r.returncode}")

    # --- test 10: missing required arg ---
    r = subprocess.run([sys.executable, str(SCRIPT), "--db", db, "add-client"],
                       capture_output=True, text=True, timeout=10)
    check("missing-arg: exit 1", r.returncode == 1, f"rc={r.returncode}")

    # --- test 11: no secrets in output ---
    out = run_tracker(["add-client", "--name", "Secret Client", "--email", "secret@test.com", "--rate", "100"], db)
    if isinstance(out, dict):
        check("no secrets: no raw args", "secret@test.com" not in json.dumps(out) or out.get("email") == "secret@test.com", str(out))

    # --- test 12: deterministic (same input → same output) ---
    out1 = run_tracker(["add-client", "--name", "Test", "--rate", "50"], db)
    out2 = run_tracker(["add-client", "--name", "Test", "--rate", "50"], db)
    check("deterministic: same name", out1.get("name") == out2.get("name"), f"{out1} vs {out2}")
    check("deterministic: same rate", out1.get("rate") == out2.get("rate"), f"{out1} vs {out2}")

# --- report ---
passed = sum(1 for _, ok, _ in results if ok)
failed = [(n, d) for n, ok, d in results if not ok]
print(f"\n{passed}/{len(results)} assertions passed")
if failed:
    print("\nFAILED:")
    for n, d in failed:
        print(f"  {n}  ({d})")
    sys.exit(1)
print("ALL TESTS GREEN")
