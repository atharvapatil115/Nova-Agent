import json
import os 
from app.agent.history import recent_history
from app.agent.tools.registry import ToolRegistry
from app.agent.prompts import SYSTEM_PROMPT
from app.agent.state import AgentState
from app.browser.definitions import (
    BROWSER_NAVIGATE_DEFINITION,
    BROWSER_OBSERVE_DEFINITION,
    BROWSER_CLICK_DEFINITION,
    BROWSER_TYPE_DEFINITION,
    BROWSER_PRESS_DEFINITION,
    BROWSER_SCROLL_DEFINITION,
    BROWSER_BACK_DEFINITION,
    BROWSER_FORWARD_DEFINITION,
    BROWSER_CLOSE_DEFINITION,
)

from app.browser.tools import (
    browser_navigate,
    browser_observe,
    browser_click,
    browser_type,
    browser_press,
    browser_scroll,
    browser_back,
    browser_forward,
    browser_close,
)
from app.system.definitions import (
    LIST_DIRECTORY_DEFINITION,
    READ_FILE_DEFINITION,
    WRITE_FILE_DEFINITION,
    CREATE_DIRECTORY_DEFINITION,
    DELETE_FILE_DEFINITION,
    SEARCH_FILES_DEFINITION,
    EXECUTE_COMMAND_DEFINITION,
)

from app.system.tools import (
    system_list_directory,
    system_read_file,
    system_write_file,
    system_create_directory,
    system_delete_file,
    system_search_files,
    system_execute_command,
)
from app.gmail.definitions import (
    READ_UNREAD_EMAILS_DEFINITION,
    COMPOSE_EMAIL_TOOL,
)

from app.gmail.tools import (
    read_unread_emails,
    compose_email,
)

from app.agent.tools.github.definitions import (
    CREATE_REPOSITORY_DEFINITION,
    LIST_REPOSITORIES_DEFINITION,
    GET_REPOSITORY_DEFINITION,
    PUBLISH_PROJECT_DEFINITION,
)

from app.agent.tools.github.tools import (
    github_create_repository,
    github_list_repositories,
    github_get_repository,
    github_publish_project,
)

from app.agent.tools.coding.definitions import (
    DEVELOP_PROJECT_DEFINITION,
)

from app.agent.tools.coding.tools import (
    develop_project,
)

from app.llm.protocol import LLMResponse, ToolResult
from app.llm.router import LLMRouter
from app.llm.providers.groq import GroqAdapter
from app.llm.providers.openrouter import OpenRouterAdapter
from app.llm.providers.antigravity import AntigravityAdapter


