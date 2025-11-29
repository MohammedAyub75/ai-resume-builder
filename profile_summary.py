# Create app/services/profile_service.py
import json
from typing import Dict, Any, List
from schemas import ResumeData, JobRequirements, ATSFeedback
from llm_service import LLMService
from prompt_manager import PromptManager
from config import settings


class ProfileService:
    """
    Service for generating and managing professional profile summaries.
    Utilizes LLM for creating tailored professional summaries with job context.
    """

    def __init__(self, llm_service: LLMService):
        """
        Initialize the Profile Service with LLM capabilities.

        Args:
            llm_service (LLMService): Language model service for text generation
        """
        print("Entering ProfileService.__init__")
        self.llm_service = llm_service
        self.prompt_manager = PromptManager()
        print("Exiting ProfileService.__init__")

    def clean_text(self, text: str) -> str:
        """
        Clean and format generated profile text for consistency and readability.

        Args:
            text (str): Raw generated text to clean

        Returns:
            str: Cleaned and formatted text, or fallback text if cleaning fails

        Features:
            - Removes non-ASCII characters
            - Filters out trailing gibberish
            - Ensures proper sentence endings
            - Provides fallback for empty results
            - Maintains meaningful content only
        """
        print("Entering ProfileService.clean_text")
        try:
            # Remove non-ASCII characters (keep only standard English characters, spaces, and punctuation)
            cleaned_text = re.sub(r"[^\x00-\x7F]+", "", text)

            # Remove any trailing gibberish (e.g., repeated words or nonsensical patterns)
            # Split by common sentence-ending punctuation and take valid content
            sentences = re.split(r"(?<=[.!?])\s+", cleaned_text.strip())
            # Keep only sentences that seem meaningful (e.g., longer than 5 characters)
            valid_sentences = [s for s in sentences if len(s.strip()) > 5]
            cleaned_text = " ".join(valid_sentences).strip()

            # Ensure the text ends with a proper sentence (remove partial sentences)
            if cleaned_text and not cleaned_text.endswith((".", "!", "?")):
                last_period = cleaned_text.rfind(".")
                last_exclamation = cleaned_text.rfind("!")
                last_question = cleaned_text.rfind("?")
                last_punctuation = max(last_period, last_exclamation, last_question)
                if last_punctuation > 0:
                    cleaned_text = cleaned_text[: last_punctuation + 1]

            # Return cleaned text or fallback if empty
            result = (
                cleaned_text
                or "Experienced professional with strong skills and achievements."
            )
            print("Exiting ProfileService.clean_text (success)")
            return result
        except Exception as e:
            print(f"Error cleaning text: {e}")
            print("Exiting ProfileService.clean_text (error)")
            return "Experienced professional with strong skills and achievements."

    def generate_profile_summary(
        self,
        resume_data: ResumeData,
        job_data: JobRequirements = None,
        custom_instruction: str = "",
    ) -> str:
        """
        Generate a tailored professional profile summary using LLM.

        Args:
            resume_data (ResumeData): Structured resume information
            job_data (JobRequirements, optional): Target job requirements for tailoring
            custom_instruction (str, optional): Special instructions for customization

        Returns:
            str: Generated profile summary text

        Features:
            - Adapts to presence/absence of job data
            - Supports custom generation instructions
            - Uses different prompt templates based on context
            - Handles missing resume sections gracefully
            - Includes error handling with fallback text
        """
        print("Entering ProfileService.generate_profile_summary")
        try:
            experience_str = (
                [exp.title for exp in resume_data.experience]
                if resume_data.experience
                else "No experience"
            )
            skills_str = (
                resume_data.skills if resume_data.skills else "No skills listed"
            )
            education_str = (
                [edu.degree for edu in resume_data.education]
                if resume_data.education
                else "No education listed"
            )

            if job_data:
                if custom_instruction:
                    prompt = (
                        self.prompt_manager.get_profile_summary_custom_with_job_prompt(
                            experience=experience_str,
                            skills=skills_str,
                            education=education_str,
                            job_title=job_data.title,
                            job_requirements=job_data.requirements,
                            job_responsibilities=job_data.responsibilities,
                            custom_instruction=custom_instruction,
                        )
                    )
                else:
                    prompt = self.prompt_manager.get_profile_summary_with_job_prompt(
                        experience=experience_str,
                        skills=skills_str,
                        education=education_str,
                        job_title=job_data.title,
                        job_requirements=job_data.requirements,
                        job_responsibilities=job_data.responsibilities,
                    )
            else:
                resume_data_str = json.dumps(resume_data.dict(), indent=2)
                if custom_instruction:
                    prompt = (
                        self.prompt_manager.get_profile_summary_custom_no_job_prompt(
                            resume_data=resume_data_str,
                            custom_instruction=custom_instruction,
                        )
                    )
                else:
                    prompt = self.prompt_manager.get_profile_summary_no_job_prompt(
                        resume_data=resume_data_str
                    )

            response = self.llm_service.generate(
                prompt, max_new_tokens=settings.MAX_NEW_TOKENS_PROFILE_SUMMARY
            )
            result = self.clean_text(response.strip().strip('"'))
            print("Exiting ProfileService.generate_profile_summary (success)")
            return result
        except Exception as e:
            print(f"Error generating profile summary: {e}")
            print("Exiting ProfileService.generate_profile_summary (error)")
            return "Experienced professional with strong skills and achievements."


