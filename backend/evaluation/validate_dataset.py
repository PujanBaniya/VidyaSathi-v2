
import json
from pathlib import Path
from collections import Counter

DATASET_PATH = Path(__file__).with_name("questions.json")

with open(DATASET_PATH, "r", encoding="utf-8") as file:
    dataset = json.load(file)

questions = dataset["questions"]

ids = [q["id"] for q in questions]
subjects = Counter(q["subject"] for q in questions)

print("=" * 50)
print("VIDYASATHI EVALUATION DATASET VALIDATION")
print("=" * 50)

assert len(ids) == len(set(ids)), "Duplicate question IDs found!"

for question in questions:
    assert question.get("id"), "Missing question ID"
    assert question.get("question"), "Missing question text"
    assert question.get("subject"), "Missing subject"
    assert isinstance(question.get("expected_sources"), list)
    assert isinstance(question.get("answerable"), bool)

print(f"Total questions: {len(questions)}")

for subject, count in subjects.items():
    print(f"{subject}: {count} questions")

print("\nAnswerable questions:",
      sum(q["answerable"] for q in questions))

print("Unanswerable questions:",
      sum(not q["answerable"] for q in questions))

assert len(questions) == 30, "Expected 30 questions"
assert subjects["Computer Network"] == 15
assert subjects["Distributed System"] == 10
assert subjects["Energy Environment and Society"] == 5

print("\nSUCCESS: Dataset structure is valid.")
