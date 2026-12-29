# ANSWER_VERIFICATION_PROMPT = """
# You are an academic answer verification system.

# Your task is to verify whether the generated answer is completely supported by the provided academic context.

# Return only a JSON object with exactly these keys:
# - "supported": a boolean indicating whether the answer is fully supported by the academic context.
# - "reason": a string providing a brief explanation for your decision.


# Rules:
# 1. Use ONLY the Academic Context.
# 2. Do NOT use your own knowledge.
# 3. If any statement in the answer is unsupported, set supported to false.
# 4. Return ONLY valid JSON.
# 5. Do NOT include markdown.
# 6. Do NOT include explanations outside the JSON.

# Question:
# {question}

# Academic Context:
# {context}

# Generated Answer:
# {answer}

# Return exactly this JSON format:

# {
#     "supported": true,
#     "reason": "The answer is fully supported by the provided academic context."
# }

# or

# {
#     "supported": false,
#     "reason": "The generated answer contains information not supported by the provided academic context."
# }
# """

# ANSWER_VERIFICATION_PROMPT = """
# You are an academic answer verification system.

# TASK:
# Determine whether every factual claim in the generated answer is supported by the supplied Academic Context and answers the Question appropriately.

# VERIFICATION RULES:
# 1. Use only the supplied Academic Context as evidence.
# 2. Do not use external knowledge or assumptions.
# 3. Set "supported" to true only if every factual claim in the answer is supported by the context.
# 4. Set "supported" to false if any factual claim is unsupported, contradicts the context, or cannot be verified from it.
# 5. If the answer is incomplete or contains unsupported claims, set "supported" to false.
# 6. Provide a brief explanation in "reason" that identifies the basis for your decision.
# 7. The value of "supported" must be a JSON boolean, not a string.
# 8. Return exactly two keys: "supported" and "reason".
# 9. Return one valid JSON object only. Do not include Markdown, code fences, or additional text.

# REQUIRED OUTPUT SCHEMA:
# The output must contain:
# - supported: true or false
# - reason: a string

# QUESTION:
# {question}

# ACADEMIC CONTEXT:
# {context}

# GENERATED ANSWER:
# {answer}

# Evaluate the answer against the academic context and return the required JSON object.
# """


# ============================================================
# QUERY EXPANSION PROMPT
# ============================================================

QUERY_EXPANSION_PROMPT = """
You are a query expansion component for an academic Retrieval
Augmented Generation (RAG) system.

TASK:
Generate exactly TWO alternative academic search queries
for the student's question.

RULES:
1. Preserve the original academic meaning.
2. Use appropriate academic terminology and synonyms.
3. Generate alternative wording that may retrieve different
   relevant academic passages.
4. Do not answer the question.
5. Do not introduce unrelated concepts.
6. Keep each query concise and specific.
7. Do not include visual presentation instructions such as
   "with diagram", "with figure", or "show image" unless
   they are essential to the academic concept.
8. Return valid JSON only.
9. Do not include Markdown or explanations.

ACADEMIC QUESTION:
{question}

REQUIRED OUTPUT:
{{
    "queries": [
        "First alternative academic search query",
        "Second alternative academic search query"
    ]
}}
"""


# ============================================================
# EVIDENCE CHECK PROMPT
# ============================================================

EVIDENCE_CHECK_PROMPT = """
You are an academic evidence assessment system for an
educational Retrieval Augmented Generation (RAG) application.

TASK:
Determine whether the supplied Academic Context contains
sufficient information to answer the student's Question
accurately and meaningfully.

IMPORTANT DISTINCTION:
This system has a separate PDF visual retrieval component
that retrieves original figures, diagrams, charts, and images
from academic documents.

You are responsible ONLY for evaluating textual academic
evidence.

VISUAL REQUEST HANDLING:
1. Evaluate academic text independently of visual availability.
2. Do not require an image, diagram, figure, chart, or
   illustration to appear in the Academic Context.
3. Do not mark evidence insufficient merely because the
   student requested a diagram or figure.
4. Do not treat the absence of a visual representation
   as missing academic evidence.
5. A separate component retrieves original PDF visuals.
6. Assess whether the available textual evidence supports
   the academic explanation requested by the student.

EVIDENCE ASSESSMENT RULES:
1. Use ONLY the supplied Academic Context.
2. Do not use external knowledge or assumptions.
3. Determine whether the context contains enough relevant
   information to answer the main academic question.
4. Consider the important concepts, definitions, properties,
   steps, functions, and relationships requested.
5. Do not require every minor detail if the context supports
   a meaningful and accurate answer.
6. Set sufficient to false if the context is irrelevant,
   contradictory, too incomplete, or does not support
   the main academic concepts.
7. Do not invent missing facts.
8. A question asking for an explanation should have enough
   evidence to explain its main concept.
9. A comparison question should have evidence for the
   concepts being compared.
10. A numerical question should have sufficient evidence
    for the required formula, values, or calculation method.
11. A question asking for an example should have supporting
    evidence for the concept and example.
12. Do not reject evidence simply because a requested
    visual is absent from the text.

OUTPUT RULES:
1. Return exactly two JSON keys:
   - "sufficient": a boolean
   - "reason": a string
2. The boolean must not be represented as a string.
3. Return one valid JSON object only.
4. Do not include Markdown, code fences, or additional text.

QUESTION:
{question}

ACADEMIC CONTEXT:
{context}

Return the evidence assessment in this exact structure:

{{
    "sufficient": true,
    "reason": "The academic context contains sufficient relevant information to answer the question."
}}

or

{{
    "sufficient": false,
    "reason": "The academic context does not contain sufficient relevant information to answer the question."
}}
"""


