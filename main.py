# Modified main.py with the new endpoint
import json
import os
import time
import torch
import uvicorn
from contextlib import asynccontextmanager
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic_core import ValidationError
from schemas import (
    CVResponse,
    CVRequest,
    ResumeData,
)
from llm_service import LLMService
from tracing import tracer
from file_processor import FileProcessor
from document_generator import DocumentGenerator
from config import settings
from cv_generator import CVGenerator
from gpu import get_gpu_info, optimize_gpu_memory

# Global CVServiceManager instance
global_cv_service_manager = None


class CVServiceManager:
    """
    Manages the lifecycle of CV generation services and resources.
    Handles initialization and cleanup of LLM and CV generator instances.
    """

    def __init__(self):
        """
        Initialize the service manager with null services.
        Services are properly initialized in the initialize() method.
        """
        self.llm_service = None
        self.cv_generator = None

    def initialize(self):
        """
        Initialize LLM service and CV generator components.
        Creates new instances of required services in the correct order.

        Returns:
            CVGenerator: Initialized CV generator instance
        """
        self.llm_service = LLMService()
        self.cv_generator = CVGenerator(self.llm_service)
        return self.cv_generator

    def cleanup(self):
        """
        Clean up all resources and free memory.
        Should be called when shutting down the service.
        Ensures proper cleanup of both CV generator and LLM service.
        """
        if self.cv_generator:
            self.cv_generator.cleanup()
        if self.llm_service:
            self.llm_service.unload_model()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage the lifecycle of the FastAPI application and its services.
    Handles initialization and cleanup of global resources.

    Args:
        app (FastAPI): FastAPI application instance

    Features:
        - System capability checking
        - Global service initialization
        - Resource cleanup on shutdown
        - GPU memory optimization

    Context Manager:
        Ensures proper cleanup even if application crashes
    """
    global global_cv_service_manager
    print("🔍 Checking system capabilities...")
    get_gpu_info()

    # Initialize global CVServiceManager
    global_cv_service_manager = CVServiceManager()
    global_cv_service_manager.initialize()

    try:
        yield
    finally:
        # Cleanup on shutdown
        global_cv_service_manager.cleanup()
        optimize_gpu_memory()


app = FastAPI(title="CV Generator API", debug=settings.DEBUG, lifespan=lifespan)

file_processor = FileProcessor()
document_generator = DocumentGenerator()


@app.post("/upload-generate-cv-enhanced")
async def upload_generate_cv_enhanced(
    resume_file: UploadFile = File(...),
    job_file: UploadFile = File(None),
    output_format: str = Form("docx"),
):
    """
    Generate enhanced CV from uploaded resume and optional job description files.

    Args:
        resume_file (UploadFile): Resume file in PDF or DOCX format
        job_file (UploadFile, optional): Job description file in PDF or DOCX format
        output_format (str): Desired output format ('docx' or 'pdf')

    Returns:
        CVResponse: Enhanced resume data with ATS feedback

    Raises:
        HTTPException: For invalid file types or processing errors

    Features:
        - Supports both PDF and DOCX input formats
        - Optional job description processing
        - ATS compatibility analysis
        - Profile summary generation
    """
    # Validate file types
    if resume_file.content_type not in [
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ]:
        raise HTTPException(status_code=400, detail="Resume file must be PDF or DOCX")

    if job_file and job_file.content_type not in [
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ]:
        raise HTTPException(
            status_code=400, detail="Job description file must be PDF or DOCX"
        )

    if output_format not in ["docx", "pdf"]:
        raise HTTPException(status_code=400, detail="Output format must be docx or pdf")

    try:
        resume_text = file_processor.extract_text_from_upload(resume_file)
        job_text = None
        if job_file:
            job_text = file_processor.extract_text_from_upload(job_file)

        # Updated: Get both resume_data and job_data from process_inputs
        resume_data, job_data = global_cv_service_manager.cv_generator.process_inputs(
            resume_input=resume_text, job_input=job_text
        )
        if not resume_data:
            raise HTTPException(status_code=500, detail="Failed to generate CV")

        # Removed redundant job_data extraction - it's now from process_inputs

        enhanced_result = (
            global_cv_service_manager.cv_generator.enhance_with_profile_and_ats(
                resume_data, job_data
            )
        )
        # Include job description in the response
        print(f"Job text: {job_text}")
        enhanced_result["job_description"] = job_text
        return CVResponse(**enhanced_result)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/generate-cv-enhanced", response_model=CVResponse)
async def generate_cv_enhanced(request: CVRequest):
    """
    Generate enhanced CV from JSON request containing resume and job description text.

    Args:
        request (CVRequest): Request object containing resume_input and optional job_input

    Returns:
        CVResponse: Enhanced resume data with ATS feedback

    Raises:
        HTTPException: For processing errors or invalid input

    Features:
        - Processes raw text input
        - Generates structured resume data
        - Performs ATS analysis if job description provided
        - Tracks processing time and API usage
    """
    try:
        start_time = time.time()
        # Updated: Get both resume_data and job_data from process_inputs
        resume_data, job_data = global_cv_service_manager.cv_generator.process_inputs(
            resume_input=request.resume_input, job_input=request.job_input
        )
        if not resume_data:
            raise HTTPException(status_code=500, detail="Failed to generate CV")

        # Removed redundant job_data extraction - it's now from process_inputs

        enhanced_result = (
            global_cv_service_manager.cv_generator.enhance_with_profile_and_ats(
                resume_data, job_data
            )
        )
        # Include job description in the response
        enhanced_result["job_description"] = request.job_input
        processing_time = time.time() - start_time
        tracer.trace_api_call(
            "generate-cv-enhanced",
            {
                "resume_input_length": len(request.resume_input),
                "has_job_input": bool(request.job_input),
            },
            {"success": True, "processing_time": processing_time},
            None,
        )
        return CVResponse(**enhanced_result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/update-resume-enhanced", response_model=CVResponse)
async def update_resume_enhanced(
    current_resume: str = Form(...),
    instructions: str = Form(...),
    job_description: str = Form(None),
):
    """
    Update existing resume based on instructions and optional job description.

    Args:
        current_resume (str): JSON string of current resume data
        instructions (str): Natural language update instructions
        job_description (str, optional): Job description for ATS optimization

    Returns:
        CVResponse: Updated resume data with optional ATS feedback

    Raises:
        HTTPException: For invalid JSON, validation errors, or processing failures

    Features:
        - Natural language instruction processing
        - Targeted resume updates
        - Optional ATS re-analysis
        - Processing time tracking
        - Error tracing
    """
    try:
        resume_dict = json.loads(current_resume)
        resume_data = ResumeData(**resume_dict)
        start_time = time.time()
        job_data = None
        if job_description:
            job_data = global_cv_service_manager.cv_generator.extract_job_requirements(
                job_description
            )
        updated_resume = global_cv_service_manager.cv_generator.update_resume(
            resume_data, instructions, job_data=job_data  # Pass job_data
        )
        enhanced_result = {"resume_data": updated_resume}
        if job_data:
            enhanced_result = (
                global_cv_service_manager.cv_generator.enhance_with_profile_and_ats(
                    updated_resume, job_data, disable_summary_gen=True
                )
            )
        processing_time = time.time() - start_time
        tracer.trace_api_call(
            "update-resume-enhanced",
            {
                "instructions_length": len(instructions),
                "has_job_description": bool(job_description),
            },
            {"success": True, "processing_time": processing_time},
            None,
        )
        return CVResponse(**enhanced_result)
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=400, detail=f"Invalid JSON format: {str(e)}")
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=f"Invalid resume data: {str(e)}")
    except Exception as e:
        tracer.trace_api_call(
            "update-resume-enhanced",
            {"instructions_length": len(instructions)},
            {"success": False},
            str(e),
        )
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/download-resume")
async def download_resume(
    resume_data_str: str = Form(...),
    output_format: str = Form("docx"),
):
    """
    Generate and download a formatted resume document.

    Args:
        resume_data_str (str): JSON string containing resume data
        output_format (str): Desired output format ('docx' or 'pdf')

    Returns:
        FileResponse: Generated resume document for download

    Raises:
        HTTPException: For invalid JSON, empty resume data, or generation errors

    Features:
        - Supports DOCX and PDF output formats
        - Content validation
        - Professional formatting
        - Custom filename generation
        - File existence and size verification
    """
    if output_format not in ["docx", "pdf"]:
        raise HTTPException(status_code=400, detail="Output format must be docx or pdf")

    try:
        # Parse and validate input JSON
        resume_dict = json.loads(resume_data_str)
        resume_data = ResumeData(**resume_dict.get("resume_data", {}))

        # Log the parsed resume data for debugging
        print(f"Parsed resume_data: {resume_data.dict()}")

        # Validate that resume_data has at least some content
        if not any(
            [
                resume_data.name,
                resume_data.contact,
                resume_data.education,
                resume_data.experience,
                resume_data.skills,
                resume_data.projects,
                resume_data.achievements,
                getattr(resume_data, "profile_summary", None),
            ]
        ):
            raise HTTPException(status_code=400, detail="Resume data is empty")

        # Generate the document
        if output_format == "docx":
            output_path = document_generator.generate_docx(resume_data)
            media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        else:
            output_path = document_generator.generate_pdf(resume_data)
            media_type = "application/pdf"

        # Verify the file exists and is not empty
        if not os.path.exists(output_path) or os.path.getsize(output_path) == 0:
            print(f"Generated file {output_path} is empty or does not exist")
            raise HTTPException(status_code=500, detail="Generated file is empty")

        print(
            f"Generated file: {output_path}, size: {os.path.getsize(output_path)} bytes"
        )

        return FileResponse(
            output_path,
            media_type=media_type,
            filename=f"resume_{resume_data.name.replace(' ', '_')}.{output_format}",
        )

    except json.JSONDecodeError as e:
        print(f"Invalid JSON format: {str(e)}")
        raise HTTPException(status_code=400, detail=f"Invalid JSON format: {str(e)}")
    except ValidationError as e:
        print(f"Invalid resume data: {str(e)}")
        raise HTTPException(status_code=400, detail=f"Invalid resume data: {str(e)}")
    except Exception as e:
        print(f"Error generating resume: {str(e)}")
        raise HTTPException(
            status_code=500, detail=f"Error generating resume: {str(e)}"
        )


@app.get("/health")
async def health_check():
    """
    Check API service health and GPU availability.

    Returns:
        dict: Health status information including:
            - status: Current service status
            - gpu_available: Whether GPU acceleration is available

    Use Cases:
        - Service monitoring
        - Load balancer health checks
        - GPU availability verification
    """
    return {"status": "healthy", "gpu_available": torch.cuda.is_available()}


if __name__ == "__main__":
    app_dir = os.path.abspath(os.path.dirname(__file__))
    uvicorn.run(
        "main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG,
        reload_dirs=[app_dir],
        reload_excludes=["*.log"],
        workers=1,
    )
