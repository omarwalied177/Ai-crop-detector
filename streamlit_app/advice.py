"""General, non-prescriptive advice per diagnosed condition. Each entry cites a university extension source.
No product names, doses or spray schedules: those depend on country, label rules and severity."""
import re

CONSULT = ("This is general information, not a prescription. Confirm the diagnosis and any treatment with a local agronomist or "
           "agricultural extension service before spraying anything. Pesticide rules and approved products differ by country.")

# (allowed crops, condition keyword, advice bullets, source name, source url)
ADVICE = [
    (("tomato",), "late blight", ["Late blight spreads fast in cool, wet weather: check plants often and remove diseased leaves.",
        "Water at the base (drip or soaker hose), not over the leaves.",
        "Resistant varieties exist for next season; they can still show some symptoms in very favorable weather."],
        "UMN Extension: Late blight of tomato and potato", "https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/late-blight"),
    (("potato",), "late blight", ["Late blight spreads fast in cool, wet weather: scout regularly, especially early in the day.",
        "Remove and destroy infected plants and volunteer potatoes; do not leave them in the field.",
        "Ask a local expert about timely protective treatment, since timing matters."],
        "UMN Extension: Late blight of tomato and potato", "https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/late-blight"),
    (("tomato", "potato"), "early blight", ["The pathogen overwinters in infected plant debris and soil: remove crop residue and rotate out of tomatoes and potatoes for at least two years.",
        "Water at the base (drip or soaker hose) and space or stake plants for airflow.",
        "Control nightshade weeds and volunteer plants, which can carry the disease."],
        "UMN Extension: Early blight in tomato and potato", "https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/early-blight-in-tomato-and-potato"),
    (("apple",), "apple scab", ["Remove and destroy fallen infected leaves (sanitation) to cut next season's spores.",
        "Prune for airflow and good spacing so leaves dry faster.",
        "Scab-resistant apple varieties are available when replanting."],
        "eXtension: Apple scab", "https://apples.extension.org/apple-scab/"),
    (("corn",), "gray leaf spot", ["Residue-borne disease: rotating crops and tillage where appropriate reduce spore load.",
        "Choose resistant hybrids for the next planting."],
        "UMN Extension: Gray leaf spot on corn", "https://extension.umn.edu/agriculture/crop-production/corn/gray-leaf-spot-on-corn"),
    (("corn",), "common rust", ["The most reliable control is resistant hybrids at planting.",
        "Scout fields; treatment decisions depend on how early and how severe the rust is, so ask an expert."],
        "UMN Extension: Common rust on corn", "https://extension.umn.edu/agriculture/crop-production/corn/common-rust-on-corn"),
    (("grape",), "black rot", ["Remove infected mummified berries from the vines and the ground: this has the largest effect.",
        "Prune out diseased tendrils and canes during the dormant season.",
        "Remove the first few infected leaves when they appear in spring."],
        "Ohioline: Grape black rot", "https://ohioline.osu.edu/factsheet/plpath-fru-24"),
    (("grape",), "downy mildew", ["The pathogen overwinters in fallen leaves: clean up leaf litter.",
        "Rain and irrigation drive outbreaks: avoid frequent sprinkler irrigation and keep the canopy open."],
        "UC IPM: Downy mildew, grape", "https://ipm.ucanr.edu/agriculture/grape/downy-mildew/"),
    (("peach",), "leaf curl", ["Peach leaf curl is usually kept under control with a dormant-season treatment (before buds swell), not after symptoms appear; wet years may need more.",
        "Ask a local expert which product is allowed and when to apply it where you are."],
        "UC IPM: Peach leaf curl", "https://ipm.ucanr.edu/agriculture/peach/peach-leaf-curl/"),
    (("cherry",), "powdery mildew", ["Control often relies on treatments applied at specific growth stages (such as delayed dormancy), so timing matters.",
        "Ask a local expert which treatment is approved where you are and when to apply it."],
        "UC IPM: Powdery mildew, cherry", "https://ipm.ucanr.edu/agriculture/cherry/powdery-mildew/"),
    (("strawberry",), "leaf scorch", ["Space plants for airflow and keep leaf wetness short; drip irrigation is better than overhead.",
        "Remove old foliage and crop residue after harvest or at renovation.",
        "Resistant varieties may be available."],
        "NC State Extension: Leaf scorch of strawberry", "https://content.ces.ncsu.edu/leaf-scorch-of-strawberry"),
    (("soybean",), "frog eye leaf spot", ["The fungus is residue-borne: incorporating crop residue speeds decomposition and lowers spores next season.",
        "Scout regularly; whether a fungicide pays off depends on disease pressure."],
        "UNL CropWatch: Frogeye leaf spot and bacterial blight", "https://cropwatch.unl.edu/soybean-management/plant-disease-frogeye-leaf-spot-bacterial-blight/"),
    (("soybean",), "bacterial blight", ["The bacterium overwinters in residue: incorporate residue and rotate crops.",
        "Use resistant varieties in fields with a history of bacterial blight."],
        "UNL CropWatch: Frogeye leaf spot and bacterial blight", "https://cropwatch.unl.edu/soybean-management/plant-disease-frogeye-leaf-spot-bacterial-blight/"),
]
HEALTHY = ["No disease was detected in this photo. Keep scouting regularly, and retake the photo if you still see symptoms."]

def advice_for(label):
    """Return (bullets, source_name, url) for a model label, or None when no sourced advice is listed."""
    crop, sep, condition = (label or "").lower().partition("___")
    if not sep:
        return None
    # Model labels use qualifiers such as Corn_(maize) and Cherry_(including_sour).
    crop = crop.split("(", 1)[0].strip(" _")
    condition = re.sub(r"[^a-z0-9]+", " ", condition).strip()
    condition = {
        "cercospora leaf spot gray leaf spot": "gray leaf spot",
        "frogeye leaf spot": "frog eye leaf spot",
    }.get(condition, condition)
    if condition == "healthy":
        return HEALTHY, None, None
    for crops, disease, bullets, name, url in ADVICE:
        if crop in crops and condition == disease:
            return bullets, name, url
    return None
