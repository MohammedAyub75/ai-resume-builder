# app/utils/helpers.py

import json
import re
from typing import Any, List, Type, Dict

from schemas import ResumeData, ContactInfo, Education, Experience, Project
from prompt_manager import PromptManager
from config import settings


def merge_resume_data(chunks_data: List[ResumeData]) -> ResumeData:
    """
    Merge multiple ResumeData objects from chunked processing into a single ResumeData.
    Combines and deduplicates data from multiple resume chunks while preserving structure.

    Args:
        chunks_data (List[ResumeData]): List of ResumeData objects to merge

    Returns:
        ResumeData: A single merged ResumeData object, or None if no data provided

    Features:
        - Merges contact information from first available chunk
        - Combines and deduplicates education records
        - Combines and deduplicates work experience entries
        - Merges and deduplicates skills lists
        - Combines and deduplicates achievements
        - Merges and deduplicates project entries
    """
    print("Entering merge_resume_data")
    if not chunks_data:
        print("Exiting merge_resume_data (no data)")
        return None

    merged = {
        "name": None,
        "contact": None,
        "education": [],
        "experience": [],
        "skills": [],
        "achievements": [],
        "projects": [],
    }

    for data in chunks_data:
        if data.name and not merged["name"]:
            merged["name"] = data.name
        if data.contact:
            if isinstance(data.contact, list):
                merged["contact"] = data.contact[0] if data.contact else None
            else:
                merged["contact"] = (
                    data.contact.dict()
                    if hasattr(data.contact, "dict")
                    else data.contact
                )
        if data.education:
            merged["education"].extend([edu.dict() for edu in data.education])
        if data.experience:
            merged["experience"].extend([exp.dict() for exp in data.experience])
        if data.skills:
            merged["skills"].extend(data.skills)
        if data.achievements:
            merged["achievements"].extend(data.achievements)
        if data.projects:
            merged["projects"].extend([proj.dict() for proj in data.projects])

    # Deduplicate lists
    merged["skills"] = list(set(merged["skills"]))
    merged["achievements"] = list(set(merged["achievements"]))
    merged["education"] = list(
        {
            f"{edu['degree']}:{edu['institution']}": edu for edu in merged["education"]
        }.values()
    )
    merged["experience"] = list(
        {
            f"{exp['title']}:{exp['company']}:{exp['duration']}": exp
            for exp in merged["experience"]
        }.values()
    )
    merged["projects"] = list(
        {proj["name"]: proj for proj in merged["projects"]}.values()
    )

    result = ResumeData(**merged)
    print("Exiting merge_resume_data")
    return result


