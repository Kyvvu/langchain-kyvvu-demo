"""Print the steps in trace.jsonl, with the decision of Kyvvu or of a person on each step."""
import json

for line in open("trace.jsonl"):
    step = json.loads(line)
    if "seq" not in step:  # An incident. Its step has a line of its own.
        continue
    decision = step.get("meta", {}).get("kyvvu.eval", {}).get("action", "")
    if step["kind"] == "step.gate":
        decision = step["output"]["decision"]
    print(f"{step['seq']:>2}  {step['kind']:<14} {step.get('verb') or '':<7} {step['step_name']:<18} {decision}")
