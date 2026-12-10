"""Real Execution Experiment: Jev-Lite Governance + Vedic Astrology.

Routes a real LifePredictor execution through Jev-Lite governance.
Shows: classification → governance decision → actual astrology execution → audit trail.
"""

from datetime import datetime
from jev_lite import JevLiteController
from vedic_astrology import BirthChart, LifePredictor

# --- Step 1: Create a real birth chart ---
chart = BirthChart()
birth_chart = chart.generate_chart(
    birth_datetime=datetime(1990, 1, 15, 10, 30),
    latitude=28.6139,   # Delhi
    longitude=77.2090,
    place_name="Delhi"
)

# --- Step 2: Define a real astrology task ---
task = "career prediction for a client born in Delhi"

# --- Step 3: Run Jev-Lite governance ---
controller = JevLiteController()
gov_result = controller.run(task_description=task)

decision = gov_result["decision"]
classification = gov_result["classification"]
audit_entry = gov_result["audit_entry"]

print("=" * 70)
print("JEV-LITE GOVERNANCE DECISION")
print("=" * 70)
print(f"Task: {task}")
print(f"Risk: {decision.risk}")
print(f"Reasons: {', '.join(decision.reasons)}")
print(f"Reviewer Required: {decision.reviewer_required}")
print(f"Reviewer Class: {decision.reviewer_class.value}")
print(f"Max Fix Rounds: {decision.max_fix_rounds}")
print(f"Paid Authorized: {decision.paid_model_allowed}")
print(f"Run ID: {audit_entry['run_id']}")
print(f"Audit Status: {audit_entry['final_status']}")
print()

# --- Step 4: Execute the actual astrology feature ---
life_predictor = LifePredictor()
prediction = life_predictor.predict_career(birth_chart)

print("=" * 70)
print("ACTUAL ASTROLOGY EXECUTION RESULT")
print("=" * 70)
print(f"Area: {prediction.area}")
print(f"Overall: {prediction.overall}")
print(f"Score: {prediction.score}/100")
print(f"Analysis: {'; '.join(prediction.analysis)}")
print(f"Strengths: {'; '.join(prediction.strengths)}")
print(f"Challenges: {'; '.join(prediction.challenges)}")
print(f"Remedies: {'; '.join(prediction.remedies)}")
print()

# --- Step 5: Complete the governance round ---
complete = controller.complete_round(passed=True, note="Career prediction executed successfully")
print("=" * 70)
print("GOVERNANCE ROUND COMPLETION")
print("=" * 70)
print(f"Round: {complete['round']}")
print(f"Passed: {complete['passed']}")
print(f"Can Retry: {complete['can_retry']}")
print(f"Escalation: {complete['escalation']['escalation']}")
print(f"Retry Status: {complete['retry_status']}")
print()

# --- Step 6: Full audit log ---
print("=" * 70)
print("FULL AUDIT LOG")
print("=" * 70)
print(controller.get_audit_log())

print("\n✅ REAL EXECUTION COMPLETE — Jev-Lite governed Vedic Astrology execution.")
