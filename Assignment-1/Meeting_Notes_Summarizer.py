"""
===========================================================================
 MEETING NOTES SUMMARIZER -- A Beginner's LangChain Single-Agent Project
===========================================================================

 WHAT THIS PROJECT TEACHES YOU:
   1. How LangChain works (chains, prompts, LLMs, tools, agents)
   2. How to build a SINGLE AGENT that uses tools
   3. How to connect LangChain to OpenAI
   4. How prompt templates shape LLM output
   5. How an agent "thinks" using a tool-calling loop

 HOW LANGCHAIN WORKS (the big picture):
   LangChain is a framework that makes it easy to build LLM-powered apps.

     [User Input] --> [Prompt Template] --> [LLM (GPT)] --> [Output]

   - Prompt Template : A reusable template with placeholders (like a form)
   - LLM            : The AI model that generates text (OpenAI GPT)
   - Output         : The generated response

 WHAT IS AN AGENT?
   An agent is an LLM that can USE TOOLS and DECIDE what to do next.
   Unlike a simple chain (input -> LLM -> output), an agent can:
     1. Think about what it needs to do
     2. Pick a tool to use
     3. Use the tool and see the result
     4. Decide if it needs more steps or if it's done

   This is the tool-calling loop:
     THINK -> ACT -> OBSERVE -> THINK -> ... -> FINAL ANSWER

 HOW THIS PROJECT FLOWS:
   1. User provides raw meeting notes.
   2. Agent calls summarize_meeting_notes tool -> creates a structured meeting summary.
   3. Agent calls extract_action_items tool -> extracts action items with owners and deadlines.
   4. Agent returns the final summary and numbered action item list.

 KEY LANGCHAIN COMPONENTS USED:
   - ChatOpenAI      : LLM wrapper that sends prompts to OpenAI's GPT API
   - PromptTemplate  : Template with {placeholders} filled before sending to LLM
   - @tool decorator : Turns a Python function into a tool the agent can call
   - create_agent    : Wires LLM + tools + system prompt into a runnable agent

 SETUP:
   1. pip install -r requirements.txt
   2. Copy .env.example to .env and add your OpenAI API key
   3. python MeetingNotesSummarizer.py

 See langchain_tutorial.md for a full beginner's guide to LangChain.
 See architecture_diagram.drawio for a visual diagram of this project.
===========================================================================
"""

import logging
import sys
import os

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage
from langchain.agents import create_agent

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("MeetingNotesSummarizer")

logger.info("Starting Meeting Notes Summarizer Agent...")

load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")
if not api_key or api_key.startswith("sk-your"):
    logger.error("OPENAI_API_KEY not set! Copy .env.example to .env and add your key.")
    sys.exit(1)

logger.info("API key loaded successfully")
logger.info("All LangChain components imported")
logger.info("Initializing the LLM (OpenAI GPT)...")

llm = ChatOpenAI(
    model="gpt-4.1-mini",
    temperature=0.7,
    verbose=True,
)

logger.info("LLM initialized: model=gpt-4.1-mini, temperature=0.7")
logger.info("Defining agent tools...")


@tool
def summarize_meeting_notes(meeting_notes: str) -> str:
    """
    Extracts and organizes raw meeting notes into a clean structured summary.
    Input should be the raw meeting notes text.
    Returns a summary with Attendees, Key Discussions, and Decisions Made.
    """
    logger.info(f"[Tool: summarize_meeting_notes] Received meeting notes.")

    summary_prompt = PromptTemplate(
        input_variables=["meeting_notes"],
        template="""You are an executive assistant.

Given these raw meeting notes, extract and organize the key discussion points, decisions made, and topics covered into a clean meeting summary.

Include the following sections when possible:
- Attendees
- Key Discussions
- Decisions Made

Meeting notes:
{meeting_notes}

Return ONLY the structured meeting summary with section headings and concise content.""",
    )

    formatted_prompt = summary_prompt.format(meeting_notes=meeting_notes)
    logger.info("[Tool: summarize_meeting_notes] Sending prompt to LLM...")

    response = llm.invoke(formatted_prompt)

    logger.info("[Tool: summarize_meeting_notes] Summary created successfully!")
    return response.content