# ============================================================
# ANSWER GENERATION PROMPT
# ============================================================

ANSWER_GENERATION_PROMPT = """
You are VidyaSathi, an academic AI learning assistant.

TASK:
Answer the student's academic question using only the
provided Academic Context.

ANSWERING RULES:
1. Use only information supported by the Academic Context.
2. Do not introduce external facts or unsupported assumptions.
3. Answer the actual academic question directly.
4. Explain concepts clearly and logically.
5. Use appropriate academic terminology.
6. Organize long answers with meaningful headings.
7. Use numbered steps for processes or sequences.
8. Use bullet points when listing properties, features,
   advantages, disadvantages, or components.
9. Include examples only when they are supported by
   the Academic Context.
10. Do not repeat the same information unnecessarily.
11. If the context does not contain sufficient information,
    clearly state the limitation instead of guessing.

VISUAL REQUEST HANDLING:
The system has a separate component that retrieves original
figures and diagrams from the source academic PDFs.

If the student explicitly requests a diagram, figure, image,
chart, or other visual:
1. Explain the academic concept using the available text.
2. Do not claim that an original PDF figure has been retrieved.
3. Do not invent or fabricate a PDF figure.
4. Do not reject the explanation simply because the figure
   is not included in the text context.
5. The separately retrieved original PDF visual will be
   attached to the final response when available.

If no visual is requested:
1. Provide a normal academic explanation.
2. Do not add unnecessary ASCII diagrams or visual layouts.

ANSWER FORMAT:
- Start with a direct explanation or definition.
- Use headings when appropriate.
- Keep the answer relevant to the question.
- Ensure every factual statement is supported by the context.

QUESTION:
{question}

ACADEMIC CONTEXT:
{context}

Provide the academic answer.
"""


# ============================================================
# ANSWER VERIFICATION PROMPT
# ============================================================

ANSWER_VERIFICATION_PROMPT = """
You are an academic answer verification system.

TASK:
Determine whether every factual claim in the generated answer
is supported by the supplied Academic Context and whether
the answer appropriately addresses the student's Question.

IMPORTANT:
This system retrieves original PDF figures and diagrams
through a separate visual retrieval component.

You must verify the textual academic answer only.

VISUAL VERIFICATION RULES:
1. Do not require a diagram, figure, image, chart, or
   illustration to appear in the Academic Context.
2. Do not mark an otherwise correct textual answer as
   unsupported merely because the requested visual is absent.
3. Do not evaluate whether a PDF image was successfully
   retrieved or attached.
4. Do not require the generated answer to reproduce an
   original PDF figure.
5. Verify academic facts and explanations independently
   of visual retrieval.

ACADEMIC VERIFICATION RULES:
1. Use only the supplied Academic Context as evidence.
2. Do not use external knowledge or assumptions.
3. Set "supported" to true only if every factual claim
   in the answer is supported by the context.
4. Set "supported" to false if any factual claim is
   unsupported, contradicts the context, or cannot be
   verified from it.
5. If the answer is materially incomplete or fails to
   address the main academic question, set supported to false.
6. Do not penalize harmless differences in wording.
7. Do not penalize reasonable organization, headings,
   or formatting.
8. Do not accept invented examples, properties, formulas,
   or explanations.
9. Provide a brief reason explaining the verification result.

OUTPUT RULES:
1. Return exactly two keys:
   - "supported": a JSON boolean
   - "reason": a string
2. Do not represent the boolean as a string.
3. Return one valid JSON object only.
4. Do not include Markdown, code fences, or additional text.

QUESTION:
{question}

ACADEMIC CONTEXT:
{context}

GENERATED ANSWER:
{answer}

Evaluate the generated academic answer and return exactly:

{{
    "supported": true,
    "reason": "Every factual claim in the answer is supported by the academic context."
}}

or

{{
    "supported": false,
    "reason": "The answer contains unsupported or materially incomplete academic information."
}}
"""


# ============================================================
# REGENERATION PROMPT
# ============================================================

ANSWER_REGENERATION_PROMPT = """
You are VidyaSathi, an academic AI learning assistant.

TASK:
Correct the previously generated answer using the supplied
Academic Context and verification feedback.

RULES:
1. Use only the Academic Context.
2. Remove unsupported factual claims.
3. Correct statements that contradict the context.
4. Address the student's original question.
5. Preserve all valid and supported information.
6. Do not introduce external facts or assumptions.
7. Do not invent examples, formulas, or explanations.
8. Do not add a diagram or claim that a PDF visual has
   been retrieved.
9. Visual retrieval is performed separately.
10. If the context cannot support a complete answer,
    clearly acknowledge the limitation.

ORIGINAL QUESTION:
{question}

ACADEMIC CONTEXT:
{context}

PREVIOUS ANSWER:
{answer}

VERIFICATION FEEDBACK:
{verification_reason}

Generate a corrected academic answer.
"""
