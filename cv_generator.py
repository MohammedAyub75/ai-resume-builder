# Updated app/services/cv_generator.py

import json
import time
import os
import traceback
import torch
from typing import Any, Dict, Optional, Union

from profile_summary import ATSService, ProfileService
from prompt_manager import PromptManager
from llm_service import LLMService
from file_processor import FileProcessor
from schemas import ATSFeedback, ResumeData, JobRequirements
from langchain.text_splitter import RecursiveCharacterTextSplitter
from tracing import tracer
from helpers import merge_resume_data, extract_json_from_response
from config import settings
from llama_index.core import Settings, VectorStoreIndex, SimpleDirectoryReader, Document
from llama_index.embeddings.huggingface import HuggingFaceEmbedding


class CVGenerator:
    """
    Main class responsible for CV/resume generation, analysis, and optimization.
    Integrates LLM services, document processing, and specialized resume services.
    """

    def __init__(self, llm_service: Optional[LLMService] = None):
        """
        Initialize the CV Generator with required services and settings.
        Sets up LlamaIndex settings, file processing, and specialized services for ATS and profile management.

        Args:
            llm_service (Optional[LLMService]): Language model service instance for text generation
        """
        print("Entering CVGenerator.__init__")
        self.llm_service = llm_service or LLMService()
        # Set LlamaIndex global settings
        Settings.llm = self.llm_service.get_llamaindex_llm()
        Settings.embed_model = HuggingFaceEmbedding(
            model_name=settings.EMBEDDING_MODEL_NAME
        )  # Lightweight local embedding model; download via HF
        Settings.chunk_size = settings.CHUNK_SIZE_LLAMAINDEX  # From config
        Settings.chunk_overlap = settings.CHUNK_OVERLAP_LLAMAINDEX  # From config
        self.file_processor = FileProcessor()
        self.prompt_manager = PromptManager()
        self.ats_service = ATSService(self.llm_service)
        self.profile_service = ProfileService(self.llm_service)
        # Initialize text splitter
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE_TEXT_SPLITTER,
            chunk_overlap=settings.CHUNK_OVERLAP_TEXT_SPLITTER,
        )
        # Cache for processed documents
        self.document_cache = {}
        print("Exiting CVGenerator.__init__")

    def extract_resume_info(self, text: str) -> Optional[ResumeData]:
        """
        Extracts structured resume information from raw text using LlamaIndex and vector search.

        Args:
            text (str): Raw text content from a resume document

        Returns:
            Optional[ResumeData]: Structured resume data if extraction successful, None otherwise
        """
        print("Entering CVGenerator.extract_resume_info")
        start_time = time.time()

        # Create a Document from the text (LlamaIndex handles splitting internally)
        documents = [Document(text=text)]

        # Create index
        index = VectorStoreIndex.from_documents(documents)

        # Create query engine
        query_engine = index.as_query_engine()

        # Query for extraction using your existing prompt
        prompt = self.prompt_manager.get_resume_extraction_prompt(
            ""
        )  # Empty since full text is indexed
        response = query_engine.query(prompt)

        # Extract JSON from response (use your existing extract_json_from_response)
        data = extract_json_from_response(str(response), dict)
        if data:
            resume_data = ResumeData(**data)
            tracer.trace_llm_call(
                "Resume Extraction",
                "Extracted resume info",
                {"text_length": len(text), "processing_time": time.time() - start_time},
            )
            print("Exiting CVGenerator.extract_resume_info (success)")
            return resume_data

        print("Exiting CVGenerator.extract_resume_info (no data)")
        return None

    def extract_job_requirements(self, job_text: str) -> Optional[JobRequirements]:
        """
        Extracts structured job requirements from a job description using LlamaIndex.

        Args:
            job_text (str): Raw text content from a job description

        Returns:
            Optional[JobRequirements]: Structured job requirements if extraction successful, None otherwise
        """
        print("Entering CVGenerator.extract_job_requirements")
        start_time = time.time()

        # Create Document and index
        documents = [Document(text=job_text)]
        index = VectorStoreIndex.from_documents(documents)
        query_engine = index.as_query_engine()

        # Query with prompt
        prompt = self.prompt_manager.get_job_extraction_prompt("")
        response = query_engine.query(prompt)

        data = extract_json_from_response(str(response), dict)
        if data:
            job_data = JobRequirements(**data)
            tracer.trace_llm_call(
                "Job Extraction",
                "Extracted job requirements",
                {
                    "text_length": len(job_text),
                    "processing_time": time.time() - start_time,
                },
            )
            print("Exiting CVGenerator.extract_job_requirements (success)")
            return job_data

        print("Exiting CVGenerator.extract_job_requirements (no data)")
        return None

    def tailor_resume(
        self, resume_data: ResumeData, job_data: JobRequirements
    ) -> ResumeData:
        """
        Customizes a resume to better match specific job requirements using LlamaIndex vector search.

        Args:
            resume_data (ResumeData): Original structured resume data
            job_data (JobRequirements): Structured job requirements to tailor resume against

        Returns:
            ResumeData: Tailored resume data optimized for the job requirements
        """
        print("Entering CVGenerator.tailor_resume")
        # Combine into documents
        documents = [
            Document(text=resume_data.json(), metadata={"type": "resume"}),
            Document(text=job_data.json(), metadata={"type": "job"}),
        ]
        index = VectorStoreIndex.from_documents(documents)
        query_engine = index.as_query_engine()

        prompt = self.prompt_manager.get_resume_tailoring_prompt(
            resume_data="", job_data=""
        )  # Query will use indexed context
        response = query_engine.query(prompt)

        data = extract_json_from_response(str(response), dict)
        if data:
            print("Exiting CVGenerator.tailor_resume (success)")
            return ResumeData(**data)
        print("Exiting CVGenerator.tailor_resume (no change)")
        return resume_data

    # In cv_generator.py

    def process_inputs(
        self,
        resume_input: Union[str, Dict],
        job_input: Optional[Union[str, Dict]] = None,
    ) -> tuple[ResumeData, Optional[JobRequirements]]:
        """
        Process resume and job inputs in various formats (file paths, URLs, dictionaries, or raw text).
        Extracts and structures the data, then tailors the resume if job data is provided.

        Args:
            resume_input (Union[str, Dict]): Resume content as file path, raw text, or structured dict
            job_input (Optional[Union[str, Dict]]): Job description as URL, raw text, or structured dict

        Returns:
            tuple[ResumeData, Optional[JobRequirements]]: Processed and structured resume and job data

        Raises:
            ValueError: If resume information cannot be extracted
        """
        print("Entering CVGenerator.process_inputs")
        if isinstance(resume_input, dict):
            resume_data = ResumeData(**resume_input)
        elif os.path.exists(resume_input):
            resume_text = self.file_processor.extract_text_from_file(resume_input)
            resume_data = self.extract_resume_info(resume_text)
        else:
            resume_data = self.extract_resume_info(resume_input)

        if not resume_data:
            print("Exiting CVGenerator.process_inputs (failed to extract resume)")
            raise ValueError("Failed to extract resume information")

        job_data = None  # Initialize
        if job_input:
            if isinstance(job_input, dict):
                job_data = JobRequirements(**job_input)
            elif job_input.startswith(("http://", "https://")):
                job_text = self.file_processor.extract_text_from_url(job_input)
                job_data = self.extract_job_requirements(job_text)
            else:
                job_data = self.extract_job_requirements(
                    job_input
                )  # Only one call here

            if job_data:
                resume_data = self.tailor_resume(resume_data, job_data)

        print("Exiting CVGenerator.process_inputs")
        return resume_data, job_data  # Return both

    def update_resume(
        self,
        resume_data: ResumeData,
        instructions: str,
        job_data: Optional[JobRequirements] = None,
    ) -> ResumeData:
        """
        Updates the resume content based on given instructions and optionally job requirements.
        Supports targeted section updates and full resume updates.

        Args:
            resume_data (ResumeData): Current resume data to be updated
            instructions (str): Natural language instructions for updates
            job_data (Optional[JobRequirements]): Job requirements to consider during update

        Returns:
            ResumeData: Updated resume data
        """
        print("Entering CVGenerator.update_resume")
        try:
            print(f"Updating resume with instructions: {instructions}")
            # Detect sections and refine instructions using LLM
            from helpers import detect_and_refine_instructions

            section_instructions = detect_and_refine_instructions(
                self.llm_service, instructions
            )

            print(f"Detected section instructions: {section_instructions}")

            updated_resume = resume_data

            # First, process all non-profile_summary sections
            profile_summary_detected = False
            for section_instruction in section_instructions:
                target_section = section_instruction["section"]
                refined_instruction = section_instruction["instruction"]

                if target_section == "profile_summary":
                    profile_summary_detected = True
                    continue  # Skip for now, handle last

                print(
                    f"Processing section: {target_section} with instruction: {refined_instruction}"
                )

                if target_section == "full":
                    formatted_prompt = (
                        self.prompt_manager.get_resume_full_update_prompt(
                            refined_instruction=refined_instruction,
                            current_resume=json.dumps(updated_resume.dict(), indent=2),
                        )
                    )
                    response = self.llm_service.generate(
                        formatted_prompt, max_new_tokens=settings.MAX_NEW_TOKENS_FULL_CV
                    )
                    updated_data = extract_json_from_response(response, Dict)
                    if updated_data:
                        updated_resume = ResumeData(**updated_data)
                else:
                    from helpers import update_section, update_with_fallback

                    updated_resume = update_section(
                        self.llm_service,
                        updated_resume,
                        refined_instruction,
                        target_section,
                    )
                    if updated_resume == resume_data and target_section == "projects":
                        updated_resume = update_with_fallback(
                            self.llm_service,
                            updated_resume,
                            refined_instruction,
                            target_section,
                        )

            # Now, if profile_summary was detected, regenerate last using updated_resume
            if profile_summary_detected:
                refined_instruction = next(
                    (
                        si["instruction"]
                        for si in section_instructions
                        if si["section"] == "profile_summary"
                    ),
                    "Update profile summary with recent changes",
                )
                print(
                    f"Regenerating profile summary with instruction: {refined_instruction}"
                )
                new_summary = self.generate_profile_summary(
                    updated_resume, job_data, custom_instruction=refined_instruction
                )
                updated_resume.profile_summary = new_summary

            if torch.cuda.is_available():
                torch.cuda.empty_cache()

            print("Exiting CVGenerator.update_resume (success)")
            return updated_resume

        except Exception as e:
            print(f"Error updating resume: {e}")
            traceback.print_exc()
            print("Exiting CVGenerator.update_resume (error)")
            return resume_data

    def generate_profile_summary(
        self,
        resume_data: ResumeData,
        job_data: JobRequirements = None,
        custom_instruction: str = "",
    ) -> str:
        """
        Generates a professional profile summary based on resume data and optional job requirements.
        Uses profile service to create a tailored summary that highlights key qualifications.

        Args:
            resume_data (ResumeData): Resume data to base the summary on
            job_data (Optional[JobRequirements]): Job requirements to tailor summary for
            custom_instruction (str): Additional instructions for summary generation

        Returns:
            str: Generated profile summary
        """
        print("Entering CVGenerator.generate_profile_summary")
        result = self.profile_service.generate_profile_summary(
            resume_data, job_data, custom_instruction
        )
        print("Exiting CVGenerator.generate_profile_summary")
        return result

    def analyze_ats_compatibility(
        self, resume_data: ResumeData, job_data: JobRequirements
    ) -> ATSFeedback:
        """
        Analyzes a resume's compatibility with ATS (Applicant Tracking Systems).
        Uses ATS service to evaluate resume against job requirements.

        Args:
            resume_data (ResumeData): Resume data to analyze
            job_data (JobRequirements): Job requirements to compare against

        Returns:
            ATSFeedback: Analysis results and recommendations
        """
        print("Entering CVGenerator.analyze_ats_compatibility")
        result = self.ats_service.analyze_ats_compatibility(resume_data, job_data)
        print("Exiting CVGenerator.analyze_ats_compatibility")
        return result

    def enhance_with_profile_and_ats(
        self,
        resume_data: ResumeData,
        job_data: JobRequirements = None,
        disable_summary_gen: bool = False,
    ) -> Dict[str, Any]:
        """
        Enhances resume with profile summary and ATS compatibility analysis.
        Optionally skips profile summary generation based on flag.

        Args:
            resume_data (ResumeData): Resume data to enhance
            job_data (Optional[JobRequirements]): Job requirements for ATS analysis
            disable_summary_gen (bool): Flag to skip profile summary generation

        Returns:
            Dict[str, Any]: Enhanced resume data with ATS feedback
        """
        print("Entering CVGenerator.enhance_with_profile_and_ats")
        enhanced_data = {
            "resume_data": resume_data,
            "ats_feedback": None,
        }
        # Generate or use existing profile summary based on flag
        if not disable_summary_gen:
            profile_summary = self.generate_profile_summary(resume_data, job_data)
            if profile_summary:
                resume_data.profile_summary = profile_summary
        else:
            # Use existing profile summary if provided and flag is set
            if not resume_data.profile_summary:
                profile_summary = self.generate_profile_summary(resume_data, job_data)
                resume_data.profile_summary = profile_summary

        # Generate ATS feedback first, on the original resume_data
        if job_data:
            enhanced_data["ats_feedback"] = self.analyze_ats_compatibility(
                resume_data, job_data
            )
        print("Exiting CVGenerator.enhance_with_profile_and_ats")
        return enhanced_data

    def cleanup(self):
        """
        Cleans up resources by unloading the language model and clearing CUDA cache.
        Should be called when the CVGenerator instance is no longer needed.
        """
        print("Entering CVGenerator.cleanup")
        if hasattr(self, "llm_service") and self.llm_service:
            self.llm_service.unload_model()

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        print("Exiting CVGenerator.cleanup")

    def __del__(self):
        """
        Destructor method that ensures cleanup is called when the instance is destroyed.
        This helps prevent memory leaks and ensures proper resource management.
        """
        print("Entering CVGenerator.__del__")
        self.cleanup()
        print("Exiting CVGenerator.__del__")