from typing import Dict, Any, List, Set
import re
from schemas import ResumeData, JobRequirements, ATSFeedback


class KeywordOptimizer:
    """
    Utility class for analyzing and optimizing resume keyword matches.
    Provides keyword extraction, matching, and improvement suggestions.
    """

    @staticmethod
    def calculate_keyword_match(
        resume_text: str, job_keywords: List[str]
    ) -> Dict[str, Any]:
        """
        Analyze resume text for matches with job keywords and calculate compatibility score.

        Args:
            resume_text (str): Full text content of the resume
            job_keywords (List[str]): List of keywords from job description

        Returns:
            Dict[str, Any]: Analysis results including:
                - score: Compatibility percentage
                - matched_keywords: List of found keywords
                - missing_keywords: List of missing keywords
                - match_rate: Match ratio as string
                - suggested_improvements: List of improvement suggestions
        """
        print("Entering KeywordOptimizer.calculate_keyword_match")
        """Analyze ATS compatibility by comparing resume and job keywords."""
        resume_keywords = set(
            kw.lower() for kw in KeywordOptimizer.extract_keywords(resume_text)
        )
        job_keywords_set = set(kw.lower() for kw in job_keywords)

        matches = resume_keywords & job_keywords_set
        missing = job_keywords_set - resume_keywords

        # Improved scoring: Consider partial matches and weight by importance
        score = 0
        if job_keywords_set:
            exact_matches = len(matches)
            # Add partial match scoring (e.g., "software engineer" vs. "software")
            partial_matches = sum(
                1
                for job_kw in job_keywords_set
                if any(job_kw in resume_kw for resume_kw in resume_keywords)
            )
            score = (
                (exact_matches + 0.5 * partial_matches) / len(job_keywords_set)
            ) * 100
            score = min(score, 100)  # Cap at 100

        result = {
            "score": round(score, 1),
            "matched_keywords": sorted(list(set(matches))),
            "missing_keywords": sorted(list(set(missing))),
            "match_rate": f"{len(matches)}/{len(job_keywords_set)}",
            "suggested_improvements": KeywordOptimizer.suggest_improvements(
                resume_keywords, job_keywords_set
            ),
        }
        print("Exiting KeywordOptimizer.calculate_keyword_match")
        return result

    @staticmethod
    def extract_keywords(text: str) -> Set[str]:
        """
        Extract meaningful keywords from text while filtering out common words.

        Args:
            text (str): Input text to extract keywords from

        Returns:
            Set[str]: Set of unique, meaningful keywords

        Features:
            - Removes stop words and common terms
            - Filters out numbers and single letters
            - Requires minimum word length
            - Handles empty input gracefully
            - Converts to lowercase for consistency
        """
        print("Entering KeywordOptimizer.extract_keywords")
        if not text:
            print("Exiting KeywordOptimizer.extract_keywords (empty)")
            return set()

        # Expanded stop words list
        stop_words = {
            "the",
            "and",
            "for",
            "with",
            "using",
            "through",
            "from",
            "this",
            "that",
            "are",
            "was",
            "were",
            "has",
            "have",
            "been",
            "not",
            "all",
            "any",
            "but",
            "can",
            "will",
            "over",
            "into",
            "than",
            "then",
            "now",
            "only",
            "such",
        }

        # Extract words with 3+ characters, excluding numbers and single letters
        words = re.findall(r"\b[a-zA-Z][a-zA-Z0-9_-]{2,}\b", text.lower())

        # Filter out stop words, single letters, and generic terms
        keywords = {
            word
            for word in words
            if word not in stop_words and len(word) >= 3 and not word.isdigit()
        }

        print("Exiting KeywordOptimizer.extract_keywords")
        return keywords

    @staticmethod
    def suggest_improvements(
        resume_keywords: Set[str], job_keywords: Set[str]
    ) -> List[str]:
        """
        Generate suggestions for improving resume keyword matches.

        Args:
            resume_keywords (Set[str]): Keywords found in resume
            job_keywords (Set[str]): Keywords from job description

        Returns:
            List[str]: List of improvement suggestions

        Features:
            - Identifies missing important keywords
            - Suggests industry-specific additions
            - Checks for technical skill coverage
            - Highlights cloud technology mentions
            - Limits suggestions to top priorities
        """
        print("Entering KeywordOptimizer.suggest_improvements")
        missing_keywords = job_keywords - resume_keywords
        suggestions = []

        if missing_keywords:
            top_missing = list(missing_keywords)[:5]  # Limit to top 5 for brevity
            suggestions.append(
                f"Consider incorporating these keywords: {', '.join(top_missing)}"
            )

        if len(resume_keywords) < 20:
            suggestions.append(
                "Add more industry-specific technical skills or tools relevant to the job."
            )

        # Add specific guidance for common ATS issues
        # if not any(
        #     kw in resume_keywords for kw in {"software", "engineer", "developer"}
        # ):
        #     suggestions.append(
        #         "Include your job title or role (e.g., 'Software Engineer') explicitly in the resume."
        #     )

        if not any(kw in resume_keywords for kw in {"aws", "azure", "gcp", "cloud"}):
            suggestions.append(
                "Highlight cloud platform experience (e.g., AWS, Azure) if applicable."
            )

        print("Exiting KeywordOptimizer.suggest_improvements")
        return suggestions


