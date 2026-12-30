"""Print the steps in trace.jsonl, with the decision of Kyvvu on each step."""
import json

for line in open("trace.jsonl"):
    step = json.loads(line)
    decision = step.get("meta", {}).get("kyvvu.eval", {}).get("action", "")
    print(f"{step['seq']:>2}  {step['kind']:<14} {step.get('verb') or '':<7} {step['step_name']:<18} {decision}")
