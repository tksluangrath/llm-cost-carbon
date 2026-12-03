"""data/models.json has 5-10 entries, each with a price, a source, and last_verified."""
import json
import re
from datetime import date, datetime
from pathlib import Path

MODELS_PATH = Path(__file__).parent.parent / "src" / "llm_cost_carbon" / "data" / "models.json"
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
REQUIRED_FIELDS = {
    "model",
    "usd_price_per_million_output_tokens",
    "price_source",
    "last_verified",
}


def load_models():
    return json.loads(MODELS_PATH.read_text())["models"]


def test_model_count_between_5_and_10():
    models = load_models()
    assert 5 <= len(models) <= 10


def test_every_model_has_required_fields():
    for m in load_models():
        missing = REQUIRED_FIELDS - m.keys()
        assert not missing, f"{m.get('model')} missing fields: {missing}"


def test_last_verified_is_a_valid_iso_date_not_in_the_future():
    today = date.today()
    for m in load_models():
        assert DATE_RE.match(m["last_verified"]), m["model"]
        parsed = datetime.strptime(m["last_verified"], "%Y-%m-%d").date()
        assert parsed <= today, f"{m['model']} last_verified is in the future"


def test_model_names_are_unique():
    models = load_models()
    names = [m["model"] for m in models]
    assert len(names) == len(set(names))


def test_price_is_positive():
    for m in load_models():
        assert m["usd_price_per_million_output_tokens"] > 0
