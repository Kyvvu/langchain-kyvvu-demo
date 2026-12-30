# Adding Kyvvu to a LangChain agent

This repository takes an existing LangChain agent and adds [Kyvvu](https://kyvvu.com) to it, from the first install to policies of your own. It belongs to a blog post.

> **Work in progress.** The blog post is not published yet, and the code can still change.

The agent is the [text-to-SQL example](https://github.com/langchain-ai/deepagents/tree/main/examples/text-to-sql-agent) of LangChain's Deep Agents. It answers questions about Chinook, a sample database of a music store. It can run any SQL statement that the model writes, and it can read and write files in this folder.

## Run the agent

You need Python 3.11 or higher and an [Anthropic API key](https://console.anthropic.com/).

```sh
git clone https://github.com/Kyvvu/langchain-kyvvu-demo.git
cd langchain-kyvvu-demo
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # then replace your_api_key_here by your Anthropic API key
python reset.py
export KV_LOG_LOCATION=trace.jsonl
python agent_kyvvu.py "How many customers are from Canada?"
python show_log.py
```

## What is in this repository

| File | Content |
|---|---|
| `agent.py` | The example of Deep Agents. We only replaced its model, which Anthropic retired in November 2026. |
| `agent_kyvvu.py` | The same agent, checked by Kyvvu. Run `diff agent.py agent_kyvvu.py` to see what we added. |
| `AGENTS.md`, `skills/` | The instructions of the agent, from the example of Deep Agents. |
| `reset.py` | Restores the database. |
| `show_log.py` | Prints the steps in `trace.jsonl`, with the decision of Kyvvu on each step. |
| `manifests/` | Three of Kyvvu's example manifests, and `text-to-sql.yaml`, which we wrote for this agent. In the Data Exfiltration Guard we changed one policy, so that it only covers messages that the agent sends. |
| `templates/personal-data.yaml` | A rule that labels queries on customers and employees as personal data. Use it with `--template`. |

## Use another manifest

Without a Kyvvu account, the agent uses the example manifest of `kyvvu-langchain`. To use one from this repository, give its path:

```sh
export KV_POLICY_FILE=manifests/text-to-sql.yaml
```

To use the [Kyvvu platform](https://docs.kyvvu.com/getting-started/connect/), run `kyvvu connect` in this folder. You then assign the manifests on the platform.

The manifests are examples. They give no guarantee that an agent is secure.

## Tests

The tests run the local steps with a scripted model. They need no API key.

```sh
pip install pytest
pytest tests
```

## Licence

Our code is under the [Apache License 2.0](LICENSE). `agent.py`, `AGENTS.md` and `skills/` come from Deep Agents, `agent_kyvvu.py` is based on `agent.py`, and `data/chinook.db` comes from the [Chinook database](https://github.com/lerocha/chinook-database). Both have an MIT licence, and the texts are in [licenses](licenses).
