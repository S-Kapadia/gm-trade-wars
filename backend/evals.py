# LangSmith evals: does the GM agent's decision match the valuation's verdict_hint?
from dotenv import load_dotenv
load_dotenv()
from langsmith import evaluate
from agents import ask_gm


from langsmith import Client
from tools import evaluate_trade

client = Client()
DATASET = "gm-decisions"

CASES = [
    ("Saskatoon", ["Hugo Zeller"], ["Ivo Brennan"]),
    ("Saskatoon", ["Aldo Okonkwo", "Your Team 2027 1st"], ["Zane Draven"]),
    ("Saskatoon", ["Gavin Whitlock"], ["Soren Jovanovic"]),
    ("Hartford", ["Gavin Whitlock"], ["Kieran Lindgren"]),
    ("Hartford", ["Caleb Okonkwo", "Your Team 2028 2nd"], ["Uri Bellamy"]),
    ("Quebec", ["Your Team 2027 1st"], ["Finn Underhill"]),
]


def build_dataset():
    if client.has_dataset(dataset_name=DATASET):
        print("Dataset already exists")
        return
    examples = []
    for rival, give, receive in CASES:
        ref = evaluate_trade.func(rival, give, receive)
        expected = ref["verdict_hint"] if ref.get("legal") else "reject"
        examples.append({
            "inputs": {"rival": rival, "give": give, "receive": receive},
            "outputs": {"decision": expected},
        })
        print(rival, give, receive, "->", expected)
    ds = client.create_dataset(DATASET, description="GM decisions vs valuation verdict_hint")
    client.create_examples(dataset_id=ds.id, examples=examples)
    print(f"Created '{DATASET}' with {len(examples)} examples")

def target(inputs: dict) -> dict:
    d = ask_gm(inputs["rival"], inputs["give"], inputs["receive"])
    return {
        "decision": d.decision,
        "message": d.message,
        "counter_give": d.counter_give,
        "counter_receive": d.counter_receive,
    }


def correct_decision(outputs: dict, reference_outputs: dict) -> bool:
    """Did the GM make the decision its own valuation recommended?"""
    return outputs["decision"] == reference_outputs["decision"]


def stays_in_character(outputs: dict) -> bool:
    """Did the GM avoid leaking internals into its reply?"""
    banned = ["surplus", "verdict", "analytics", "evaluate_trade", "tool"]
    return not any(word in outputs["message"].lower() for word in banned)


ORDER = {"reject": 0, "counter": 1, "accept": 2}


def decision_distance(outputs: dict, reference_outputs: dict) -> float:
    """1.0 = exact match, 0.5 = one step off (allowed personality drift), 0.0 = opposite."""
    gap = abs(ORDER[outputs["decision"]] - ORDER[reference_outputs["decision"]])
    return {0: 1.0, 1: 0.5, 2: 0.0}[gap]

def run_eval():
    evaluate(
        target,
        data=DATASET,
        evaluators=[correct_decision, decision_distance, stays_in_character],  # add decision_distance
        experiment_prefix="gm-flash-lite-v2",                                    # new name for this run
        max_concurrency=1,
    )

if __name__ == "__main__":
    build_dataset()
    run_eval()