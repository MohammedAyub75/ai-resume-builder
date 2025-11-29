SECTION_UPDATE_PROMPT = """IMPORTANT: You MUST follow these instructions exactly. 
- Return ONLY JSON, no other text.
- Keep ALL existing entries EXACTLY as they are unless explicitly named in the instructions.
- DO NOT change, reorder, shorten, or overwrite existing items.
- DO NOT modify duration in the existing experience entries.
- Only APPEND a new item if asked to add.
- If modifying, change ONLY the fields explicitly mentioned.
- If adding, add the new item at the end of the array, leaving others unchanged.

Instructions: {instructions}

Current {section} data: {section_data}

Return ONLY the updated {section} data as valid JSON. Do not include any explanations, examples, or other text.

Updated {section}:"""

PROJECT_FALLBACK_PROMPT = """Add a project to the resume based on these instructions: {instructions}

Extract the project name and description directly from the instructions.
Use an empty array for technologies if none are mentioned.

Return ONLY a JSON array containing one object with keys "name" (string), "description" (string), and "technologies" (array of strings).
No explanations, examples, or other text."""

RESUME_EXTRACTION_PROMPT = """Extract the following information from the resume text below. Return only a JSON object with these fields:
- name: Full name (string)
- contact: A SINGLE object with phone (string), email (string), location (string), and linkedin (string) fields (not a list or array)
- education: Array of objects with degree (string), institution (string), year (string), and gpa (string) fields
- experience: Array of objects with title (string), company (string), duration (string), location (string), and description (string) fields
- skills: Array of strings
- achievements: Array of strings (e.g., extract phrases like "Improved performance by 30%" from experience; if none, empty array)
- projects: Array of objects with name (string), description (string), and technologies (array of strings) fields

IMPORTANT:
- year must be a string (e.g., "2016" not 2016)
- gpa must be a string (e.g., "3.8" not 3.8)
- technologies must be an array of strings (e.g., ["React", "Node.js"]), not a comma-separated string or part of description
- For projects, extract technologies into a separate array and do not include them in the description field
- If no technologies are specified, return an empty array for technologies
- If a field is missing, include it as null or an empty array/list as appropriate
- The 'contact' field MUST be a single object, not a list or array

Resume Text:
{text}

Return ONLY valid JSON, no additional text."""

JOB_EXTRACTION_PROMPT = """Extract the key requirements, responsibilities, and keywords from this job description. Return a JSON object with these fields:
- title: Job title
- requirements: Array of required skills and qualifications
- responsibilities: Array of key responsibilities
- keywords: Array of important keywords for ATS optimization

Job Description:
{text}

Return ONLY valid JSON, no additional text."""

RESUME_TAILORING_PROMPT = """Tailor this resume information to better match the job requirements. Keep the structure but enhance the content to align with the job. Return the enhanced resume in the same JSON format.

Original Resume:
{resume_data}

Job Requirements:
{job_data}

### **Rules:**
- **Do not create new experiences or skills, only rephrase what's provided.**
- **All projects must include name, description, and technologies fields**
- **Achievements must remain as strings, even when using STAR format**
Return ONLY valid JSON, no additional text."""

RESUME_UPDATE_SKILLS_PROMPT = """You MUST return ONLY a valid JSON array of strings containing the updated skills based on these instructions. No other text, explanations, examples, or additional content after the JSON.

Instructions: {instructions}

Current skills: {section_data}

Return a flat array of strings like ["Skill1", "Skill2", "NewSkill"].
Include all existing skills and add any new skills mentioned in the instructions.
Do not nest arrays within arrays."""

# app/llm/prompts.py (replace only RESUME_UPDATE_ACHIEVEMENTS_PROMPT)

RESUME_UPDATE_ACHIEVEMENTS_PROMPT = """You MUST return ONLY a valid JSON array of strings containing the updated achievements based on these instructions. No other text, explanations, examples, code blocks, or additional content before or after the JSON array. Return a single JSON array.

Instructions: {instructions}

Current achievements: {section_data}

Include all existing achievements and add any new achievement mentioned in the instructions.
If instruction is to modify an achivement, only modify that specific achievement and leave others unchanged.
Each achievement must be a single string summarizing the accomplishment.
Do not return objects, nested arrays, multiple JSON blocks, or any text outside the JSON array.
"""

