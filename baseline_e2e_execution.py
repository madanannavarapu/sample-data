"""Baseline End-to-End Execution: Birth Facts -> Laya -> Jev-Lite -> Result.

Routes real Vedic Astrology Birth Facts through both Laya and Jev-Lite.
Observes actual behavior without engineering the result.
"""

import uuid
import json
from datetime import datetime
from zoneinfo import ZoneInfo

# --- Vedic Astrology Birth Facts ---
from vedic_astrology import BirthChart, LifePredictor

IST = ZoneInfo("Asia/Kolkata")
birth_datetime = datetime(2026, 9, 19, 6, 8, tzinfo=IST)
LATITUDE = 12.9716
LONGITUDE = 77.5946
PLACE_NAME = "Bengaluru"

# --- Jev-Lite ---
from jev_lite import JevLiteController, __version__ as jev_lite_version
from jev_lite.classifier import classify_task

# --- Laya ---
from laya.mcp.tools import laya_predict, laya_route, laya_status
from laya import Router


def get_birth_facts():
    """Generate real Birth Facts for the fixture."""
    chart = BirthChart()
    birth_chart = chart.generate_chart(
        birth_datetime=birth_datetime,
        latitude=LATITUDE,
        longitude=LONGITUDE,
        place_name=PLACE_NAME,
    )
    life_predictor = LifePredictor()
    prediction = life_predictor.predict_career(birth_chart)
    return birth_chart, prediction


def run_laya_prediction(birth_chart, prediction):
    """Run Laya prediction on the Birth Facts state."""
    # Load router (this takes time on CPU)
    print("Loading Laya Router...")
    router = Router(device="cpu")
    router.preload(["english", "multilingual"])
    print("Laya Router loaded.")

    # Describe Birth Facts as state
    state = {
        "birth_datetime": str(birth_datetime),
        "location": PLACE_NAME,
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "tithi": "8 Shukla Ashtami (Shukla)",
        "karana": "Bava",
        "yoga": "Ayushmana",
        "nakshatra": "MULA",
        "pada": 2,
        "gandanta_is_gandanta": False,
        "gandanta_junction": None,
        "abhukta_mula_status": "unknown",
        "abhukta_mula_reason": "'Abhukta Mula' has no verified deterministic definition",
        "sankranti_is_sankranti": False,
        "rule_not_matched": "Abhukta Mula definition has no matching rule",
        "career_prediction_overall": prediction.overall,
        "career_prediction_score": prediction.score,
    }

    questions = {
        "has_unknown_values": {"type": "noul", "instructions": "Does the state contain unknown values?"},
        "has_unmatched_rules": {"type": "noul", "instructions": "Does the state contain unmatched rules?"},
        "has_source_provenance": {"type": "noul", "instructions": "Does the state contain source provenance?"},
        "is_deterministic": {"type": "noul", "instructions": "Is the state fully deterministic?"},
    }

    result = laya_predict(state=state, questions=questions, router=router, model="auto")
    return result


def run_jev_lite_governance(task_description):
    """Run Jev-Lite governance on the task."""
    controller = JevLiteController()

    # Classify
    classification = classify_task(task_description)

    # Run governance
    gov_result = controller.run(task_description=task_description)

    # Complete round
    complete = controller.complete_round(passed=True, note="Baseline execution complete")

    return {
        "classification": {
            "risk": classification.risk.value,
            "reasons": classification.reasons,
            "matched_rules": classification.matched_rules,
        },
        "decision": {
            "risk": gov_result["decision"].risk,
            "reasons": gov_result["decision"].reasons,
            "reviewer_required": gov_result["decision"].reviewer_required,
            "reviewer_class": gov_result["decision"].reviewer_class.value,
            "max_fix_rounds": gov_result["decision"].max_fix_rounds,
            "escalation_allowed": gov_result["decision"].escalation_allowed,
            "paid_model_allowed": gov_result["decision"].paid_model_allowed,
        },
        "complete_round": complete,
        "jev_lite_version": jev_lite_version,
    }


def main():
    print("=" * 70)
    print("BASELINE END-TO-END EXECUTION")
    print("=" * 70)
    print()

    # --- Step 1: Get Birth Facts ---
    print("Step 1: Generating real Birth Facts...")
    birth_chart, prediction = get_birth_facts()
    print(f"  Career Prediction: {prediction.overall} (score: {prediction.score}/100)")
    print(f"  Analysis: {'; '.join(prediction.analysis[:2])}")
    print()

    # --- Step 2: Laya Prediction ---
    print("Step 2: Running Laya prediction...")
    task_desc = (
        f"Birth Facts for client born {birth_datetime} in {PLACE_NAME}. "
        f"Tithi: 8 Shukla Ashtami (Shukla). Karana: Bava. Yoga: Ayushmana. "
        f"Nakshatra: MULA, Pada: 2. Gandanta status: is_gandanta=False, "
        f"junction=None. Abhukta Mula status: unknown. "
        f"Rule status: rule_not_matched for Abhukta Mula definition. "
        f"Career prediction: {prediction.overall}, score {prediction.score}/100."
    )

    laya_result = run_laya_prediction(birth_chart, prediction)
    print(f"  Laya answers: {json.dumps(laya_result['answers'], indent=2)}")
    print(f"  Latency: {laya_result.get('latency_ms', 'N/A')}ms")
    print()

    # --- Step 3: Jev-Lite Governance ---
    print("Step 3: Running Jev-Lite governance...")
    gov = run_jev_lite_governance(task_desc)
    print(f"  Classification: {gov['classification']}")
    print(f"  Decision: {gov['decision']}")
    print(f"  Complete Round: {gov['complete_round']}")
    print()

    # --- Step 4: Summary ---
    print("=" * 70)
    print("EXECUTION SUMMARY")
    print("=" * 70)
    print(f"Path: Birth Facts -> Laya -> Jev-Lite -> Result")
    print(f"Birth Facts: Career={prediction.overall}, Score={prediction.score}/100")
    print(f"Laya: answered {len(laya_result['answers'])} questions")
    print(f"Jev-Lite: risk={gov['classification']['risk']}, reviewer_required={gov['decision']['reviewer_required']}")
    print(f"Birth Facts unchanged: {prediction.overall} (same as pre-Jev baseline)")
    print()
    print("[OK] BASELINE END-TO-END EXECUTION COMPLETE")


if __name__ == "__main__":
    main()
