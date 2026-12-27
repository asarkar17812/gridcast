"""Prints the appliances' electricity use and the price that service.py holds for the app's table of costs at home.

    python app/api/appliances.py

The use comes from the lists of products with the ENERGY STAR label, which the U.S. government keeps up to date every day:
the middle product of each kind. New products without the label, and old ones, use more. Two have no such list:
- A space heater's 1,500 watts are what is printed on most of them.
- With the label, electric water heaters are heat pumps, which few homes have. So the water heater is the ordinary one that the
  U.S. Department of Energy compares them with: 3,437 kilowatt-hours a year for 55 gallons of hot water a day.
  https://www.energy.gov/cmei/femp/purchasing-energy-efficient-residential-water-heaters
"""
import json
import urllib.parse
import urllib.request
from statistics import median

LIST = "https://data.energystar.gov/resource/{}.json?{}"
# Con Edison's average monthly bills in New York City in 2025: https://www.coned.com/en/accounts-billing/your-bill/about-con-edisons-rates
# (the PDF "average-monthly-electric-bills"). Both hold the same fixed charge, so their difference is the price of the electricity.
BILLS = {280: 112.75, 600: 218.55}  # kilowatt-hours in the month: dollars


def products(name, **only):
    with urllib.request.urlopen(LIST.format(name, urllib.parse.urlencode({"$limit": 9000, **only})), timeout=60) as response:
        return json.load(response)


def middle(name, items, use, unit="watts"):
    print(f"{name}: {median(map(use, items)):.{2 if unit != 'watts' else 1}f} {unit}, the middle of {len(items)}")


def main():
    middle("Window air conditioner, about 8,000 BTU",
           [item for item in products("5xn2-dv4h", type="Window") if 7500 <= float(item["cooling_capacity_btu_hour"]) <= 8500],
           lambda item: float(item["cooling_capacity_btu_hour"]) / float(item["combined_energy_efficiency_ratio_ceer"]))
    middle("Refrigerator with the freezer on top, day and night", products("p5st-her9", type="Top Freezer", compact="No"),
           lambda item: 1000 * float(item["annual_energy_use_kwh_yr"]) / 365 / 24)
    middle("TV, 55 inches",
           [item for item in products("pd96-rr3d") if 54 <= float(item["diagonal_viewable_screen_size_inches"]) <= 56],
           lambda item: float(item["reported_on_mode_power_per_the_federal_test_procedure_watts"]))
    # The labels count 295 loads a year for a washer, with its water heated by electricity, and 283 for a dryer.
    middle("Washer", products("bghd-e2wd"), lambda item: float(item["annual_energy_use_kwh_year"]) / 295, "kilowatt-hours a load")
    middle("Electric dryer", products("t9u7-4d2j", type="Electric"), lambda item: float(item["estimated_annual_energy_use_kwh_yr"]) / 283, "kilowatt-hours a load")
    middle("Desktop computer, on but idle", products("rxdj-2c88", type="Desktop"), lambda item: float(item["short_idle_watts"]))
    middle("Monitor, 24 inches",
           [item for item in products("qbg3-d468", display_type="Monitor") if "on_mode_power_watts" in item and 23 <= float(item["screen_size_inches"]) <= 25],
           lambda item: float(item["on_mode_power_watts"]))
    middle("Laptop, on but idle", products("rxdj-2c88", type="Notebook"), lambda item: float(item["short_idle_watts"]))
    (few, low), (many, high) = BILLS.items()
    print(f"A kilowatt-hour: {(high - low) / (many - few):.3f} dollars")


if __name__ == "__main__":
    main()
