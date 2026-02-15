"""
LangExtract Chat Extraction Demo

Extracts structured information (topics, action items, sentiment, unanswered
questions) from a chat conversation between two users.
"""

from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

import langextract as lx
import textwrap

print("Starting LangExtract Chat Extraction Demo")

# ---------------------------------------------------------------------------
# 1. Sample chat conversation between two users
# ---------------------------------------------------------------------------
chat_transcript = textwrap.dedent("""\
    Alice: Hey Bob, did you get a chance to look at the Q3 report?
    Bob: Yeah, I skimmed through it this morning. The revenue numbers look solid but I'm worried about the churn rate.
    Alice: Same here. It jumped from 4% to 6.5% in just one quarter. We need to figure out why.
    Bob: I think it might be related to the pricing changes we made in July. A lot of customers complained on social media.
    Alice: That's a good point. Can you pull together a comparison of churn before and after the pricing update?
    Bob: Sure, I'll have that ready by Thursday.
    Alice: Perfect. Also, have we heard back from the design team about the new dashboard mockups?
    Bob: Not yet. I pinged them yesterday but no response.
    Alice: Let's set up a meeting with them for next week. I don't want that to slip.
    Bob: Agreed. I'll send out the invite today.
    Alice: One more thing - what's our budget for the customer retention campaign?
    Bob: I'm not sure, I'll need to check with finance on that.
    Alice: Ok let me know when you find out. I think we should prioritize this given the churn numbers.
    Bob: Absolutely. I'll make it a priority.
""")

print("\n1. Chat transcript loaded")

# ---------------------------------------------------------------------------
# 2. Define what to extract
# ---------------------------------------------------------------------------
prompt_description = textwrap.dedent("""\
    Extract the following from this chat conversation between two users:
    1. Discussion topics - the main subjects being discussed
    2. Action items - tasks that someone commits to doing
    3. Unanswered questions - questions asked that don't get a clear answer
    4. Sentiment/concerns - worries or strong opinions expressed

    Use exact text from the conversation for extraction_text.
    Use attributes to add context like who is responsible, deadlines, etc.
""")

# ---------------------------------------------------------------------------
# 3. Provide few-shot examples to guide the model
# ---------------------------------------------------------------------------
examples = [
    lx.data.ExampleData(
        text=textwrap.dedent("""\
            Sarah: Did you finish the migration script?
            Tom: Almost done, I'll wrap it up by end of day.
            Sarah: Great. Also, what's the status on the security audit?
            Tom: I haven't heard anything from the security team yet.
            Sarah: That's concerning. We can't launch without it.
        """),
        extractions=[
            lx.data.Extraction(
                extraction_class="topic",
                extraction_text="migration script",
                attributes={"context": "checking on progress"},
            ),
            lx.data.Extraction(
                extraction_class="action_item",
                extraction_text="I'll wrap it up by end of day",
                attributes={"responsible": "Tom", "deadline": "end of day"},
            ),
            lx.data.Extraction(
                extraction_class="topic",
                extraction_text="security audit",
                attributes={"context": "status check"},
            ),
            lx.data.Extraction(
                extraction_class="unanswered_question",
                extraction_text="what's the status on the security audit?",
                attributes={"asked_by": "Sarah", "reason": "no clear answer from security team"},
            ),
            lx.data.Extraction(
                extraction_class="sentiment",
                extraction_text="That's concerning. We can't launch without it.",
                attributes={"speaker": "Sarah", "feeling": "worried", "about": "security audit delay"},
            ),
        ],
    )
]

# ---------------------------------------------------------------------------
# 4. Run the extraction
# ---------------------------------------------------------------------------
print("Running extraction on chat transcript...")
print("=" * 60)

result = lx.extract(
    text_or_documents=chat_transcript,
    prompt_description=prompt_description,
    examples=examples,
    model_id="gemini-2.5-flash",
)


# ---------------------------------------------------------------------------
# 5. Print the results
# ---------------------------------------------------------------------------
print(f"\nFound {len(result.extractions)} extractions:\n")

for i, ext in enumerate(result.extractions, 1):
    print(f"  [{i}] {ext.extraction_class.upper()}")
    print(f"      Text: \"{ext.extraction_text}\"")
    if ext.attributes:
        for key, value in ext.attributes.items():
            print(f"      {key}: {value}")
    if ext.char_interval:
        print(f"      Position: chars {ext.char_interval.start_pos}-{ext.char_interval.end_pos}")
    print()