class ATSService:
    """
    Service for analyzing resume compatibility with ATS (Applicant Tracking Systems).
    Combines keyword analysis and LLM-based feedback for comprehensive evaluation.
    """

    def __init__(self, llm_service: LLMService):
        """
        Initialize ATS service with required components.

        Args:
            llm_service (LLMService): Language model service for detailed analysis
        """
        print("Entering ATSService.__init__")
        self.llm_service = llm_service
        self.keyword_optimizer = KeywordOptimizer()
        self.prompt_manager = PromptManager()
        print("Exiting ATSService.__init__")

    def analyze_ats_compatibility(
        self, resume_data: ResumeData, job_data: JobRequirements
    ) -> ATSFeedback:
        """
        Analyze resume's compatibility with ATS systems for a specific job.

        Args:
            resume_data (ResumeData): Structured resume information
            job_data (JobRequirements): Target job requirements and keywords

        Returns:
            ATSFeedback: Comprehensive feedback including:
                - Compatibility score
                - Missing keywords
                - Improvement suggestions
                - Keyword match details
                - Overall feedback

        Features:
            - Combines keyword analysis with LLM insights
            - Provides numerical compatibility score
            - Generates actionable improvement suggestions
            - Includes fallback analysis on errors
        """
        print("Entering ATSService.analyze_ats_compatibility")
        try:
            # Convert resume data to text for keyword analysis
            resume_text = self._resume_to_text(resume_data)

            # Use KeywordOptimizer for basic keyword matching
            resume_keywords = set(
                kw.lower()
                for kw in self.keyword_optimizer.extract_keywords(resume_text)
            )
            job_keywords_set = set(kw.lower() for kw in job_data.keywords)

            keyword_analysis = self.keyword_optimizer.calculate_keyword_match(
                resume_text, list(job_keywords_set)
            )

            # Get LLM analysis for more nuanced feedback
            llm_feedback = self._get_llm_analysis(resume_data, job_data)

            # Combine both analyses
            result = self._combine_analyses(
                keyword_analysis, llm_feedback, job_keywords_set - resume_keywords
            )
            print("Exiting ATSService.analyze_ats_compatibility (success)")
            return result

        except Exception as e:
            print(f"Error in ATS analysis: {e}")
            print("Exiting ATSService.analyze_ats_compatibility (error)")
            return self._get_fallback_feedback()

    def _resume_to_text(self, resume_data: ResumeData) -> str:
        """
        Convert structured resume data into a single text string for analysis.

        Args:
            resume_data (ResumeData): Structured resume information

        Returns:
            str: Concatenated text from all resume sections

        Features:
            - Includes all major resume sections
            - Preserves section context in text
            - Maintains proper spacing and formatting
            - Handles missing sections gracefully
        """
        print("Entering ATSService._resume_to_text")
        text_parts = []

        # Include profile summary if available
        if resume_data.profile_summary:
            text_parts.append(resume_data.profile_summary)

        if resume_data.skills:
            text_parts.append("Skills: " + ", ".join(resume_data.skills))

        if resume_data.experience:
            for exp in resume_data.experience:
                text_parts.append(f"{exp.title} at {exp.company}: {exp.description}")

        if resume_data.education:
            for edu in resume_data.education:
                text_parts.append(f"{edu.degree} from {edu.institution}")

        if resume_data.achievements:
            text_parts.append("Achievements: " + ", ".join(resume_data.achievements))

        if resume_data.projects:
            for proj in resume_data.projects:
                text_parts.append(f"Project {proj.name}: {proj.description}")

        result = " ".join(text_parts)
        print("Exiting ATSService._resume_to_text")
        return result

    def _get_llm_analysis(
        self, resume_data: ResumeData, job_data: JobRequirements
    ) -> Dict[str, Any]:
        """
        Get detailed resume analysis using language model.

        Args:
            resume_data (ResumeData): Structured resume information
            job_data (JobRequirements): Job requirements for comparison

        Returns:
            Dict[str, Any]: LLM analysis results including:
                - Detailed feedback
                - Specific suggestions
                - Missing keywords
                - Compatibility score

        Features:
            - Uses specialized prompts for analysis
            - Handles JSON response parsing
            - Includes error handling
            - Returns empty dict on failure
        """
        print("Entering ATSService._get_llm_analysis")
        prompt = self.prompt_manager.get_ats_llm_analysis_prompt(
            profile_summary=resume_data.profile_summary or "None",
            skills=str(resume_data.skills or []),
            experience=str(
                [
                    f"{exp.title} at {exp.company}: {exp.description}"
                    for exp in resume_data.experience
                ]
                if resume_data.experience
                else []
            ),
            education=str(
                [edu.degree for edu in resume_data.education]
                if resume_data.education
                else []
            ),
            projects=str(
                [f"{proj.name}: {proj.description}" for proj in resume_data.projects]
                if resume_data.projects
                else []
            ),
            job_title=job_data.title,
            job_requirements=str(job_data.requirements),
            job_keywords=str(job_data.keywords),
        )

        # Increase max_new_tokens to avoid JSON truncation
        response = self.llm_service.generate(
            prompt, max_new_tokens=settings.MAX_NEW_TOKENS_ANALYSIS
        )

        # Clean response to extract JSON
        try:
            json_match = re.search(r"```json\n([\s\S]*?)\n```", response, re.DOTALL)
            if json_match:
                json_str = json_match.group(1)
                result = json.loads(json_str)
                print("Exiting ATSService._get_llm_analysis (success)")
                return result
            else:
                print(f"❌ No JSON block found in LLM response: {response}")
                print("Exiting ATSService._get_llm_analysis (no JSON)")
                return {}
        except json.JSONDecodeError as e:
            print(f"❌ JSON parsing error: {e}. Response: {response}")
            print("Exiting ATSService._get_llm_analysis (error)")
            return {}

        print("Exiting ATSService._get_llm_analysis (fallback)")
        return {}  # Fallback for invalid response

    def _combine_analyses(
        self, keyword_analysis: Dict, llm_feedback: Dict, missing_kws: Set
    ) -> ATSFeedback:
        """
        Combine keyword-based and LLM-based analyses into final feedback.

        Args:
            keyword_analysis (Dict): Results from keyword matching
            llm_feedback (Dict): Results from LLM analysis
            missing_kws (Set): Set of missing keywords

        Returns:
            ATSFeedback: Combined and refined feedback

        Features:
            - Averages compatibility scores
            - Combines missing keywords lists
            - Merges improvement suggestions
            - Limits suggestion count for clarity
            - Creates proper keyword match dictionary
        """
        print("Entering ATSService._combine_analyses")
        # Use the keyword analysis score directly, don't override it
        score = keyword_analysis.get("score", 50)

        # If LLM provided a score, average them for better accuracy
        if "score" in llm_feedback:
            score = (score + llm_feedback["score"]) / 2

        # Combine missing keywords from both analyses
        missing_keywords = list(missing_kws)
        if "missing_keywords" in llm_feedback:
            missing_keywords.extend(llm_feedback["missing_keywords"])
        missing_keywords = list(set(missing_keywords))[:15]

        # Combine suggestions
        suggestions = keyword_analysis.get("suggested_improvements", [])
        if "suggested_improvements" in llm_feedback:
            suggestions.extend(llm_feedback["suggested_improvements"])

        # FIX: Create proper keyword matches dictionary
        matched_keywords = keyword_analysis.get("matched_keywords", [])
        keyword_matches = {kw: 1 for kw in matched_keywords}  # Use 1 instead of True

        result = ATSFeedback(
            score=round(score, 1),
            missing_keywords=missing_keywords,
            suggested_improvements=suggestions[:10],
            keyword_matches=keyword_matches,
            overall_feedback=llm_feedback.get(
                "overall_feedback", "Basic analysis completed"
            ),
        )
        print("Exiting ATSService._combine_analyses")
        return result

    def _get_fallback_feedback(self) -> ATSFeedback:
        """
        Generate fallback feedback when primary analysis fails.

        Returns:
            ATSFeedback: Basic feedback with error indicators

        Features:
            - Provides neutral compatibility score
            - Indicates analysis failure
            - Returns empty suggestions
            - Maintains expected response structure
            - Helps identify analysis issues
        """
        print("Entering ATSService._get_fallback_feedback")
        result = ATSFeedback(
            score=50,
            missing_keywords=[],
            suggested_improvements=["Error occurred during analysis"],
            keyword_matches={},
            overall_feedback="Analysis unavailable due to error",
        )
        print("Exiting ATSService._get_fallback_feedback")
        return result

    def calculate_keyword_match(
        self, resume_text: str, job_keywords: List[str]
    ) -> Dict[str, Any]:
        """
        Calculate keyword matching statistics using the KeywordOptimizer.

        Args:
            resume_text (str): Full text content of the resume
            job_keywords (List[str]): List of target job keywords

        Returns:
            Dict[str, Any]: Match analysis including:
                - Compatibility score
                - Matched keywords list
                - Missing keywords list
                - Match rate statistics
                - Improvement suggestions

        Features:
            - Uses KeywordOptimizer for analysis
            - Calculates percentage-based score
            - Identifies exact matches
            - Generates improvement suggestions
            - Handles empty keyword lists
        """
        print("Entering ATSService.calculate_keyword_match")
        resume_keywords = self.keyword_optimizer.extract_keywords(resume_text)
        job_keywords_set = set([kw.lower() for kw in job_keywords])

        matches = resume_keywords & job_keywords_set
        missing = job_keywords_set - resume_keywords

        score = (len(matches) / len(job_keywords_set)) * 100 if job_keywords_set else 0

        result = {
            "score": round(score, 1),
            "matched_keywords": list(matches),
            "missing_keywords": list(missing),
            "match_rate": f"{len(matches)}/{len(job_keywords_set)}",
            "suggested_improvements": self.keyword_optimizer.suggest_improvements(
                resume_keywords, job_keywords_set
            ),
        }
        print("Exiting ATSService.calculate_keyword_match")
        return result
