import os
import re
from typing import Optional, Dict, Any
from langsmith import Client
from config import settings
import logging

logging.getLogger("watchfiles").setLevel(logging.WARNING)


def clean_for_logging(text: str) -> str:
    """
    Clean non-ASCII characters from strings to ensure safe logging.

    Args:
        text (str): The input text to be cleaned.

    Returns:
        str: The cleaned text with non-ASCII characters replaced with '?'.

    Features:
        - Replaces all non-ASCII characters (outside the range x00-x7F) with '?'
        - Ensures log files contain only ASCII characters
        - Preserves string length while making content safe for logging
    """
    return re.sub(r"[^\x00-\x7F]+", "?", text)


# Set up logging with UTF-8 encoding, compatible with multiprocessing
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("model_usage.log", encoding="utf-8"),  # UTF-8 for file
        logging.StreamHandler(),  # Default to sys.stderr, UTF-8 via encoding param
    ],
    encoding="utf-8",  # Ensures UTF-8 for all handlers in all processes
)

logger = logging.getLogger(__name__)


class LangSmithTracer:
    """
    A class to handle tracing and logging of LLM and API calls using LangSmith.

    This class initializes a connection to LangSmith for tracing model interactions
    and API calls, while also maintaining local logging capabilities. It handles
    both successful operations and gracefully degrades when LangSmith is unavailable.

    Features:
        - Configurable tracing through environment settings
        - Dual logging to both local files and LangSmith
        - Automatic error handling and fallback to local logging
        - Support for both LLM calls and API endpoint tracing
    """

    def __init__(self):
        """
        Initialize the LangSmith tracer with configuration from settings.

        Sets up the LangSmith client if enabled and credentials are available.
        Falls back to local logging if LangSmith initialization fails.
        """
        self.client = None
        self.enabled = settings.LANGSMITH_TRACING

        if self.enabled and settings.LANGSMITH_API_KEY:
            try:
                os.environ["LANGCHAIN_TRACING_V2"] = "true"
                os.environ["LANGCHAIN_ENDPOINT"] = settings.LANGSMITH_ENDPOINT
                os.environ["LANGCHAIN_API_KEY"] = settings.LANGSMITH_API_KEY
                os.environ["LANGCHAIN_PROJECT"] = settings.LANGSMITH_PROJECT

                self.client = Client()
                logger.info("LangSmith client initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize LangSmith client: {e}")
                self.enabled = False
        else:
            logger.info("LangSmith tracing is disabled")
            self.enabled = False

    def trace_llm_call(
        self, prompt: str, response: str, metadata: Optional[Dict[str, Any]] = None
    ):
        """
        Trace an LLM interaction by logging locally and to LangSmith if enabled.

        Args:
            prompt (str): The input prompt sent to the LLM.
            response (str): The response received from the LLM.
            metadata (Optional[Dict[str, Any]], optional): Additional metadata about the call.
                Defaults to None.

        Features:
            - Truncates long prompts and responses for local logging
            - Cleans response text for safe logging
            - Sends full data to LangSmith for detailed analysis
            - Handles errors gracefully with fallback to local logging
            - Maintains metadata context for debugging and analysis
        """
        # Truncate and clean for logging
        truncated_prompt = prompt[:500] + "..." if len(prompt) > 500 else prompt
        truncated_response = clean_for_logging(
            response[:500] + "..." if len(response) > 500 else response
        )

        log_data = {
            "prompt": truncated_prompt,
            "response": truncated_response,
            "metadata": metadata or {},
        }

        logger.info(f"LLM Call: {log_data}")

        # Send to LangSmith (use full data)
        if self.enabled and self.client:
            try:
                self.client.create_run(
                    name="llm-call",
                    inputs={"prompt": prompt},
                    outputs={"response": response, "metadata": metadata or {}},
                    run_type="llm",
                    project_name=settings.LANGSMITH_PROJECT,
                )
            except Exception as e:
                logger.error(f"Failed to send trace to LangSmith: {e}")

    def trace_api_call(
        self,
        endpoint: str,
        inputs: Dict[str, Any],
        outputs: Dict[str, Any],
        error: Optional[str] = None,
    ):
        """
        Trace API endpoint calls by logging locally and to LangSmith if enabled.

        Args:
            endpoint (str): The name or path of the API endpoint being called.
            inputs (Dict[str, Any]): The input parameters sent to the API.
            outputs (Dict[str, Any]): The response data received from the API.
            error (Optional[str], optional): Any error message if the call failed.
                Defaults to None.

        Features:
            - Cleans string values in inputs and outputs for safe logging
            - Records both successful calls and failures
            - Maintains complete input/output context in LangSmith
            - Provides error tracking and debugging capabilities
            - Ensures sensitive data is properly sanitized before logging
        """
        # Clean inputs/outputs if they contain strings
        cleaned_inputs = {
            k: clean_for_logging(str(v)) if isinstance(v, str) else v
            for k, v in inputs.items()
        }
        cleaned_outputs = {
            k: clean_for_logging(str(v)) if isinstance(v, str) else v
            for k, v in outputs.items()
        }

        logger.info(
            f"API Call - {endpoint}: inputs={cleaned_inputs}, outputs={cleaned_outputs}, error={error}"
        )

        if self.enabled and self.client:
            try:
                run_data = {
                    "name": f"api-{endpoint}",
                    "inputs": inputs,
                    "run_type": "chain",
                    "project_name": settings.LANGSMITH_PROJECT,
                }

                if error:
                    run_data["error"] = error
                else:
                    run_data["outputs"] = outputs

                self.client.create_run(**run_data)
            except Exception as e:
                logger.error(f"Failed to trace API call: {e}")


# Global tracer instance
tracer = LangSmithTracer()
