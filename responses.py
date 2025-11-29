import json


def mock_llm_response(prompt: str) -> str:
    if "extract the following information" in prompt.lower():
        return json.dumps(
            {
                "name": "John Doe",
                "contact": {
                    "phone": "123-456-7890",
                    "email": "john.doe@email.com",
                    "location": "New York, NY",
                    "linkedin": "linkedin.com/in/johndoe",
                },
                "education": [
                    {
                        "degree": "Bachelor of Science in Computer Science",
                        "institution": "University of Example",
                        "year": "2020",
                        "gpa": "3.8",
                    }
                ],
                "experience": [
                    {
                        "title": "Software Engineer",
                        "company": "Tech Company Inc",
                        "duration": "2020-Present",
                        "location": "New York, NY",
                        "description": "Developed web applications using Python and JavaScript",
                    }
                ],
                "skills": ["Python", "JavaScript", "React", "Node.js"],
                "achievements": [
                    "Improved system performance by 30%",
                    "Led a team of 5 developers",
                ],
                "projects": [
                    {
                        "name": "E-commerce Platform",
                        "description": "Built a full-stack e-commerce application",
                        "technologies": ["React", "Node.js", "MongoDB"],
                    }
                ],
            },
            indent=2,
        )
    elif "extract the key requirements" in prompt.lower():
        return json.dumps(
            {
                "title": "Software Engineer",
                "requirements": [
                    "Python",
                    "JavaScript",
                    "React",
                    "3+ years experience",
                ],
                "responsibilities": [
                    "Develop web applications",
                    "Collaborate with team members",
                ],
                "keywords": ["Python", "JavaScript", "React", "Web Development"],
            },
            indent=2,
        )
    else:
        return json.dumps(
            {
                "name": "John Doe",
                "contact": {
                    "phone": "123-456-7890",
                    "email": "john.doe@email.com",
                    "location": "New York, NY",
                    "linkedin": "linkedin.com/in/johndoe",
                },
                "education": [
                    {
                        "degree": "Bachelor of Science in Computer Science",
                        "institution": "University of Example",
                        "year": "2020",
                        "gpa": "3.8",
                    }
                ],
                "experience": [
                    {
                        "title": "Senior Software Engineer",
                        "company": "Tech Company Inc",
                        "duration": "2020-Present",
                        "location": "New York, NY",
                        "description": "Developed scalable web applications using Python, JavaScript, and React. Led a team of 5 developers and improved system performance by 30%.",
                    }
                ],
                "skills": [
                    "Python",
                    "JavaScript",
                    "React",
                    "Node.js",
                    "MongoDB",
                    "AWS",
                ],
                "achievements": [
                    "Improved system performance by 30%",
                    "Led a team of 5 developers",
                    "Reduced server costs by 25%",
                ],
                "projects": [
                    {
                        "name": "E-commerce Platform",
                        "description": "Built a full-stack e-commerce application serving 10,000+ users",
                        "technologies": ["React", "Node.js", "MongoDB", "AWS"],
                    }
                ],
            },
            indent=2,
        )
