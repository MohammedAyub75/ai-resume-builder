import time
from typing import Optional
import torch
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    pipeline,
    BitsAndBytesConfig,
)
from config import settings
from responses import mock_llm_response
from tracing import tracer
from llama_index.llms.huggingface import HuggingFaceLLM
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class LLMService:
    """
    Service class for managing and interacting with a language model.
    Handles model initialization, inference, and resource management.
    Supports GPU acceleration and various quantization options.
    """

    def __init__(self):
        """
        Initialize the LLM service with configuration from settings.
        Sets up GPU usage, model paths, and initializes the model pipeline.
        Fallbacks to CPU if GPU is unavailable despite being requested.
        """
        self.use_gpu = settings.USE_GPU and torch.cuda.is_available()
        self.model_path = settings.MODEL_PATH
        self.model_cache_dir = settings.MODEL_CACHE_DIR
        self.pipeline = None
        self.use_mock = False
        self._initialize_model()

    def _initialize_model(self):
        """
        Initialize the language model, tokenizer, and generation pipeline.

        Features:
        - Configures GPU/CPU usage based on availability
        - Sets up model quantization (4-bit or 8-bit) for GPU optimization
        - Initializes tokenizer with proper padding
        - Configures model with appropriate data types and memory settings
        - Sets up text generation pipeline with default parameters
        - Handles caching for model and tokenizer

        Error Handling:
        - Falls back to mock responses if initialization fails
        - Logs detailed error information
        - Ensures proper resource cleanup on failure
        """
        try:
            if not torch.cuda.is_available() and self.use_gpu:
                logger.warning("GPU requested but not available. Using CPU.")
                self.use_gpu = False

            logger.info(f"Fetching model {self.model_path} from Hugging Face")
            # Ensure cache directory exists
            if self.model_cache_dir:
                import os

                os.makedirs(self.model_cache_dir, exist_ok=True)

            # Initialize tokenizer
            self.tokenizer = AutoTokenizer.from_pretrained(
                self.model_path, token=settings.HF_TOKEN, cache_dir=self.model_cache_dir
            )
            self.tokenizer.pad_token = self.tokenizer.eos_token
            logger.info("Tokenizer loaded successfully")

            # Set dtype based on device
            dtype = torch.bfloat16 if self.use_gpu else torch.float32

            # Configure quantization
            quantization_config = None
            if self.use_gpu and settings.QUANTIZATION == "4bit":
                quantization_config = BitsAndBytesConfig(
                    load_in_4bit=True,
                    bnb_4bit_quant_type="nf4",
                    bnb_4bit_compute_dtype=torch.bfloat16,
                    bnb_4bit_use_double_quant=True,
                )
                logger.info("Enabled 4-bit quantization for faster inference")
            elif self.use_gpu and settings.QUANTIZATION == "8bit":
                quantization_config = BitsAndBytesConfig(
                    load_in_8bit=True,
                    bnb_8bit_compute_dtype=torch.bfloat16,
                )
                logger.info("Enabled 8-bit quantization for improved accuracy")

            # Load model from Hugging Face
            model_kwargs = {
                "dtype": dtype,
                "low_cpu_mem_usage": True,
                "quantization_config": quantization_config,
                "device_map": "auto" if self.use_gpu else None,
                "token": settings.HF_TOKEN,
                "cache_dir": self.model_cache_dir,
            }

            self.model = AutoModelForCausalLM.from_pretrained(
                self.model_path, **model_kwargs
            )
            logger.info("Model loaded successfully")

            # Initialize pipeline
            self.pipeline = pipeline(
                "text-generation",
                model=self.model,
                tokenizer=self.tokenizer,
                max_new_tokens=settings.MAX_NEW_TOKENS,
                temperature=settings.TEMPERATURE,
                do_sample=True,
                top_p=settings.TOP_P,
                pad_token_id=self.tokenizer.eos_token_id,
                truncation=False,
            )
            logger.info("Pipeline initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize model: {str(e)}")
            self.use_mock = True
            self.pipeline = None

    def generate(self, prompt: str, max_new_tokens: Optional[int] = None) -> str:
        """
        Generate text response for a given prompt using the language model.

        Args:
            prompt (str): Input text prompt for generation
            max_new_tokens (Optional[int]): Maximum number of new tokens to generate.
                                          Uses settings.MAX_NEW_TOKENS if not specified.

        Returns:
            str: Generated text response

        Features:
            - Applies chat template formatting for instruct models
            - Manages GPU memory efficiently
            - Tracks token usage and processing time
            - Provides detailed tracing of model calls
            - Falls back to mock responses if model is unavailable

        Error Handling:
            - Returns error message if generation fails
            - Ensures GPU memory cleanup in all cases
            - Logs errors for debugging
        """
        if self.use_mock or self.pipeline is None:
            response = mock_llm_response(prompt)
            tracer.trace_llm_call(prompt, response, {"model": "mock"})
            return response

        try:
            # Use chat template for instruct models
            messages = [{"role": "user", "content": prompt}]
            formatted_prompt = self.tokenizer.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True
            )

            # Clear GPU cache
            if self.use_gpu:
                torch.cuda.empty_cache()

            actual_max_tokens = (
                max_new_tokens
                if max_new_tokens is not None
                else settings.MAX_NEW_TOKENS
            )

            start_time = time.time()
            formatted_prompt_len = len(self.tokenizer.encode(formatted_prompt))
            result = self.pipeline(
                formatted_prompt,
                max_new_tokens=formatted_prompt_len + actual_max_tokens,
                temperature=settings.TEMPERATURE,
                do_sample=True,
                top_p=settings.TOP_P,
                pad_token_id=self.tokenizer.eos_token_id,
                truncation=False,
            )
            full_response = result[0]["generated_text"]
            generated = full_response[
                len(formatted_prompt) :
            ].strip()  # Extract only new content

            input_tokens = len(self.tokenizer.encode(formatted_prompt))
            output_tokens = len(self.tokenizer.encode(generated)) if generated else 0
            processing_time = time.time() - start_time

            tracer.trace_llm_call(
                prompt,
                generated,
                {
                    "model": self.model_path,
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "total_tokens": input_tokens + output_tokens,
                    "processing_time": processing_time,
                    "use_gpu": self.use_gpu,
                    "max_new_tokens": actual_max_tokens,
                },
            )

            return generated
        except Exception as e:
            error_msg = f"Error: {str(e)}"
            logger.error(f"Generation error: {str(e)}")
            tracer.trace_llm_call(prompt, error_msg, {"error": True})
            return error_msg
        finally:
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

    def get_llamaindex_llm(self) -> HuggingFaceLLM:
        """
        Create and return a LlamaIndex-compatible wrapper for the language model.

        Returns:
            HuggingFaceLLM: LlamaIndex-compatible LLM wrapper

        Features:
            - Configures model for LlamaIndex integration
            - Sets appropriate context window size (8192 for Gemma-3-4b-it)
            - Uses consistent generation parameters from settings
            - Maintains GPU/CPU device mapping
            - Inherits temperature and sampling settings

        Use Cases:
            - Vector store operations
            - Document question-answering
            - Semantic search integration
        """
        return HuggingFaceLLM(
            model=self.model,
            tokenizer=self.tokenizer,
            context_window=8192,  # Gemma-3-4b-it context window
            max_new_tokens=settings.MAX_NEW_TOKENS_LLAMA,
            generate_kwargs={
                "temperature": settings.TEMPERATURE,
                "do_sample": True,
                "top_p": settings.TOP_P,
            },
            device_map="auto" if self.use_gpu else "cpu",
        )

    def unload_model(self):
        """
        Safely unload the model and free associated resources.

        Cleanup Operations:
            - Moves model to CPU if applicable
            - Deletes model instance
            - Removes tokenizer
            - Clears pipeline
            - Frees GPU memory cache
            - Ensures GPU synchronization

        Important:
            Should be called when the model is no longer needed to prevent
            memory leaks and ensure proper resource cleanup.
        """
        if self.model is not None:
            if hasattr(self.model, "cpu"):
                self.model.cpu()
            del self.model
            self.model = None

        if self.tokenizer is not None:
            del self.tokenizer
            self.tokenizer = None

        if self.pipeline is not None:
            del self.pipeline
            self.pipeline = None

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            torch.cuda.synchronize()

    def __del__(self):
        """
        Destructor method to ensure proper resource cleanup.
        Automatically calls unload_model when the instance is being destroyed.
        Critical for preventing memory leaks and ensuring GPU resource release.
        """
        self.unload_model()