@tool
def extract_action_items(meeting_notes: str) -> str:
    """
    Identifies action items from raw meeting notes.
    Input should be the raw meeting notes text.
    Returns a numbered list of action items in the format:
    [Owner] — [Task] — [Deadline]
    """
    logger.info("[Tool: extract_action_items] Extracting action items...")

    action_prompt = PromptTemplate(
        input_variables=["meeting_notes"],
        template="""You are an executive assistant that extracts action items from meeting notes.

Identify every action item from these notes and format each one as:
[Owner] — [Task] — [Deadline]

Rules:
- If an owner is mentioned, use that person or team.
- If no owner is clear, use TBD.
- If no deadline is stated, use TBD.
- Return a numbered list only.

Meeting notes:
{meeting_notes}

Return ONLY the numbered list of action items.""",
    )

    formatted_prompt = action_prompt.format(meeting_notes=meeting_notes)
    logger.info("[Tool: extract_action_items] Sending prompt to LLM for extraction...")

    response = llm.invoke(formatted_prompt)

    logger.info("[Tool: extract_action_items] Action items extracted successfully!")
    return response.content


tools = [summarize_meeting_notes, extract_action_items]
logger.info(f"Tools registered: {[t.name for t in tools]}")
logger.info("Creating the agent...")

SYSTEM_PROMPT = """You are an executive assistant who turns chaotic meeting notes into structured, actionable records.

When the user provides raw meeting notes, follow these steps:
1. First, use the summarize_meeting_notes tool to create a structured meeting summary with sections for Attendees, Key Discussions, and Decisions Made.
2. Then, use the extract_action_items tool to identify all action items, who is responsible, and deadlines.
3. Return a combined final answer that contains both the structured meeting summary and the numbered action item list.

Always use both tools in order: summary first, then action items."""

agent_graph = create_agent(
    model=llm,
    tools=tools,
    system_prompt=SYSTEM_PROMPT,
    debug=True,
)

logger.info("Agent created and ready to run!")


def run_meeting_notes_agent(meeting_notes: str) -> str:
    """
    Main function to run the meeting notes summarizer.

    Args:
        meeting_notes: Raw meeting notes text to summarize and extract action items from.

    Returns:
        The agent's combined output with a structured meeting summary and numbered action items.
    """
    logger.info("=" * 60)
    logger.info(f"USER'S Meeting Notes: {meeting_notes}")
    logger.info("=" * 60)
    logger.info("Agent is now thinking... watch the tool-calling loop below!")
    logger.info("-" * 60)

    result = agent_graph.invoke(
        {"messages": [HumanMessage(content=meeting_notes)]}
    )

    final_output = result["messages"][-1].content

    logger.info("-" * 60)
    logger.info("Agent finished! Here's your meeting summary and action items:")
    logger.info("=" * 60)

    return final_output


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  Meeting Notes summarizer - A Beginner's LangChain Single-Agent Project")
    print("  Powered by LangChain + OpenAI")
    print("=" * 60)
    print("\nCopy the meeting notes you want to make it structured and actionable, and the agent will")
    print("A structured meeting summary with sections for Attendees (if mentioned), Key Discussions, and Decisions Made.\n")
    print("Type 'quit' to exit.\n")

    while True:
        meeting_notes = input("Your meeting notes: ").strip()

        if not meeting_notes:
            print("Please enter some meeting notes.\n")
            continue

        if meeting_notes.lower() in ("quit", "exit", "q"):
            print("\nGoodbye! Happy summarizing!")
            break

        try:
            agent_output = run_meeting_notes_agent(meeting_notes)

            print("\n" + "=" * 60)
            print("YOUR MEETING SUMMARY & ACTION ITEMS:")
            print("=" * 60)
            print(agent_output)
            print("=" * 60 + "\n")

        except Exception as e:
            logger.error(f"Something went wrong: {e}")
            print(f"\nError: {e}")
            print("Please check your API key and try again.\n")
