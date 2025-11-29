from langchain.prompts import PromptTemplate
from prompts import (
    PROFILE_SUMMARY_CUSTOM_NO_JOB_PROMPT,
    PROFILE_SUMMARY_CUSTOM_WITH_JOB_PROMPT,
    RESUME_EXTRACTION_PROMPT,
    JOB_EXTRACTION_PROMPT,
    RESUME_TAILORING_PROMPT,
    RESUME_UPDATE_SKILLS_PROMPT,
    RESUME_UPDATE_ACHIEVEMENTS_PROMPT,
    SECTION_UPDATE_PROMPT,
    PROJECT_FALLBACK_PROMPT,
    SECTION_DETECTION_PROMPT,
    RESUME_UPDATE_PROJECTS_PROMPT,
    PROFILE_SUMMARY_WITH_JOB_PROMPT,
    PROFILE_SUMMARY_NO_JOB_PROMPT,
    ATS_LLM_ANALYSIS_PROMPT,
    RESUME_UPDATE_FULL_PROMPT,
)


class PromptManager:
    """
    Manager class for handling various prompt templates used in resume processing.
    Provides centralized access to all prompt templates with proper formatting.
    """

    def __init__(self):
        """
        Initialize all prompt templates for different resume operations.
        Creates PromptTemplate instances for each type of operation:
        - Resume and job data extraction
        - Profile summary generation
        - Resume section updates
        - ATS analysis
        - Section detection
        """
        self.resume_extraction_prompt = PromptTemplate(
            template=RESUME_EXTRACTION_PROMPT, input_variables=["text"]
        )
        self.job_extraction_prompt = PromptTemplate(
            template=JOB_EXTRACTION_PROMPT, input_variables=["text"]
        )
        self.resume_tailoring_prompt = PromptTemplate(
            template=RESUME_TAILORING_PROMPT,
            input_variables=["resume_data", "job_data"],
        )

        self.resume_update_skills_prompt = PromptTemplate(
            template=RESUME_UPDATE_SKILLS_PROMPT,
            input_variables=["instructions", "section_data"],
        )
        self.resume_update_achievements_prompt = PromptTemplate(
            template=RESUME_UPDATE_ACHIEVEMENTS_PROMPT,
            input_variables=["instructions", "section_data"],
        )
        self.section_update_prompt = PromptTemplate(
            template=SECTION_UPDATE_PROMPT,
            input_variables=["instructions", "section", "section_data"],
        )
        self.project_fallback_prompt = PromptTemplate(
            template=PROJECT_FALLBACK_PROMPT, input_variables=["instructions"]
        )
        self.section_detection_prompt = PromptTemplate(
            template=SECTION_DETECTION_PROMPT, input_variables=["user_instructions"]
        )
        self.resume_update_projects_prompt = PromptTemplate(
            template=RESUME_UPDATE_PROJECTS_PROMPT,
            input_variables=["instructions", "section_data"],
        )
        self.profile_summary_with_job_prompt = PromptTemplate(
            template=PROFILE_SUMMARY_WITH_JOB_PROMPT,
            input_variables=[
                "experience",
                "skills",
                "education",
                "job_title",
                "job_requirements",
                "job_responsibilities",
            ],
        )
        self.profile_summary_no_job_prompt = PromptTemplate(
            template=PROFILE_SUMMARY_NO_JOB_PROMPT,
            input_variables=["resume_data"],
        )
        self.ats_llm_analysis_prompt = PromptTemplate(
            template=ATS_LLM_ANALYSIS_PROMPT,
            input_variables=[
                "profile_summary",
                "skills",
                "experience",
                "education",
                "projects",
                "job_title",
                "job_requirements",
                "job_keywords",
            ],
        )
        self.resume_full_update_prompt = PromptTemplate(
            template=RESUME_UPDATE_FULL_PROMPT,
            input_variables=["instructions", "resume_data"],
        )
        self.profile_summary_custom_with_job_prompt = PromptTemplate(
            template=PROFILE_SUMMARY_CUSTOM_WITH_JOB_PROMPT,
            input_variables=[
                "experience",
                "skills",
                "education",
                "job_title",
                "job_requirements",
                "job_responsibilities",
                "custom_instruction",
            ],
        )

        self.profile_summary_custom_no_job_prompt = PromptTemplate(
            template=PROFILE_SUMMARY_CUSTOM_NO_JOB_PROMPT,
            input_variables=["resume_data", "custom_instruction"],
        )

    def get_ats_llm_analysis_prompt(
        self,
        profile_summary: str,
        skills: str,
        experience: str,
        education: str,
        projects: str,
        job_title: str,
        job_requirements: str,
        job_keywords: str,
    ) -> str:
        """
        Generate prompt for LLM-based ATS compatibility analysis.

        Args:
            profile_summary (str): Resume's professional summary
            skills (str): List of skills as string
            experience (str): Work experience details
            education (str): Educational background
            projects (str): Project details
            job_title (str): Target job title
            job_requirements (str): Job requirements
            job_keywords (str): Key terms from job description

        Returns:
            str: Formatted prompt for ATS analysis
        """
        return self.ats_llm_analysis_prompt.format(
            profile_summary=profile_summary,
            skills=skills,
            experience=experience,
            education=education,
            projects=projects,
            job_title=job_title,
            job_requirements=job_requirements,
            job_keywords=job_keywords,
        )

    def get_profile_summary_with_job_prompt(
        self,
        experience: str,
        skills: str,
        education: str,
        job_title: str,
        job_requirements: str,
        job_responsibilities: str,
    ) -> str:
        """
        Generate prompt for creating a profile summary tailored to a specific job.

        Args:
            experience (str): Work experience details
            skills (str): List of skills
            education (str): Educational background
            job_title (str): Target job title
            job_requirements (str): Job requirements
            job_responsibilities (str): Job responsibilities

        Returns:
            str: Formatted prompt for job-specific profile summary
        """
        return self.profile_summary_with_job_prompt.format(
            experience=experience,
            skills=skills,
            education=education,
            job_title=job_title,
            job_requirements=job_requirements,
            job_responsibilities=job_responsibilities,
        )

    def get_profile_summary_no_job_prompt(self, resume_data: str) -> str:
        """
        Generate prompt for creating a general profile summary without job context.

        Args:
            resume_data (str): Complete resume data as JSON string

        Returns:
            str: Formatted prompt for general profile summary
        """
        return self.profile_summary_no_job_prompt.format(resume_data=resume_data)

    def get_resume_extraction_prompt(self, text: str) -> str:
        """
        Generate prompt for extracting structured data from resume text.

        Args:
            text (str): Raw resume text content

        Returns:
            str: Formatted prompt for resume data extraction
        """
        return self.resume_extraction_prompt.format(text=text)

    def get_job_extraction_prompt(self, text: str) -> str:
        """
        Generate prompt for extracting structured data from job description.

        Args:
            text (str): Raw job description text

        Returns:
            str: Formatted prompt for job data extraction
        """
        return self.job_extraction_prompt.format(text=text)

    def get_resume_tailoring_prompt(self, resume_data: str, job_data: str) -> str:
        """
        Generate prompt for tailoring resume content to match job requirements.

        Args:
            resume_data (str): Current resume data as JSON string
            job_data (str): Job requirements data as JSON string

        Returns:
            str: Formatted prompt for resume tailoring
        """
        return self.resume_tailoring_prompt.format(
            resume_data=resume_data, job_data=job_data
        )

    def get_resume_update_prompt(
        self, section: str, instructions: str, section_data: str
    ) -> str:
        return self.resume_update_prompt.format(
            section=section, instructions=instructions, section_data=section_data
        )

    def get_resume_update_skills_prompt(
        self, instructions: str, section_data: str
    ) -> str:
        """
        Generate prompt for updating the skills section of a resume.

        Args:
            instructions (str): User instructions for updating skills
            section_data (str): Current skills data as JSON string

        Returns:
            str: Formatted prompt for skills section update
        """
        return self.resume_update_skills_prompt.format(
            instructions=instructions, section_data=section_data
        )

    def get_resume_update_achievements_prompt(
        self, instructions: str, section_data: str
    ) -> str:
        """
        Generate prompt for updating the achievements section of a resume.

        Args:
            instructions (str): User instructions for updating achievements
            section_data (str): Current achievements data as JSON string

        Returns:
            str: Formatted prompt for achievements section update
        """
        return self.resume_update_achievements_prompt.format(
            instructions=instructions, section_data=section_data
        )

    def get_section_update_prompt(
        self, instructions: str, section: str, section_data: str
    ) -> str:
        """
        Generate prompt for updating any specific section of a resume.

        Args:
            instructions (str): User instructions for the update
            section (str): Name of the section to update
            section_data (str): Current section data as JSON string

        Returns:
            str: Formatted prompt for section update
        """
        return self.section_update_prompt.format(
            instructions=instructions, section=section, section_data=section_data
        )

    def get_project_fallback_prompt(self, instructions: str) -> str:
        """
        Generate fallback prompt for project updates when primary method fails.

        Args:
            instructions (str): User instructions for project updates

        Returns:
            str: Formatted fallback prompt for project updates
        """
        return self.project_fallback_prompt.format(instructions=instructions)

    def get_section_detection_prompt(self, user_instructions: str) -> str:
        """
        Generate prompt for detecting which resume sections need updating.

        Args:
            user_instructions (str): Natural language update instructions

        Returns:
            str: Formatted prompt for section detection
        """
        return self.section_detection_prompt.format(user_instructions=user_instructions)

    def get_resume_update_projects_prompt(
        self, instructions: str, section_data: str
    ) -> str:
        """
        Generate prompt for updating the projects section of a resume.

        Args:
            instructions (str): User instructions for project updates
            section_data (str): Current projects data as JSON string

        Returns:
            str: Formatted prompt for projects section update
        """
        return self.resume_update_projects_prompt.format(
            instructions=instructions, section_data=section_data
        )

    def get_resume_full_update_prompt(
        self, refined_instruction: str, current_resume: str
    ) -> str:
        """
        Generate prompt for updating the entire resume.

        Args:
            refined_instruction (str): Processed update instructions
            current_resume (str): Complete current resume data as JSON string

        Returns:
            str: Formatted prompt for full resume update
        """
        return self.resume_full_update_prompt.format(
            instructions=refined_instruction,
            resume_data=current_resume,
        )

    def get_profile_summary_custom_with_job_prompt(
        self,
        experience: str,
        skills: str,
        education: str,
        job_title: str,
        job_requirements: str,
        job_responsibilities: str,
        custom_instruction: str,
    ) -> str:
        """
        Generate prompt for creating a custom profile summary with job context.

        Args:
            experience (str): Work experience details
            skills (str): List of skills
            education (str): Educational background
            job_title (str): Target job title
            job_requirements (str): Job requirements
            job_responsibilities (str): Job responsibilities
            custom_instruction (str): Special instructions for customization

        Returns:
            str: Formatted prompt for custom job-specific profile summary
        """
        return self.profile_summary_custom_with_job_prompt.format(
            experience=experience,
            skills=skills,
            education=education,
            job_title=job_title,
            job_requirements=job_requirements,
            job_responsibilities=job_responsibilities,
            custom_instruction=custom_instruction,
        )

    def get_profile_summary_custom_no_job_prompt(
        self, resume_data: str, custom_instruction: str
    ) -> str:
        """
        Generate prompt for creating a custom profile summary without job context.

        Args:
            resume_data (str): Complete resume data as JSON string
            custom_instruction (str): Special instructions for customization

        Returns:
            str: Formatted prompt for custom general profile summary
        """
        return self.profile_summary_custom_no_job_prompt.format(
            resume_data=resume_data, custom_instruction=custom_instruction
        )