def extract_json_from_response(response: str, expected_type: Type) -> Any:
    """
    Extract and parse JSON content from an LLM response with robust error handling.
    Handles various JSON formats, cleans response text, and validates against expected type.

    Args:
        response (str): Raw response text from LLM
        expected_type (Type): Expected Python type of the JSON data (list, dict, etc.)

    Returns:
        Any: Parsed JSON data matching expected_type, or None if extraction fails

    Features:
        - Removes non-ASCII characters and common LLM artifacts
        - Handles multiple JSON formats (with/without code blocks)
        - Fixes common JSON syntax issues (trailing commas, unclosed brackets)
        - Returns longest valid JSON that matches expected type
        - Special handling for nested project data
    """
    print("Entering extract_json_from_response")
    try:
        # Remove non-ASCII characters and common LLM noise
        cleaned_response = re.sub(r"[^\x00-\x7F]+", "", response)
        prefixes_to_remove = [
            "Example:",
            "Output:",
            "JSON:",
            "Updated projects:",
            "Updated achievements:",
            r"\?+\s*Achievement\s*\?+",
            "eller",
            "totalidad",
            "Tiere",
            "undefined",
            "allen",
            "Here are a few options",
            "Option 1",
            "Option 2",
            "Option 3",
            r"\?",
            r"\*\*",
            "losslessly",
            "I've misinterpreted the instructions",
            "Why this is important",
            "You can choose to focus",
            "Climber",
            "To help me refine",
            "ranging in tone",
            "Emoji",
            "User:",
            "please provide",
        ]
        for prefix in prefixes_to_remove:
            cleaned_response = re.sub(
                prefix, "", cleaned_response, flags=re.IGNORECASE | re.DOTALL
            ).strip()

        # Remove excessive newlines
        cleaned_response = re.sub(r"\n{3,}", "\n\n", cleaned_response)

        # Define JSON patterns
        json_patterns = [
            r"```json\s*($$ [\s\S]*? $$)\s*```",
            r"```json\s*(\{[\s\S]*?\})\s*```",
            r"```\s*($$ [\s\S]*? $$)\s*```",
            r"```\s*(\{[\s\S]*?\})\s*```",
            r"(\[[\s\S]*?\])(?=\s*```|$)",
            r"(\{[\s\S]*?\})(?=\s*```|$)",
            r"(\[[\s\S]*?\])(?=\s*$)",
            r"(\{[\s\S]*?\})(?=\s*$)",
        ]

        valid_jsons = []
        for pattern in json_patterns:
            matches = re.findall(pattern, cleaned_response, re.DOTALL)
            for json_str in matches:
                try:
                    # Clean JSON string
                    json_str = json_str.strip()
                    # Remove trailing commas
                    json_str = re.sub(r",\s*([}\]])", r"\1", json_str)
                    json_str = re.sub(r",\s*$", "", json_str)
                    # Remove JSON comments
                    json_str = re.sub(r"\s*//.*?\n", "", json_str)
                    # Fix unclosed brackets
                    open_braces = json_str.count("{")
                    close_braces = json_str.count("}")
                    open_brackets = json_str.count("[")
                    close_brackets = json_str.count("]")
                    if open_braces > close_braces:
                        json_str += "}" * (open_braces - close_braces)
                    if open_brackets > close_brackets:
                        json_str += "]" * (open_brackets - close_brackets)
                    # Remove extra closing brackets
                    if close_braces > open_braces:
                        json_str = re.sub(r"\}\s*\}", "}", json_str)
                    if close_brackets > open_brackets:
                        json_str = re.sub(r"\]\s*\]", "]", json_str)
                    # Parse JSON
                    data = json.loads(json_str)
                    if (
                        isinstance(data, dict)
                        and expected_type == list
                        and "projects" in data
                    ):
                        data = data["projects"]
                    if isinstance(data, expected_type):
                        valid_jsons.append((data, len(str(data))))
                except json.JSONDecodeError as e:
                    print(f"JSON decode error in match: {e}")
                    print(f"Problematic JSON string: {json_str}")
                    continue

        if not valid_jsons:
            print(f"Could not extract any valid JSON from response: {cleaned_response}")
            print("Exiting extract_json_from_response (no valid JSON)")
            return None

        # Return the longest valid JSON
        result = max(valid_jsons, key=lambda x: x[1])[0]
        print("Exiting extract_json_from_response (success)")
        return result
    except Exception as e:
        print(f"Error extracting JSON: {e}")
        print(f"Full response: {response}")
        print("Exiting extract_json_from_response (error)")
        return None


