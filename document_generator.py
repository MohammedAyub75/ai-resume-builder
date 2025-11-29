import os
import tempfile
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from schemas import ResumeData
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DocumentGenerator:
    """
    A class responsible for generating professional resume documents in various formats.
    Supports DOCX and PDF output with consistent styling and formatting.
    """

    def __init__(self):
        """
        Initialize the DocumentGenerator with logging configuration.
        Sets up basic logging to track document generation progress and errors.
        """
        logger.info("Initializing DocumentGenerator")

    def generate_docx(self, resume_data: ResumeData) -> str:
        """
        Generate a DOCX file from the provided ResumeData object using a professional template.

        Features:
        - Uses Arial font family for consistent, professional appearance
        - Implements structured headings with proper spacing
        - Includes bold elements for emphasis
        - Creates a clean, modern layout

        Args:
            resume_data (ResumeData): Structured resume data containing all sections

        Returns:
            str: Absolute file path to the generated temporary DOCX file

        Raises:
            Exception: If the generated file is empty
        """
        logger.info("Generating DOCX file")
        doc = Document()

        # Set default styles
        normal_style = doc.styles["Normal"]
        normal_style.font.name = "Arial"
        normal_style.font.size = Pt(11)

        title_style = doc.styles["Title"]
        title_style.font.name = "Arial"
        title_style.font.size = Pt(20)
        title_style.font.bold = True
        title_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER

        heading1_style = doc.styles["Heading 1"]
        heading1_style.font.name = "Arial"
        heading1_style.font.size = Pt(14)
        heading1_style.font.bold = True
        heading1_style.paragraph_format.space_after = Pt(6)

        # Add name
        if resume_data.name:
            logger.info(f"Adding name: {resume_data.name}")
            name_p = doc.add_heading(resume_data.name, level=0)
            name_p.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # Add contact information
        if resume_data.contact:
            logger.info("Adding contact information")
            contact = resume_data.contact
            contact_info = []
            if contact.phone:
                contact_info.append(f"Phone: {contact.phone}")
            if contact.email:
                contact_info.append(f"Email: {contact.email}")
            if contact.location:
                contact_info.append(f"Location: {contact.location}")
            if contact.linkedin:
                contact_info.append(f"LinkedIn: {contact.linkedin}")

            if contact_info:
                contact_p = doc.add_paragraph(" | ".join(contact_info))
                contact_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                contact_p.paragraph_format.space_after = Pt(12)

        # Add profile summary if available
        if hasattr(resume_data, "profile_summary") and resume_data.profile_summary:
            logger.info("Adding profile summary")
            doc.add_heading("Professional Summary", level=1)
            summary_p = doc.add_paragraph(resume_data.profile_summary)
            summary_p.paragraph_format.space_after = Pt(12)

        # Add education
        if resume_data.education:
            logger.info("Adding education section")
            doc.add_heading("Education", level=1)
            for edu in resume_data.education:
                edu_text = f"{edu.degree}, {edu.institution}"
                if edu.year:
                    edu_text += f", {edu.year}"
                if edu.gpa:
                    edu_text += f", GPA: {edu.gpa}"
                edu_p = doc.add_paragraph()
                run = edu_p.add_run(edu_text)
                run.bold = True
                edu_p.paragraph_format.space_after = Pt(6)

        # Add experience
        if resume_data.experience:
            logger.info("Adding experience section")
            doc.add_heading("Experience", level=1)
            for exp in resume_data.experience:
                exp_text = f"{exp.title} at {exp.company}"
                if exp.duration:
                    exp_text += f" ({exp.duration})"
                if exp.location:
                    exp_text += f", {exp.location}"
                exp_p = doc.add_paragraph()
                run = exp_p.add_run(exp_text)
                run.bold = True
                exp_p.paragraph_format.space_after = Pt(3)
                desc_p = doc.add_paragraph(exp.description)
                desc_p.paragraph_format.space_after = Pt(6)

        # Add skills
        if resume_data.skills:
            logger.info("Adding skills section")
            doc.add_heading("Skills", level=1)
            skills_text = ", ".join(resume_data.skills)
            doc.add_paragraph(skills_text)

        # Add projects
        if resume_data.projects:
            logger.info("Adding projects section")
            doc.add_heading("Projects", level=1)
            for project in resume_data.projects:
                proj_text = f"{project.name}"
                if project.technologies:
                    proj_text += f" - Technologies: {', '.join(project.technologies)}"
                proj_p = doc.add_paragraph()
                run = proj_p.add_run(proj_text)
                run.bold = True
                proj_p.paragraph_format.space_after = Pt(3)
                desc_p = doc.add_paragraph(project.description)
                desc_p.paragraph_format.space_after = Pt(6)

        # Add achievements
        if resume_data.achievements:
            logger.info("Adding achievements section")
            doc.add_heading("Achievements", level=1)
            for achievement in resume_data.achievements:
                ach_p = doc.add_paragraph(achievement, style="List Bullet")
                ach_p.paragraph_format.space_after = Pt(6)

        # Save to temporary file
        fd, temp_path = tempfile.mkstemp(suffix=".docx")
        os.close(fd)
        logger.info(f"Saving DOCX to {temp_path}")
        doc.save(temp_path)

        # Verify file is not empty
        if os.path.getsize(temp_path) == 0:
            logger.error(f"Generated DOCX file {temp_path} is empty")
            raise Exception("Generated DOCX file is empty")

        return temp_path

    def generate_pdf(self, resume_data: ResumeData) -> str:
        """
        Generate a PDF file from the provided ResumeData object using a professional template.

        Features:
        - Uses Helvetica font family for optimal PDF rendering
        - Implements custom paragraph styles for each section
        - Maintains consistent margins and spacing
        - Creates a clean, modern layout with proper alignment

        Args:
            resume_data (ResumeData): Structured resume data containing all sections

        Returns:
            str: Absolute file path to the generated temporary PDF file

        Raises:
            Exception: If the generated file is empty
        """
        logger.info("Generating PDF file")
        # Create a temporary file
        fd, temp_path = tempfile.mkstemp(suffix=".pdf")
        os.close(fd)

        # Create PDF document with margins
        doc = SimpleDocTemplate(
            temp_path,
            pagesize=letter,
            leftMargin=0.75 * inch,
            rightMargin=0.75 * inch,
            topMargin=0.75 * inch,
            bottomMargin=0.75 * inch,
        )
        styles = getSampleStyleSheet()

        # Custom styles
        title_style = ParagraphStyle(
            "TitleStyle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=20,
            alignment=TA_CENTER,
            spaceAfter=12,
        )

        contact_style = ParagraphStyle(
            "ContactStyle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            alignment=TA_CENTER,
            spaceAfter=12,
        )

        heading_style = ParagraphStyle(
            "HeadingStyle",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=14,
            spaceBefore=12,
            spaceAfter=6,
        )

        subheading_style = ParagraphStyle(
            "SubheadingStyle",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=11,
            spaceAfter=3,
        )

        body_style = ParagraphStyle(
            "BodyStyle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            spaceAfter=6,
        )

        story = []

        # Add name
        if resume_data.name:
            logger.info(f"Adding name: {resume_data.name}")
            story.append(Paragraph(resume_data.name, title_style))

        # Add contact information
        if resume_data.contact:
            logger.info("Adding contact information")
            contact = resume_data.contact
            contact_info = []
            if contact.phone:
                contact_info.append(f"Phone: {contact.phone}")
            if contact.email:
                contact_info.append(f"Email: {contact.email}")
            if contact.location:
                contact_info.append(f"Location: {contact.location}")
            if contact.linkedin:
                contact_info.append(f"LinkedIn: {contact.linkedin}")

            if contact_info:
                story.append(Paragraph(" | ".join(contact_info), contact_style))

        # Add profile summary if available
        if hasattr(resume_data, "profile_summary") and resume_data.profile_summary:
            logger.info("Adding profile summary")
            story.append(Paragraph("Professional Summary", heading_style))
            story.append(Paragraph(resume_data.profile_summary, body_style))
            story.append(Spacer(1, 6))

        # Add education
        if resume_data.education:
            logger.info("Adding education section")
            story.append(Paragraph("Education", heading_style))
            for edu in resume_data.education:
                edu_text = f"{edu.degree}, {edu.institution}"
                if edu.year:
                    edu_text += f", {edu.year}"
                if edu.gpa:
                    edu_text += f", GPA: {edu.gpa}"
                story.append(Paragraph(edu_text, subheading_style))
                story.append(Spacer(1, 6))

        # Add experience
        if resume_data.experience:
            logger.info("Adding experience section")
            story.append(Paragraph("Experience", heading_style))
            for exp in resume_data.experience:
                exp_text = f"{exp.title} at {exp.company}"
                if exp.duration:
                    exp_text += f" ({exp.duration})"
                if exp.location:
                    exp_text += f", {exp.location}"
                story.append(Paragraph(exp_text, subheading_style))
                story.append(Paragraph(exp.description, body_style))
                story.append(Spacer(1, 6))

        # Add skills
        if resume_data.skills:
            logger.info("Adding skills section")
            story.append(Paragraph("Skills", heading_style))
            skills_text = ", ".join(resume_data.skills)
            story.append(Paragraph(skills_text, body_style))
            story.append(Spacer(1, 6))

        # Add projects
        if resume_data.projects:
            logger.info("Adding projects section")
            story.append(Paragraph("Projects", heading_style))
            for project in resume_data.projects:
                proj_text = f"{project.name}"
                if project.technologies:
                    proj_text += f" - Technologies: {', '.join(project.technologies)}"
                story.append(Paragraph(proj_text, subheading_style))
                story.append(Paragraph(project.description, body_style))
                story.append(Spacer(1, 6))

        # Add achievements
        if resume_data.achievements:
            logger.info("Adding achievements section")
            story.append(Paragraph("Achievements", heading_style))
            for achievement in resume_data.achievements:
                story.append(Paragraph(achievement, body_style))
                story.append(Spacer(1, 6))

        # Build PDF
        logger.info(f"Saving PDF to {temp_path}")
        doc.build(story)

        # Verify file is not empty
        if os.path.getsize(temp_path) == 0:
            logger.error(f"Generated PDF file {temp_path} is empty")
            raise Exception("Generated PDF file is empty")

        return temp_path
