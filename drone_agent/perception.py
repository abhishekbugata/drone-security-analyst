"""Turns a frame into structured detections. Captioning is pluggable."""
import re

from .models import Detection, Frame

LABELS = {
    "vehicle": ["truck", "pickup", "van", "car", "sedan", "suv", "motorcycle", "bicycle"],
    "person": ["person", "man", "woman", "people", "intruder", "worker", "courier"],
    "animal": ["dog", "cat", "deer"],
    "hazard": ["fire", "smoke", "flames", "broken fence", "open gate", "water leak"],
}
COLORS = ["blue", "red", "white", "black", "silver", "grey", "green", "yellow"]
MAKES = ["ford f150", "toyota", "honda", "tesla", "fedex", "ups", "amazon"]
ACTIONS = ["loitering", "standing", "walking", "running", "climbing", "parked",
           "entering", "leaving", "carrying", "peering"]
NEGATION = re.compile(r"\b(no|without)\s+(\w+\s+){0,2}$")


def _has(word: str, text: str):
    """Whole-word match (optional plural) that is not negated ('no person')."""
    for m in re.finditer(rf"\b{re.escape(word)}(s|es)?\b", text):
        if not NEGATION.search(text[: m.start()]):
            return m
    return None


def parse_description(description: str) -> list[Detection]:
    found = {}
    # Split into clauses so colours and actions bind to the right object.
    for clause in re.split(r"[,;.]| and | while | near a | beside a ", description.lower()):
        for category, words in LABELS.items():
            for word in words:
                m = _has(word, clause)
                if not m:
                    continue
                label = {"man": "person", "woman": "person", "people": "person",
                         "intruder": "person", "worker": "person", "courier": "person",
                         "pickup": "truck", "sedan": "car", "flames": "fire"}.get(word, word)
                color = make = None
                if category == "vehicle":
                    before = clause[: m.start()]
                    color = next((c for c in COLORS if _has(c, before)), None)
                    make = next((x for x in MAKES if _has(x, clause)), None)
                    if make == "ford f150":
                        label = "truck"
                actions = tuple(a for a in ACTIONS if _has(a, clause))
                found[(label, color, make)] = Detection(category, label, color, make, actions)
        # "Ford F150" with no body type still means a truck
        if _has("ford f150", clause) and not any(k[2] == "ford f150" for k in found):
            color = next((c for c in COLORS if _has(c, clause)), None)
            found[("truck", color, "ford f150")] = Detection("vehicle", "truck", color, "ford f150")
    return list(found.values())


class SimulatedVLM:
    """Default backend: the simulated frame already carries its description."""

    def describe(self, frame: Frame) -> str:
        return frame.description


class BlipVLM:
    """Optional real captioner (needs transformers, torch, pillow). Not run in CI."""

    def __init__(self, model="Salesforce/blip-image-captioning-base"):
        from transformers import BlipForConditionalGeneration, BlipProcessor
        self.processor = BlipProcessor.from_pretrained(model)
        self.model = BlipForConditionalGeneration.from_pretrained(model)

    def describe(self, frame: Frame) -> str:
        if not frame.image_path:
            return frame.description
        from PIL import Image
        inputs = self.processor(Image.open(frame.image_path).convert("RGB"), return_tensors="pt")
        out = self.model.generate(**inputs, max_new_tokens=40)
        return self.processor.decode(out[0], skip_special_tokens=True)