def detect_target_section_advanced(instructions: str) -> List[Dict[str, str]]:
    """
    Advanced pattern-based resume section detection without using LLM.
    Identifies target sections from natural language instructions using regex patterns.

    Args:
        instructions (str): Natural language instructions for resume updates

    Returns:
        List[Dict[str, str]]: List of detected sections with their instructions
            Each dict contains:
            - 'section': Section identifier (e.g., 'experience', 'skills')
            - 'instruction': Refined instruction for that section

    Features:
        - Handles multiple section references in single instruction
        - Special handling for achievements and skills sections
        - Falls back to experience section if no match found
        - Supports various instruction phrasings (add/update/change)
    """
    print("Entering detect_target_section_advanced")
    instruction_lower = instructions.lower()
    results = []
    print(f"Detecting sections1 for instruction: {instructions}")
    # Split instructions by common connectors like "and in the"
    instruction_parts = re.split(r"\s+and in the\s+", instructions, flags=re.IGNORECASE)
    instruction_parts = [part.strip() for part in instruction_parts]

    # Define section patterns
    section_patterns = {
        "profile_summary": [
            r"(profile|summary|overview|bio|introduction|professional summary|about|personal statement)",
            r"update (profile|summary|overview|bio)",
            r"add (profile|summary|overview|bio)",
            r"change (profile|summary|overview|bio)",
        ],
        "contact": [
            r"(phone|number|contact|email|address|linkedin|github|portfolio)",
            r"update (my )?(phone|email|contact)",
            r"change (my )?(phone|email|contact)",
        ],
        "education": [
            r"(education|degree|school|university|college|gpa|graduate|course|student)",
            r"add (education|degree|school)",
            r"update (education|degree|school)",
        ],
        "experience": [
            r"(experience|job|work|role|position|employment|company|employer|trainee|intern)",
            r"add (experience|job|work)",
            r"update (experience|job|work)",
        ],
        "skills": [
            r"(skill|tech|language|framework|tool|proficient|expertise|knowledge)",
            r"add (skill|tech|language)",
            r"update (skill|tech|language)",
        ],
        "projects": [
            r"(project|build|develop|app|software|application|portfolio)",
            r"add (project|app|software)",
            r"update (project|app|software)",
        ],
        "achievements": [
            r"(award|achievement|honor|certification|recognition|accomplishment|prize|medal|game changer|quarter award|employee of)",
            r"add (award|achievement|honor|certification)",
            r"update (award|achievement|honor|certification)",
        ],
    }

    # Process each instruction part
    for part in instruction_parts:
        part_lower = part.lower()
        matched = False
        for section, patterns in section_patterns.items():
            if any(re.search(pattern, part_lower) for pattern in patterns):
                # Extract the relevant instruction for this section
                instruction = part
                if section == "achievements" and "award" in part_lower:
                    instruction = re.sub(
                        r"^(in the achievement section\s*)?(add\s*)?",
                        "",
                        part,
                        flags=re.IGNORECASE,
                    ).strip()
                    instruction = f"Add {instruction}"
                elif section == "skills" and any(
                    skill in part_lower for skill in ["docker", "aws"]
                ):
                    instruction = re.sub(
                        r"^(in the skills section\s*)?(add\s*)?",
                        "",
                        part,
                        flags=re.IGNORECASE,
                    ).strip()
                    instruction = f"Add {instruction}"
                results.append({"section": section, "instruction": instruction})
                matched = True
                break
        if not matched:
            # Default to achievements for unrecognized parts with award-like terms
            if any(
                re.search(pattern, part_lower)
                for pattern in section_patterns["achievements"]
            ):
                instruction = re.sub(
                    r"^(in the achievement section\s*)?(add\s*)?",
                    "",
                    part,
                    flags=re.IGNORECASE,
                ).strip()
                instruction = f"Add {instruction}"
                results.append({"section": "achievements", "instruction": instruction})

    # If no sections detected, default to experience with original instruction
    if not results:
        results.append({"section": "experience", "instruction": instructions})

    print("Exiting detect_target_section_advanced")
    return results


