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
cp .env.example .env    # then add your Anthropic API key
python reset.py
export KV_LOG_LOCATION=trace.jsonl
python agent.py "How many customers are from Canada?"
```

Ask for a change, and Kyvvu asks you to approve it before it runs:

```sh
python agent.py "Delete all invoices of customer 1."
```

`python reset.py` restores the database.

## What we changed in the agent

The first commit is the example of Deep Agents without changes. The second commit replaces its model, which Anthropic retired in November 2026. Each step after that is a commit of its own.

| Step | Change |
|---|---|
| 1 | `AGENTS.md` lets the agent correct data on request |
| 2 | `agent.py` gets one argument: `middleware=[KyvvuMiddleware()]` |
| 3 | `agent.py` asks a person when a call needs an approval |
| 5 | `agent.py` gives the agent a name, a purpose and a risk class on the Kyvvu platform |
| 7 | `manifests/` has three of Kyvvu's public example manifests |
| 8 | `templates/personal-data.yaml` labels queries on customers and employees as personal data |
| 9 | The Data Exfiltration Guard only covers messages that the agent sends |
| 10 | `manifests/text-to-sql.yaml` has two policies for this agent |

The other steps of the blog post need no change in the code.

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

Our code is under the [Apache License 2.0](LICENSE). `agent.py`, `AGENTS.md` and `skills/` come from Deep Agents, and `data/chinook.db` comes from the [Chinook database](https://github.com/lerocha/chinook-database). Both have an MIT licence, and the texts are in [licenses](licenses).