class MailAgent:

    

    def __init__(self):

        # -------------------------------------------------
        # TOOL REGISTRY
        # -------------------------------------------------

        self.tool_registry = ToolRegistry()

        # Gmail tools
        self.tool_registry.register(
            name="read_unread_emails",
            function=read_unread_emails,
            definition=READ_UNREAD_EMAILS_DEFINITION,
        )

        self.tool_registry.register(
            name="compose_email",
            function=compose_email,
            definition=COMPOSE_EMAIL_TOOL,
        )

        # GitHub tools
        self.tool_registry.register(
            name="github_create_repository",
            function=github_create_repository,
            definition=CREATE_REPOSITORY_DEFINITION,
        )

        self.tool_registry.register(
            name="github_list_repositories",
            function=github_list_repositories,
            definition=LIST_REPOSITORIES_DEFINITION,
        )

        self.tool_registry.register(
            name="github_get_repository",
            function=github_get_repository,
            definition=GET_REPOSITORY_DEFINITION,
        )

        # Coding agent
        self.tool_registry.register(
            name="develop_project",
            function=develop_project,
            definition=DEVELOP_PROJECT_DEFINITION,
        )
                # -------------------------------------------------
        # BROWSER TOOLS
        # -------------------------------------------------

        self.tool_registry.register(
            name="browser_navigate",
            function=browser_navigate,
            definition=BROWSER_NAVIGATE_DEFINITION,
        )

        self.tool_registry.register(
            name="browser_observe",
            function=browser_observe,
            definition=BROWSER_OBSERVE_DEFINITION,
        )

        self.tool_registry.register(
            name="browser_click",
            function=browser_click,
            definition=BROWSER_CLICK_DEFINITION,
        )

        self.tool_registry.register(
            name="browser_type",
            function=browser_type,
            definition=BROWSER_TYPE_DEFINITION,
        )

        self.tool_registry.register(
            name="browser_press",
            function=browser_press,
            definition=BROWSER_PRESS_DEFINITION,
        )

        self.tool_registry.register(
            name="browser_scroll",
            function=browser_scroll,
            definition=BROWSER_SCROLL_DEFINITION,
        )

        self.tool_registry.register(
            name="browser_back",
            function=browser_back,
            definition=BROWSER_BACK_DEFINITION,
        )

        self.tool_registry.register(
            name="browser_forward",
            function=browser_forward,
            definition=BROWSER_FORWARD_DEFINITION,
        )

        self.tool_registry.register(
            name="browser_close",
            function=browser_close,
            definition=BROWSER_CLOSE_DEFINITION,
        )
               # -------------------------------------------------
        # SYSTEM / TERMINAL TOOLS
        # -------------------------------------------------
        #
        # Terminal is Nova's primary interface to the VM.
        # Register it first so it is presented as the primary
        # system capability to the LLM.
        #

        self.tool_registry.register(
            name="system_execute_command",
            function=system_execute_command,
            definition=EXECUTE_COMMAND_DEFINITION,
        )

        self.tool_registry.register(
            name="system_list_directory",
            function=system_list_directory,
            definition=LIST_DIRECTORY_DEFINITION,
        )

        self.tool_registry.register(
            name="system_read_file",
            function=system_read_file,
            definition=READ_FILE_DEFINITION,
        )

        self.tool_registry.register(
            name="system_write_file",
            function=system_write_file,
            definition=WRITE_FILE_DEFINITION,
        )

        self.tool_registry.register(
            name="system_create_directory",
            function=system_create_directory,
            definition=CREATE_DIRECTORY_DEFINITION,
        )

        self.tool_registry.register(
            name="system_delete_file",
            function=system_delete_file,
            definition=DELETE_FILE_DEFINITION,
        )

        self.tool_registry.register(
            name="system_search_files",
            function=system_search_files,
            definition=SEARCH_FILES_DEFINITION,
        )

        # -------------------------------------------------
        # LLM ROUTER
        # -------------------------------------------------

        self.llm_router = LLMRouter(
            providers=[
                GroqAdapter(
                    api_key=os.getenv("GROQ_API_KEY"),
                    account_name="groq_1",
                ),

                GroqAdapter(
                    api_key=os.getenv("GROQ_FALLBACK_API_KEY"),
                    account_name="groq_2",
                ),

                GroqAdapter(
                    api_key=os.getenv("GROK_FALLBACK_API_KEY2"),
                    account_name="groq_3",
                ),

                OpenRouterAdapter(),

                AntigravityAdapter(),
            ]
        )

        # -------------------------------------------------
        # PERSISTENT AGENT STATE
        # -------------------------------------------------

        self.state = AgentState()

        # -------------------------------------------------
        # PERSISTENT AGENT STATE
        # -------------------------------------------------


        # Conversation history survives wake-word cycles.
        self.messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            }
        ]
       
    def _trim_messages(self):
        self.messages = recent_history(self.messages)

    async def start(
        self,
        user_input: str,
        on_tool_call=None,
    ):
        """
        Process one user request.

        Args:
            user_input:
                Transcribed user command.

            on_tool_call:
                Optional async callback executed immediately before
                a tool is executed.

                Used by the voice layer to play the prerecorded
                acknowledgement.

        Returns:
            Final natural-language response from Nova.
        """

        # -------------------------------------------------
        # UPDATE STATE
        # -------------------------------------------------

        self.state.user_input = user_input

        # Add user's message to persistent conversation.
        self.messages.append(
            {
                "role": "user",
                "content": user_input,
            }
        )

        # -------------------------------------------------
        # ADD PENDING TASK CONTEXT
        # -------------------------------------------------

        if self.state.pending_action:

            pending_context = {
                "pending_action": self.state.pending_action,
                "pending_data": self.state.pending_data,
            }

            self.messages.append(
                {
                    "role": "system",
                    "content": (
                        "IMPORTANT: The user is continuing a previously "
                        "started task.\n\n"
                        f"Pending task state:\n"
                        f"{json.dumps(pending_context, indent=2)}\n\n"
                        "Interpret the user's latest message as a "
                        "continuation of this task unless the user "
                        "clearly starts a new task."
                    ),
                }
            )

        # -------------------------------------------------
        # AGENT LOOP
        # -------------------------------------------------

        # -------------------------------------------------
        # PLAN / EXECUTE / RE-PLAN LOOP
        # -------------------------------------------------
        # Each LLM response can contain multiple tool calls. Nova executes
        # the whole batch before asking the LLM to reason again. A new LLM
        # cycle is only needed when the previous batch did not complete the
        # task or the tool results changed the situation.
        #
        # The cycle limit is a safety net, not the normal execution path.
        # -------------------------------------------------
        MAX_PLANNING_CYCLES = 20

        planning_cycle = 0

        while planning_cycle < MAX_PLANNING_CYCLES:
            planning_cycle += 1
            print(
                f"[Agent] Planning cycle "
                f"{planning_cycle}/{MAX_PLANNING_CYCLES}"
            )

            self._trim_messages()
            if len(self.messages) == 1:
                # The latest batch alone exceeded the history window.
                # Do not ask the model to plan again without its results.
                return (
                    "The tool results exceeded the conversation limit. "
                    "Some actions may have completed. Check them before retrying."
                )

            # Tell the LLM to plan the current batch of actions together.
            # This instruction is ephemeral and is removed after generation,
            # so it does not accumulate in persistent conversation history.
            planning_instruction = {
                "role": "system",
                "content": (
                    "For this planning cycle, decide all tools needed "
                    "for the current task state before executing them. "
                    "If multiple independent actions are required, issue "
                    "their tool calls together in this response. "
                    "Only use another planning cycle when tool results "
                    "show that the task is incomplete, failed, or requires "
                    "new information. Do not repeat a successful tool call."
                ),
            }
            self.messages.append(planning_instruction)

            response: LLMResponse = await self.llm_router.generate(
                messages=self.messages,
                tools=self.tool_registry.get_definitions(),
            )
            self.messages.pop()

            # -------------------------------------------------
            # NO TOOL CALL
            # -------------------------------------------------

            if not response.tool_calls:

                assistant_message = {
                    "role": "assistant",
                    "content": response.content,
                }

                self.messages.append(
                    assistant_message
                )

                return response.content

            # -------------------------------------------------
            # ASSISTANT TOOL CALL MESSAGE
            # -------------------------------------------------

            assistant_message = {
                "role": "assistant",
                "content": response.content,
                "tool_calls": [
                    {
                        "id": tool_call.id,
                        "type": "function",
                        "function": {
                            "name": tool_call.name,
                            "arguments": json.dumps(
                                tool_call.arguments
                            ),
                        },
                    }
                    for tool_call in response.tool_calls
                ],
            }

            self.messages.append(
                assistant_message
            )

            # -------------------------------------------------
            # EXECUTE TOOLS
            # -------------------------------------------------

            for tool_call in response.tool_calls:

                print(
                    f"[Agent] Calling tool: {tool_call.name}"
                )

                # -------------------------------------------------
                # TOOL CALLBACK
                # -------------------------------------------------
                #
                # The voice layer can use this callback to play
                # the prerecorded acknowledgement.
                #
                # This happens BEFORE the actual tool executes.
                # -------------------------------------------------

                if on_tool_call is not None:
                    await on_tool_call(tool_call)

                # -------------------------------------------------
                # EXECUTE TOOL
                # -------------------------------------------------

                tool_result: ToolResult = (
                    await self.tool_registry.execute(
                        tool_call_id=tool_call.id,
                        name=tool_call.name,
                        arguments=tool_call.arguments,
                    )
                )

                # -------------------------------------------------
                # STORE PENDING EMAIL INFORMATION
                # -------------------------------------------------

                if (
                    tool_call.name == "compose_email"
                    and tool_result.success
                ):

                    # Task is complete.
                    self.state.pending_action = None
                    self.state.pending_data = {}

                # -------------------------------------------------
                # TOOL RESULT
                # -------------------------------------------------

                tool_content = str(
                    tool_result.result
                    if tool_result.success
                    else tool_result.error
                )

                # Keep tool context bounded so long development sessions
                # don't continuously grow the LLM request.
                MAX_TOOL_RESULT_CHARS = 4000

                if len(tool_content) > MAX_TOOL_RESULT_CHARS:
                    tool_content = (
                        tool_content[:MAX_TOOL_RESULT_CHARS]
                        + "\n\n[Tool result truncated to protect context size.]"
                    )

                self.messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_result.tool_call_id,
                        "name": tool_result.tool_name,
                        "content": tool_content,
                    }
                )

        return (
            "I could not complete the task within the maximum planning "
            "cycles. The task may be partially completed."
        )