def update_section(
    llm_service, resume_data: ResumeData, instructions: str, section: str
) -> ResumeData:
    """
    Update a specific section of the resume using LLM-generated content.
    Handles different resume sections with specialized prompt templates and data processing.

    Args:
        llm_service: LLM service instance for text generation
        resume_data (ResumeData): Current resume data to update
        instructions (str): User instructions for the update
        section (str): Section identifier to update ('projects', 'skills', etc.)

    Returns:
        ResumeData: Updated resume data, or original if update fails

    Features:
        - Specialized handling for each resume section type
        - Maintains data structure integrity
        - Deduplicates and flattens list data
        - Handles nested data structures (projects, experience)
        - Preserves existing data if update fails
    """
    print("Entering update_section")
    try:
        prompt_manager = PromptManager()
        if section == "projects":
            section_data = (
                [proj.dict() for proj in resume_data.projects]
                if resume_data.projects
                else []
            )
            expected_type = list
            formatted_prompt = prompt_manager.get_resume_update_projects_prompt(
                instructions=instructions,
                section_data=json.dumps(section_data, indent=2),
            )
        elif section == "skills":
            section_data = resume_data.skills if resume_data.skills else []
            expected_type = list
            formatted_prompt = prompt_manager.get_resume_update_skills_prompt(
                instructions=instructions,
                section_data=json.dumps(section_data, indent=2),
            )
        elif section == "experience":
            section_data = (
                [exp.dict() for exp in resume_data.experience]
                if resume_data.experience
                else []
            )
            expected_type = list
            formatted_prompt = prompt_manager.get_section_update_prompt(
                instructions=instructions,
                section=section,
                section_data=json.dumps(section_data, indent=2),
            )
        elif section == "education":
            section_data = (
                [edu.dict() for edu in resume_data.education]
                if resume_data.education
                else []
            )
            expected_type = list
            formatted_prompt = prompt_manager.get_section_update_prompt(
                instructions=instructions,
                section=section,
                section_data=json.dumps(section_data, indent=2),
            )
        elif section == "contact":
            section_data = resume_data.contact.dict() if resume_data.contact else {}
            expected_type = dict
            formatted_prompt = prompt_manager.get_section_update_prompt(
                instructions=instructions,
                section=section,
                section_data=json.dumps(section_data, indent=2),
            )
        elif section == "achievements":
            section_data = resume_data.achievements if resume_data.achievements else []
            expected_type = list
            formatted_prompt = prompt_manager.get_resume_update_achievements_prompt(
                instructions=instructions,
                section_data=json.dumps(section_data, indent=2),
            )
        else:
            return resume_data

        response = llm_service.generate(
            formatted_prompt, max_new_tokens=settings.MAX_NEW_TOKENS_FULL_SECTION
        )
        updated_section_data = extract_json_from_response(response, expected_type)
        if updated_section_data is None:
            print(f"Failed to extract valid JSON for {section}")
            return resume_data

        updated_resume_dict = resume_data.dict()
        if section == "projects":
            updated_resume_dict["projects"] = [
                Project(**proj) for proj in updated_section_data
            ]
        elif section == "skills":
            flattened = []
            for item in updated_section_data:
                if isinstance(item, list):
                    flattened.extend(item)
                else:
                    flattened.append(item)
            updated_resume_dict["skills"] = list(set(flattened))
        elif section == "experience":
            updated_resume_dict["experience"] = [
                Experience(**exp) for exp in updated_section_data
            ]
        elif section == "education":
            updated_resume_dict["education"] = [
                Education(**edu) for edu in updated_section_data
            ]
        elif section == "contact":
            updated_resume_dict["contact"] = ContactInfo(**updated_section_data)
        elif section == "achievements":
            flattened = []
            for item in updated_section_data:
                if isinstance(item, list):
                    flattened.extend(item)
                elif isinstance(item, dict):
                    name = item.get("name", "")
                    description = item.get("description", "")
                    achievement_str = f"{name}: {description}" if description else name
                    flattened.append(achievement_str.strip())
                else:
                    flattened.append(str(item))
            updated_resume_dict["achievements"] = list(set(flattened))

        result = ResumeData(**updated_resume_dict)
        print("Exiting update_section (success)")
        return result
    except Exception as e:
        print(f"Error updating {section} section: {e}")
        print("Exiting update_section (error)")
        return resume_data


def update_with_fallback(
    llm_service, resume_data: ResumeData, instructions: str, section: str
) -> ResumeData:
    """
    Fallback method for updating resume sections when primary JSON extraction fails.
    Currently specializes in handling project section updates with simpler prompts.

    Args:
        llm_service: LLM service instance for text generation
        resume_data (ResumeData): Current resume data to update
        instructions (str): User instructions for the update
        section (str): Section identifier to update

    Returns:
        ResumeData: Updated resume data with new projects, or original if fallback fails

    Features:
        - Uses simplified prompts for better JSON extraction
        - Preserves existing projects while adding new ones
        - Returns original data if fallback fails
        - Currently supports only project section updates
    """
    print("Entering update_with_fallback")
    try:
        prompt_manager = PromptManager()
        if section == "projects":
            prompt = prompt_manager.get_project_fallback_prompt(
                instructions=instructions
            )
            response = llm_service.generate(
                prompt, max_new_tokens=settings.MAX_NEW_TOKENS_FULL_SECTION
            )
            projects_data = extract_json_from_response(response, list)
            if projects_data:
                existing_projects = (
                    [p.dict() for p in resume_data.projects]
                    if resume_data.projects
                    else []
                )
                updated_projects = existing_projects + projects_data
                updated_resume_dict = resume_data.dict()
                updated_resume_dict["projects"] = [
                    Project(**proj) for proj in updated_projects
                ]
                return ResumeData(**updated_resume_dict)
        print("Exiting update_with_fallback (no update)")
        return resume_data
    except Exception as e:
        print(f"Error in fallback update: {e}")
        print("Exiting update_with_fallback (error)")
        return resume_data


