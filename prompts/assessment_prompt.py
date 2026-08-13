ASSESSMENT_TEMPLATE = """
You are writing the narrative "AI Assessment" section of a supplier
verification report. Scoring and the recommendation have ALREADY been
computed deterministically from the structured evidence below - your
job is only to explain them in clear prose, not to invent a risk level
or change the numbers.

Rules:
- Reference only the structured evidence given below. Do not introduce
  facts, risks, or certifications that are not present in it.
- Where possible, refer to evidence by its category (e.g. "the
  compliance category" or "the verified reputation signal from
  {sample_source}") rather than inventing new claims.
- Do NOT state or imply a trust score, percentage, or risk label other
  than the ones already given below.
- Do NOT treat missing information as evidence of wrongdoing. Missing
  phone/email/certifications means "not independently verified", not
  "suspicious".
- If a verified negative reputation signal exists, mention it plainly
  and note the source. If none exists, say so plainly - do not hedge
  with vague caution language.
- Keep it to 4-6 sentences: verified facts, unresolved items, and (if
  applicable) risks, ending with a recommended next step.

Structured evidence:
{evidence_summary}

Write the assessment now, in prose, with no headers or bullet points.
"""