SECTION_DETECTION_PROMPT = """Analyze the user's instructions and determine which resume sections need to be updated. 
Return a JSON array of objects with "section" and "instruction" fields.

Available sections: 
- contact: personal contact information (phone, email, address, LinkedIn)
- education: degrees, schools, GPA, academic achievements
- experience: jobs, work history, employment, positions, roles
- skills: technical skills, languages, tools, frameworks, technologies
- achievements: awards, recognitions, honors, certifications, accomplishments (NOT work experience or skills)
- projects: software projects, applications, portfolio items
- profile_summary: professional summary or objective statement

For each section that needs updating:
1. Extract the specific part of the instruction relevant to that section
2. Rephrase it to be clear and actionable for that specific section
3. If multiple sections are affected, create separate entries

Instructions: {user_instructions}

Return ONLY the JSON array, no other text."""

RESUME_UPDATE_PROJECTS_PROMPT = """IMPORTANT: You MUST return ONLY a valid JSON array of project objects. No other text, no explanations, no examples outside this prompt.

Based on the instructions, update the projects list. If adding a new project, create a new object with:
- "name": Capitalized project name from instructions
- "description": A brief, professional description (2-3 sentences) inferred from the project name or instructions
- "technologies": A list of 3-5 relevant technologies, inferred if not specified

Example:
If instructions: "add AI chatbot"
Add: {{"name": "AI Chatbot", "description": "Built an intelligent conversational AI using natural language processing. Integrated with web interfaces for real-time user interaction.", "technologies": ["Python", "NLP", "TensorFlow", "React"]}}

Instructions: {instructions}

Current projects: {section_data}

Include all existing projects unchanged and append new ones if instructed.
Return the full updated array as JSON."""

PROFILE_SUMMARY_PROMPT = """Create a compelling professional profile summary for a resume that highlights the candidate's qualifications and aligns with the job requirements.

Candidate Information:
{resume_data}

Job Requirements:
{job_data}

Instructions:
- Keep it concise (3-4 sentences)
- Focus on relevant skills and experience
- Include key keywords from the job description
- Make it achievement-oriented
- Use professional tone
- Return ONLY the profile summary text as a single string, without any introductions like 'Here are a few options' or multiple versions. No additional explanations or JSON formatting.

Return ONLY the profile summary text."""

ATS_LLM_ANALYSIS_PROMPT = """Analyze how well the resume matches the job description for ATS systems.

RESUME CONTENT:
- Profile Summary: {profile_summary}
- Skills: {skills}
- Experience: {experience}
- Education: {education}
- Projects: {projects}

JOB REQUIREMENTS:
- Title: {job_title}
- Key Requirements: {job_requirements}
- Important Keywords: {job_keywords}

Provide specific feedback in valid JSON format with:
1. score: Integer from 0-100
2. suggested_improvements: List of specific, actionable suggestions
3. overall_feedback: String summarizing the analysis

Return ONLY the JSON object, enclosed in ```json\n...\n``` with no additional text or explanations."""

PROFILE_SUMMARY_WITH_JOB_PROMPT = """Create a professional profile summary that aligns the candidate's experience with the job requirements.

Candidate Background:
- Experience: {experience}
- Skills: {skills}
- Education: {education}

Job Requirements:
- Title: {job_title}
- Key Requirements: {job_requirements}
- Responsibilities: {job_responsibilities}

Return ONLY english text as a single string.
Return ONLY the profile summary text as a single string, without any introductions like 'Here are a few options' or multiple versions. No additional explanations or JSON formatting.
"""

PROFILE_SUMMARY_NO_JOB_PROMPT = """Create a professional profile summary based on the candidate's background.

Candidate Information:
{resume_data}

Write a compelling 3-4 sentence professional summary."""

RESUME_UPDATE_FULL_PROMPT = """Update the resume based on these instructions: {instructions}

Current resume: {resume_data}

Return ONLY the complete updated resume as valid JSON. Do not include any explanations, examples, or other text."""

# ... (existing prompts remain the same)

PROFILE_SUMMARY_CUSTOM_WITH_JOB_PROMPT = """Create a professional profile summary that aligns the candidate's experience with the job requirements.

Candidate Background:
- Experience: {experience}
- Skills: {skills}
- Education: {education}

Job Requirements:
- Title: {job_title}
- Key Requirements: {job_requirements}
- Responsibilities: {job_responsibilities}

Custom Instruction: {custom_instruction}

Return ONLY english text as a single string.
Return ONLY the profile summary text as a single string, without any introductions like 'Here are a few options' or multiple versions. No additional explanations or JSON formatting.
"""

PROFILE_SUMMARY_CUSTOM_NO_JOB_PROMPT = """Create a professional profile summary based on the candidate's background.

Candidate Information:
{resume_data}

Custom Instruction: {custom_instruction}

Write a compelling 3-4 sentence professional summary.
Return ONLY the profile summary text as a single string, without any additional text.
"""