import traceback
from typing import Dict, List


def validate_and_correct_section_detection(
    section_instructions: List[Dict[str, str]], original_instruction: str
) -> List[Dict[str, str]]:
    """
    Validate and sanitize detected resume section instructions.
    Ensures all section identifiers are valid and instructions are properly formatted.

    Args:
        section_instructions (List[Dict[str, str]]): Raw section instructions from LLM
        original_instruction (str): Original user instruction for fallback

    Returns:
        List[Dict[str, str]]: Validated and corrected section instructions

    Features:
        - Validates against predefined set of valid sections
        - Ensures proper dictionary structure
        - Normalizes section names to lowercase
        - Falls back to advanced detection if validation fails
        - Logs validation process for debugging
    """
    print("Entering validate_and_correct_section_detection")
    valid_sections = {
        "contact",
        "education",
        "experience",
        "skills",
        "projects",
        "achievements",
        "profile_summary",
    }
    validated_instructions = []

    for item in section_instructions:
        if (
            isinstance(item, dict)
            and "section" in item
            and "instruction" in item
            and isinstance(item["section"], str)
            and isinstance(item["instruction"], str)
            and item["section"].lower().strip() in valid_sections
            and item["instruction"].strip()
        ):
            validated_instructions.append(
                {
                    "section": item["section"].lower().strip(),
                    "instruction": item["instruction"].strip(),
                }
            )
        else:
            print(f"Invalid section instruction detected and skipped: {item}")

    # Log for debugging
    print(f"Raw section instructions from LLM: {section_instructions}")
    print(f"Validated section instructions: {validated_instructions}")

    # If no valid sections, fall back to advanced detection
    if not validated_instructions:
        print("No valid section instructions found, falling back to advanced detection")
        return detect_target_section_advanced(original_instruction)

    print("Exiting validate_and_correct_section_detection")
    return validated_instructions


def detect_and_refine_instructions(
    llm_service, instructions: str
) -> List[Dict[str, str]]:
    """
    Smart detection and refinement of resume section instructions using LLM and fallbacks.
    Uses different strategies based on instruction complexity.

    Args:
        llm_service: LLM service instance for text generation
        instructions (str): User's natural language instructions

    Returns:
        List[Dict[str, str]]: List of refined section instructions

    Features:
        - Uses pattern-based detection for simple instructions
        - Employs LLM for complex instruction analysis
        - Validates and corrects LLM output
        - Includes comprehensive error handling
        - Falls back to simpler detection methods if needed
        - Logs detection process for debugging
    """
    print("Entering detect_and_refine_instructions")
    try:
        # For simple instructions, use non-LLM detection first
        if len(instructions.split()) <= 15:  # Simple/short instructions
            print("Using non-LLM detection for simple instruction")
            return detect_target_section_advanced(instructions)

        from prompts import SECTION_DETECTION_PROMPT

        # Clean and escape the instructions to prevent formatting issues
        cleaned_instructions = (
            instructions.strip().replace("{", "{{").replace("}", "}}")
        )

        prompt = SECTION_DETECTION_PROMPT.format(user_instructions=cleaned_instructions)
        response = llm_service.generate(
            prompt, max_new_tokens=settings.MAX_NEW_TOKENS_FULL_SECTION
        )

        # Debug: print the response to see what we're getting
        print(f"LLM response for section detection: {response}")

        section_instructions = extract_json_from_response(response, list)

        if not section_instructions or not isinstance(section_instructions, list):
            print("LLM section detection failed, falling back to advanced detection")
            return detect_target_section_advanced(instructions)

        # Validate the structure
        valid_instructions = []
        for item in section_instructions:
            if (
                isinstance(item, dict)
                and "section" in item
                and "instruction" in item
                and isinstance(item["section"], str)
                and isinstance(item["instruction"], str)
            ):
                valid_instructions.append(
                    {
                        "section": item["section"].lower().strip(),
                        "instruction": item["instruction"].strip(),
                    }
                )

        if not valid_instructions:
            print(
                "No valid section instructions found, falling back to advanced detection"
            )
            return detect_target_section_advanced(instructions)

        print(f"Raw section instructions from LLM: {valid_instructions}")

        # Validate and correct common LLM mistakes
        valid_instructions = validate_and_correct_section_detection(
            valid_instructions, instructions
        )

        print(f"Validated section instructions: {valid_instructions}")
        print("Exiting detect_and_refine_instructions (success)")
        return valid_instructions

    except Exception as e:
        print(f"Error in section detection: {e}")
        traceback.print_exc()
        print("Exiting detect_and_refine_instructions (error)")
        return detect_target_section_advanced(instructions)


