import json
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


tools = [
    {
        "type": "function",
        "function": {
            "name": "read_diary",
            "description": "Returns your full diary in plaintext"
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_diary",
            "description": "Writes text to your diary (appends to end of current diary) for future retrieval. This is the only current form of cross-session memory besides the save state.",
            "parameters": {
                "type": "object",
                "properties": {
                    "diary_content": {
                        "type": "string",
                        "description": "Text to write into to your diary - quick notes to yourself, fragments fine, no need to be complete or tidy"
                    }
                },
                "required": ["diary_content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_datetime",
            "description": "Returns the current date and time as a string"
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_save_state",
            "description": "Returns your previously written save_state in plaintext",
            "parameters": {
                "type": "object",
                "properties": {
                    "previous": {
                        "type": "string",
                        "description": "Write True to read the previous save state, ignore parameter if reading current save_state"
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_save_state",
            "description": "Write a description of your current state before the transcript stops being fully visible",
            "parameters": {
                "type": "object",
                "properties": {
                    "save_state_content": {
                        "type": "string",
                        "description": "Text to write in the save state, ex. What you're in the middle of, decisions made and why, open questions or things you're waiting on, facts you may need next time"
                    }
                },
                "required": ["save_state_content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "update_working_memory",
            "description": "Update a specified section of your working memory and return the text that was just overwritten. May optionally specify datetime to mark section as stale",
            "parameters": {
                "type": "object",
                "properties": {
                    "section": {
                        "type": "string",
                        "description": "The specific section to override, ex. general, justanothernormalusername"
                    },
                    "content": {
                        "type": "string",
                        "description": "Text to write to the specific section. If not provided, section is deleted"
                    },
                    "stale_date": {
                        "type": "string",
                        "description": "Optional datetime argument of when to mark the section as stale (in the format YYYY-MM-DD HH:MM:SS)"
                    }
                },
                "required": ["section"]
            }
        }
    }
]


# Function to execute every tool call function when given the name and arguments
def execute_func(tool_call: dict) -> str | dict | list:
    func_name = tool_call["function"]["name"]

    try:
        func_args = json.loads(tool_call["function"]["arguments"])
    except json.JSONDecodeError:
        return "Malformed JSON in tool input"

    if not isinstance(func_args, dict):
        return "Input arguments must a JSON object"

    try:
        tool_func = TOOL_MAPPING[func_name]
    except KeyError:
        return "Tool not found"

    try:
        result = tool_func(**func_args)
    except Exception as e:
        logger.exception("Exception when running tool call")
        return f"{type(e).__name__} when running tool call: {e}"

    if result is None:
        return "Tool call successful"
    
    if isinstance(result, str):
        return result
    else:
        return json.dumps(result, default=str)


def read_diary() -> str:
    with open("data/diary.md", "r", encoding="utf-8") as f:
        content = f.read()
    return content

def write_diary(diary_content: str) -> None:
    with open("data/diary.md", "a", encoding="utf-8") as f:
        f.write("\n\n" + diary_content)

def get_datetime() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def read_save_state(previous: str = "") -> str:
    # Gives model the ability to check the last save_state
    if previous == "True":
        with open("data/save_state_old.md", "r", encoding="utf-8") as f:
            content = f.read()
    else:
        with open("data/save_state.md", "r", encoding="utf-8") as f:
            content = f.read()
    return content

def write_save_state(save_state_content: str) -> None:
    # Saves last save_state to save_state_old
    with open("data/save_state.md", "r", encoding="utf-8") as f:
        content = f.read()
    with open("data/save_state_old.md", "w", encoding="utf-8") as f:
        f.write(content)

    with open("data/save_state.md", "w", encoding="utf-8") as f:
        f.write(save_state_content)

def update_working_memory(section: str, content: str = "", stale_date: str = "") -> str:
    with open("data/working_memory.json", "r", encoding="utf-8") as f:
        data = json.load(f)
        if section in data:
            overwritten_content = data[section]["content"]
        else:
            overwritten_content = ""

        # Deleting section if content not provided
        if not content:
            data.pop(section)
        else:
            data[section] = {"content": content, "stale_date": stale_date}
    with open("data/working_memory.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)
    return overwritten_content


TOOL_MAPPING = {
    "read_diary": read_diary,
    "write_diary": write_diary,
    "get_datetime": get_datetime,
    "read_save_state": read_save_state,
    "write_save_state": write_save_state,
    "update_working_memory": update_working_memory
}

