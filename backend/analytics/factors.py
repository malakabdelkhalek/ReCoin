"""
Weights and CO2 factors used when a material has none yet. An admin can change them in /admin/.

CO2: US EPA, WARM version 16 (December 2023), "Management Practices Chapters", Exhibit 2-2,
net recycling factor in metric tons CO2e per short ton. One short ton is 0.907185 t, so
  aluminium cans 9.13 -> 10.064   PET 1.04 -> 1.146   glass 0.28 -> 0.309
  corrugated containers 3.14 -> 3.461   mixed electronics 0.90 -> 0.992
These are American averages: the result is an estimate for Tunisia.
WARM has no factor for clothes and none for cooking oil:
  textile is left empty (weight counted, CO2 not counted);
  cooking oil uses the low end of a published range, 220 kg CO2e per 100 litres made into biodiesel.
Weights of one bottle or can are our own assumptions: weigh a few and correct them.
"""
from decimal import Decimal

from waste.models import Material
from .models import MaterialImpact

EPA = "US EPA WARM v16 (2023), Exhibit 2-2: "
ASSUMED = ". Weight per piece: ReCoin assumption"

# name: (kg per unit, kg CO2e avoided per kg, source)
DEFAULTS = {
    "Plastic Bottle": ("0.0300", "1.146", EPA + "PET" + ASSUMED),
    "Aluminum Can": ("0.0140", "10.064", EPA + "aluminium cans" + ASSUMED),
    "Glass Bottle": ("0.3500", "0.309", EPA + "glass" + ASSUMED),
    "Cardboard": ("1", "3.461", EPA + "corrugated containers"),
    "Electronics & Batteries": ("1", "0.992", EPA + "mixed electronics"),
    "Textile": ("1", None, "No official factor found: CO2 not counted"),
    "Used Oil": ("0.9200", "2.391", "Used cooking oil made into biodiesel: 220 kg CO2e per 100 litres, low end of the "
                                    "published range (Key International Policy Issues Regarding Used Cooking Oil, 2025)"),
}


def ensure_factors():
    """Give every material a line, without touching what an admin already changed."""
    for material in Material.objects.filter(impact__isnull=True):
        weight, co2, source = DEFAULTS.get(material.name, ("1" if material.unit == "kg" else None, None, ""))
        MaterialImpact.objects.get_or_create(material=material, defaults={
            "kg_per_unit": weight and Decimal(weight), "co2_per_kg": co2 and Decimal(co2), "source": source,
        })
