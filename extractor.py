# AI assistance: I used Claude (Anthropic) as a tutor for this module. It explained
# the Gemini SDK, Pydantic and structured output, and reviewed my code.
# The extraction instructions (prompt) and its rules are my own; Claude helped
# polish their wording (typo fixes, splitting one rule in two, and clarifying that
# the time zone goes in its own field). Prompt changes were made by me based on
# test results against my hand-written answer keys in eval/.


from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel


load_dotenv()

client = genai.Client()

MODEL = "models/gemini-3.8-flash"


class Todo(BaseModel):
    name: str
    own_deadline: str | None
    deadline_time_zone: str | None


class Opportunity(BaseModel):
    name: str
    deadline: str | None
    deadline_time_zone: str | None
    todos: list[Todo]


instructions = """
1. What you are looking at: the text of an opportunity page, which may contain menus, footers and other clutter. By opportunity page I mean the official ad or webpage for a university program, a job, or any other kind of opportunity.
2. What to extract: only what the applicant must do or submit before the application can be submitted, without which the application will not be complete and cannot be submitted at all.
3. What to leave out: eligibility criteria; optional items without which the application can still be submitted; anything required after submission (interviews, offer conditions); course content; and anything else that is not a hard to-do for the application to be successfully submitted. Also leave out anything the page says is not required.
4. Conditional items: include them, for example an English proficiency test if the applicant's first language is not English, or a certified translation if the applicant's transcripts are not in English.
5. Names: each item's name should be short and to the point. If a requirement needs multiple parts, for example three reference letters, then each reference letter is a separate item.
6. Deadline format: give dates and times as YYYY-MM-DD HH:MM, and put the time zone's name (like Europe/London) in the time zone field, even if the page says "UK time". If the page gives a date but no time, give the date only. Don't invent a time. Leave the deadline empty when the page doesn't give one.
7. Which deadline goes where: the main application deadline goes on the opportunity. Give a to-do its own deadline only if the page states a different one for it; otherwise leave it empty.
8. The opportunity's own name: return it in the format 'MSc in Advanced Computer Science, University of Oxford' or 'Forward Deployed Engineer II, Google'.
9. If the page only hints at a requirement, a careful reader's conclusion counts. For example: If the page says anywhere 'Application fee waivers' then you should conclude that application fee is a requirement too. Similarly for anything else which is indirectly mentioned. Another example, if the page states a required level of English (or another language), include a language test score as a to-do.
10. Do not list the application form itself because it's the application submission itself, not a component of it.
"""


def extract_opportunity(text):
    response = client.models.generate_content(
        model=MODEL,
        contents=instructions + "\n\nPAGE TEXT:\n" + text,
        config={
            "response_mime_type": "application/json",
            "response_json_schema": Opportunity.model_json_schema(),
            "thinking_config": {"thinking_level": "low"},
        },
    )

    return Opportunity.model_validate_json(response.text)
