import json
from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any, Union


class ContactInfo(BaseModel):
    phone: Optional[str] = None
    email: Optional[str] = None
    location: Optional[str] = None
    linkedin: Optional[str] = None


class Education(BaseModel):
    degree: str
    institution: str
    year: Union[str, int]  # Allow both string and integer
    gpa: Optional[Union[str, float]] = None  # Allow both string and float

    @validator("year", pre=True)
    def convert_year_to_string(cls, v):
        return str(v) if v is not None else ""

    @validator("gpa", pre=True)
    def convert_gpa_to_string(cls, v):
        return str(v) if v is not None else None


class Experience(BaseModel):
    title: str
    company: str
    duration: str
    location: Optional[str] = None
    description: str


class Project(BaseModel):
    name: str
    description: str
    technologies: Union[List[str], str]  # Allow both list and string

    @validator("technologies", pre=True)
    def convert_technologies_to_list(cls, v):
        if isinstance(v, list):
            return v
        elif isinstance(v, str):
            # Convert comma-separated string to list
            return [tech.strip() for tech in v.split(",")]
        return []


class ResumeData(BaseModel):
    name: Optional[str] = None
    contact: Optional[ContactInfo] = None
    profile_summary: Optional[str] = None
    education: Optional[List[Education]] = None
    experience: Optional[List[Experience]] = None
    skills: Optional[List[str]] = None
    achievements: Optional[List[str]] = None
    projects: Optional[List[Project]] = None

    def copy(self, deep: bool = False) -> "ResumeData":
        """Create a copy of the ResumeData object"""
        if deep:
            # Create a deep copy by serializing and deserializing
            return ResumeData.parse_obj(self.dict())
        else:
            # Create a shallow copy
            return ResumeData(
                name=self.name,
                contact=self.contact,
                education=self.education,
                experience=self.experience,
                skills=self.skills,
                achievements=self.achievements,
                projects=self.projects,
            )

    def to_json(self) -> str:
        """Convert the ResumeData to a JSON string for comparison"""
        return json.dumps(self.dict(), sort_keys=True)


class JobRequirements(BaseModel):
    title: str
    requirements: List[str]
    responsibilities: List[str]
    keywords: List[str]


class CVRequest(BaseModel):
    resume_input: str
    job_input: Optional[str] = None
    output_format: str = "json"


class ATSFeedback(BaseModel):
    score: float
    missing_keywords: List[str]
    suggested_improvements: List[str]
    keyword_matches: Dict[str, int]
    overall_feedback: str


class CVResponse(BaseModel):
    resume_data: ResumeData
    ats_feedback: Optional[ATSFeedback] = None
    job_description: Optional[str] = None
