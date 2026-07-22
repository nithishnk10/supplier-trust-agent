import json
from groq import Groq
from config import GROQ_API_KEY


class GroqService:

    def __init__(self):
        self.client = Groq(api_key=GROQ_API_KEY)

    def verify_company(self, company_name: str, company_data: dict):

      prompt = f"""
  You are an AI supplier verification expert.

  Company Name:
  {company_name}

  Website Title:
  {company_data.get("title", "")}

  Website Text:
  {company_data.get("text", "")[:3000]}

  Emails:
  {company_data.get("emails", [])}

  Phones:
  {company_data.get("phones", [])}

  Social Links:
  {company_data.get("social_links", [])}

  Return ONLY valid JSON in this format:

  {{
    "summary": "...",
    "industry": "...",
    "credibility": ["...", "..."],
    "missing_information": ["...", "..."],
    "trust_score": 0
  }}
  """

      response = self.client.chat.completions.create(
          model="llama-3.3-70b-versatile",
          messages=[
              {
                  "role": "user",
                  "content": prompt
              }
          ],
          temperature=0,
          response_format={"type": "json_object"},
      )

      result = json.loads(response.choices[0].message.content)

      return result