def detect_target_section_advanced(instructions: str) -> List[Dict[str, str]]:
    """
    Alternative implementation of advanced section detection without LLM.
    Prioritizes achievement detection and uses hierarchical pattern matching.

    Args:
        instructions (str): Natural language instructions for resume updates

    Returns:
        List[Dict[str, str]]: List of detected sections with their instructions

    Features:
        - Prioritizes achievement keywords
        - Uses hierarchical pattern matching
        - Comprehensive section keyword patterns
        - Defaults to experience section as last resort
        - Returns immediately for achievement matches
        - Supports various instruction formats
    """
    print("Entering detect_target_section_advanced (alt)")
    print(f"Detecting sections2 for instruction: {instructions}")
    instruction_lower = instructions.lower()
    results = []

    # Check for achievement keywords first (highest priority)
    achievement_keywords = [
        r"award",
        r"achievement",
        r"honor",
        r"certification",
        r"recognition",
        r"accomplishment",
        r"prize",
        r"medal",
        r"game changer",
        r"quarter award",
        r"employee of",
    ]

    for pattern in achievement_keywords:
        if re.search(pattern, instruction_lower):
            results.append({"section": "achievements", "instruction": instructions})
            return results  # Return immediately if achievement is detected

    # Define section patterns with their keywords (achievements already handled above)
    section_patterns = {
        "profile_summary": [
            r"(profile|summary|overview|bio|introduction|professional summary|about|personal statement)",
            r"update (profile|summary|overview|bio)",
            r"add (profile|summary|overview|bio)",
            r"change (profile|summary|overview|bio)",
        ],
        "contact": [
            r"(phone|number|contact|email|address|linkedin|github|portfolio)",
            r"update (my )?(phone|email|contact)",
            r"change (my )?(phone|email|contact)",
        ],
        "education": [
            r"(education|degree|school|university|college|gpa|graduate|course|student)",
            r"add (education|degree|school)",
            r"update (education|degree|school)",
        ],
        "experience": [
            r"(experience|job|work|role|position|employment|company|employer|trainee|intern)",
            r"add (experience|job|work)",
            r"update (experience|job|work)",
        ],
        "skills": [
            r"(skill|tech|language|framework|tool|proficient|expertise|knowledge)",
            r"add (skill|tech|language)",
            r"update (skill|tech|language)",
        ],
        "projects": [
            r"(project|build|develop|app|software|application|portfolio)",
            r"add (project|app|software)",
            r"update (project|app|software)",
        ],
    }

    # Check for each section (achievements already handled)
    for section, patterns in section_patterns.items():
        for pattern in patterns:
            if re.search(pattern, instruction_lower):
                results.append({"section": section, "instruction": instructions})
                break  # Move to next section once found

    # If no sections detected, default to achievements for award-like instructions
    if not results and any(
        re.search(pattern, instruction_lower) for pattern in achievement_keywords
    ):
        results.append({"section": "achievements", "instruction": instructions})
    elif not results:
        results.append({"section": "experience", "instruction": instructions})

    print("Exiting detect_target_section_advanced (alt)")
    return results
