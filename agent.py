import argparse
import os
import sys
from pathlib import Path

import yaml
from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend
from dotenv import load_dotenv
from kyvvu import Kyvvu, RiskClassification
from kyvvu.templates import load
from kyvvu_langchain import approval_answer
from kyvvu_langchain.middleware import KyvvuMiddleware
from langchain_anthropic import ChatAnthropic
from langchain_community.agent_toolkits import SQLDatabaseToolkit
from langchain_community.utilities import SQLDatabase
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from rich.console import Console
from rich.panel import Panel

# Load environment variables
load_dotenv()

console = Console()


def create_sql_deep_agent():
    """Create and return a text-to-SQL Deep Agent"""

    # Get base directory
    base_dir = os.path.dirname(os.path.abspath(__file__))

    # Connect to Chinook database
    db_path = os.path.join(base_dir, "chinook.db")
    db = SQLDatabase.from_uri(f"sqlite:///{db_path}", sample_rows_in_table_info=3)

    # Initialize Claude Sonnet 5.6 for toolkit initialization
    model = ChatAnthropic(model="claude-sonnet-5-6")

    # Create SQL toolkit and get tools
    toolkit = SQLDatabaseToolkit(db=db, llm=model)
    sql_tools = toolkit.get_tools()

    # Give the agent a name, a purpose and a risk class on the Kyvvu platform
    kv = Kyvvu(framework="langchain", risk_classification=RiskClassification.LIMITED)
    if os.getenv("KV_API_KEY"):
        kv.register_agent(
            name="Chinook SQL agent",
            purpose="Answers questions about the Chinook music store database",
            store_metadata=True,
        )

    # Add our own rule to the behavior template of kyvvu-langchain
    rules = yaml.safe_load(Path(base_dir, "templates", "personal-data.yaml").read_text())
    template = load("langchain").overlay(rules, extend=True)

    # Create the Deep Agent with all parameters
    agent = create_deep_agent(
        model=model,  # Claude Sonnet 5.6
        memory=["./AGENTS.md"],  # Agent identity and general instructions
        skills=[
            "./skills/"
        ],  # Specialized workflows (query-writing, schema-exploration)
        tools=sql_tools,  # SQL database tools
        subagents=[],  # No subagents needed
        backend=FilesystemBackend(root_dir=base_dir),  # Persistent file storage
        middleware=[KyvvuMiddleware(kv, template=template, on_block="ask")],  # Checks every call, and asks when an approval is missing
        checkpointer=InMemorySaver(),  # Lets the run wait for the answer
    )

    return agent


def run(agent, question):
    """Run the agent, and ask in the terminal when a call needs an approval"""
    config = {"configurable": {"thread_id": "demo"}}
    result = agent.invoke({"messages": [{"role": "user", "content": question}]}, config)
    while waiting := result.get("__interrupt__"):
        answers = {}
        for item in waiting:
            console.print(f"[bold yellow]{item.value['question']}[/bold yellow]")
            approved = console.input("Type yes to approve: ").strip().lower() == "yes"
            answers[item.id] = approval_answer(item.value, approved)
        result = agent.invoke(Command(resume=answers), config)
    return result


def main():
    """Main entry point for the SQL Deep Agent CLI"""
    parser = argparse.ArgumentParser(
        description="Text-to-SQL Deep Agent powered by LangChain Deep Agents and Claude Sonnet 5.6",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python agent.py "What are the top 5 best-selling artists?"
  python agent.py "Which employee generated the most revenue by country?"
  python agent.py "How many customers are from Canada?"
        """,
    )
    parser.add_argument(
        "question",
        type=str,
        help="Natural language question to answer using the Chinook database",
    )

    args = parser.parse_args()

    # Display the question
    console.print(
        Panel(f"[bold cyan]Question:[/bold cyan] {args.question}", border_style="cyan")
    )
    console.print()

    # Create the agent
    console.print("[dim]Creating SQL Deep Agent...[/dim]")
    agent = create_sql_deep_agent()

    # Invoke the agent
    console.print("[dim]Processing query...[/dim]\n")

    try:
        result = run(agent, args.question)

        # Extract and display the final answer
        final_message = result["messages"][-1]
        answer = final_message.text

        console.print(
            Panel(f"[bold green]Answer:[/bold green]\n\n{answer}", border_style="green")
        )

    except Exception as e:
        console.print(
            Panel(f"[bold red]Error:[/bold red]\n\n{str(e)}", border_style="red")
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
