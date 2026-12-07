#!/usr/bin/env python3
"""
Generate layout.json for the Urban Mixed-Use Building seed data.
This script computes the exact floor areas to verify they sum to 1044.0 m² per above-ground floor.
"""

import json
from decimal import Decimal
from pathlib import Path


def mm2_to_sqm(w_mm, d_mm):
    """Convert mm x mm to square meters."""
    return Decimal(w_mm * d_mm) / Decimal(1_000_000)


# Core block spaces (repeated on G, 1, and floors 2-9)
core_spaces = [
    {"name": "Corridor (N)", "kind": "circ", "w": 15000, "d": 2000},
    {"name": "Corridor (S)", "kind": "circ", "w": 15000, "d": 2000},
    {"name": "Stair S1", "kind": "core", "w": 4000, "d": 7000},
    {"name": "Stair S2", "kind": "core", "w": 4000, "d": 7000},
    {"name": "Lift L1", "kind": "core", "w": 2250, "d": 2300},
    {"name": "Lift L2", "kind": "core", "w": 2250, "d": 2300},
    {"name": "Fire Lift L3", "kind": "core", "w": 2250, "d": 2400},
    {"name": "Lift Lobby", "kind": "circ", "w": 2500, "d": 7000},
    {"name": "Services Shaft", "kind": "service", "w": 2250, "d": 7000},
]

# Ground floor G own spaces
g_spaces = [
    {"name": "Retail Shop G1", "kind": "shop", "w": 10000, "d": 11900},
    {"name": "Entrance Lobby & Reception", "kind": "lobby", "w": 10000, "d": 11900},
    {"name": "Retail Shop G2", "kind": "shop", "w": 10000, "d": 11900},
    {"name": "Retail Shop G3", "kind": "shop", "w": 7500, "d": 9000},
    {"name": "Retail Shop G4", "kind": "shop", "w": 7500, "d": 9000},
    {"name": "Cafe / Restaurant G5", "kind": "shop", "w": 15000, "d": 11900},
    {"name": "Retail Shop G6", "kind": "shop", "w": 7500, "d": 6000},
    {"name": "Public Toilets", "kind": "bath", "w": 7500, "d": 5900},
    {"name": "Transformer / LT Room", "kind": "service", "w": 7500, "d": 5900},
    {"name": "Garbage & Store", "kind": "service", "w": 7500, "d": 6000},
    {"name": "Exit Passage West", "kind": "circ", "w": 7500, "d": 2000},
    {"name": "Exit Passage East", "kind": "circ", "w": 7500, "d": 2000},
]

# First floor 1 own spaces
floor1_spaces = [
    {"name": "Office Suite O1", "kind": "office", "w": 15000, "d": 11900},
    {"name": "Office Suite O2", "kind": "office", "w": 15000, "d": 11900},
    {"name": "Small Office O3", "kind": "office", "w": 7500, "d": 9000},
    {"name": "Small Office O4", "kind": "office", "w": 7500, "d": 9000},
    {"name": "Clinic / Office O5", "kind": "office", "w": 15000, "d": 11900},
    {"name": "Office O6", "kind": "office", "w": 7500, "d": 6000},
    {"name": "Toilets", "kind": "bath", "w": 7500, "d": 5900},
    {"name": "IT / Electrical Room", "kind": "service", "w": 7500, "d": 5900},
    {"name": "Pantry & Store", "kind": "service", "w": 7500, "d": 6000},
    {"name": "Exit Passage West", "kind": "circ", "w": 7500, "d": 2000},
    {"name": "Exit Passage East", "kind": "circ", "w": 7500, "d": 2000},
]

# Residential apartment rooms (3 BHK - 11 rooms, 178.5 m²)
apt_3bhk_rooms = [
    {"name": "Living / Dining", "kind": "living", "w": 6500, "d": 5500},
    {"name": "Dining", "kind": "living", "w": 6500, "d": 2500},
    {"name": "Master Bedroom", "kind": "bed", "w": 4500, "d": 5500},
    {"name": "Bedroom 2", "kind": "bed", "w": 4000, "d": 5500},
    {"name": "Bedroom 3", "kind": "bed", "w": 4500, "d": 3900},
    {"name": "Kitchen", "kind": "kitchen", "w": 4000, "d": 3900},
    {"name": "Foyer & Hall", "kind": "living", "w": 4000, "d": 3900},
    {"name": "Master Bath", "kind": "bath", "w": 3000, "d": 2500},
    {"name": "Walk-in Closet", "kind": "bath", "w": 3000, "d": 2500},
    {"name": "Bath 2", "kind": "bath", "w": 2500, "d": 2500},
    {"name": "Ventilation Shaft", "kind": "shaft", "w": 2500, "d": 3900},
]

# Residential apartment rooms (2 BHK - 7 rooms, 82.5 m²)
apt_2bhk_rooms = [
    {"name": "Living / Dining", "kind": "living", "w": 4500, "d": 4500},
    {"name": "Bedroom 1", "kind": "bed", "w": 4500, "d": 3500},
    {"name": "Bedroom 2", "kind": "bed", "w": 4500, "d": 3000},
    {"name": "Kitchen", "kind": "kitchen", "w": 3000, "d": 3000},
    {"name": "Bath 1", "kind": "bath", "w": 3000, "d": 2500},
    {"name": "Bath 2", "kind": "bath", "w": 3000, "d": 3000},
    {"name": "Foyer", "kind": "living", "w": 3000, "d": 2500},
]

# Basement B1 spaces
b1_spaces = [
    {"name": "Domestic UG Water Tank", "kind": "service", "w": 10500, "d": 4500},
    {"name": "Fire Water Tank", "kind": "service", "w": 12500, "d": 4500},
    {"name": "Pump Room", "kind": "service", "w": 2500, "d": 4500},
    {"name": "EV / LT Panel Room", "kind": "service", "w": 2500, "d": 9700},
    {"name": "Ramp (1:8, 6000 wide)", "kind": "circ", "w": 6000, "d": 27600},
    {"name": "Ramp Landing", "kind": "circ", "w": 6000, "d": 3900},
    {"name": "Stair S1", "kind": "core", "w": 4000, "d": 7000},
    {"name": "Stair S2", "kind": "core", "w": 4000, "d": 7000},
    {"name": "Lifts L1-L3", "kind": "core", "w": 2250, "d": 7000},
    {"name": "Lift Lobby", "kind": "circ", "w": 2500, "d": 7000},
    {"name": "Services Shaft", "kind": "service", "w": 2250, "d": 7000},
]

# Parking bays
parking_bays = [
    # Bay number, type, width, length
    *( (i, "STD", 2500, 5500) for i in range(1, 6) ),      # 1-5 STD
    *( (i, "EV", 2500, 5500) for i in range(6, 10) ),       # 6-9 EV
    *( (i, "ACC", 3600, 5500) for i in range(10, 12) ),     # 10-11 ACC
    *( (i, "STD", 2500, 5500) for i in range(12, 15) ),     # 12-14 STD
    *( (i, "STD", 2500, 5500) for i in range(15, 26) ),     # 15-25 STD
]


def compute_floor_area(spaces):
    """Compute total area in m² for a list of space dicts."""
    return sum(mm2_to_sqm(s["w"], s["d"]) for s in spaces)


# Verify areas
core_area = compute_floor_area(core_spaces)
g_area = compute_floor_area(g_spaces)
f1_area = compute_floor_area(floor1_spaces)
apt_3bhk_area = compute_floor_area(apt_3bhk_rooms)
apt_2bhk_area = compute_floor_area(apt_2bhk_rooms)
b1_area = compute_floor_area(b1_spaces)

print(f"Core area: {core_area} m²")
print(f"Ground floor own area: {g_area} m²")
print(f"Ground floor total: {g_area + core_area} m²")
print(f"First floor own area: {f1_area} m²")
print(f"First floor total: {f1_area + core_area} m²")
print(f"3 BHK apartment area: {apt_3bhk_area} m²")
print(f"2 BHK apartment area: {apt_2bhk_area} m²")
print(f"Residential floor total (4×3BHK + 2×2BHK + core): {4*apt_3bhk_area + 2*apt_2bhk_area + core_area} m²")
print(f"Basement B1 area: {b1_area} m²")

# Build residential floor spaces (apartments A-F)
residential_spaces = []
for unit in ['A', 'B', 'C', 'D']:  # 3 BHK apartments
    for room in apt_3bhk_rooms:
        residential_spaces.append({
            "name": room["name"],
            "kind": room["kind"],
            "unit": unit,
            "w": room["w"],
            "d": room["d"],
        })
for unit in ['E', 'F']:  # 2 BHK apartments
    for room in apt_2bhk_rooms:
        residential_spaces.append({
            "name": room["name"],
            "kind": room["kind"],
            "unit": unit,
            "w": room["w"],
            "d": room["d"],
        })

# Verify residential floor count and area
res_area = compute_floor_area(residential_spaces)
print(f"Residential own spaces count: {len(residential_spaces)}")
print(f"Residential own area: {res_area} m²")
print(f"Residential floor total (with core): {res_area + core_area} m²")

# Build complete layout
layout = {
    "plot": {"w": 40000, "d": 45000},
    "floors": [
        {
            "code": "B1",
            "name": "Basement",
            "use": "PARKING",
            "level": -3600,
            "height": 3600,
            "spaces": [{"name": s["name"], "kind": s["kind"], "w": s["w"], "d": s["d"]} for s in b1_spaces]
        },
        {
            "code": "G",
            "name": "Ground Floor",
            "use": "COMMERCIAL",
            "level": 0,
            "height": 4200,
            "spaces": [
                *[{"name": s["name"], "kind": s["kind"], "w": s["w"], "d": s["d"]} for s in g_spaces],
                *[{"name": s["name"], "kind": s["kind"], "w": s["w"], "d": s["d"]} for s in core_spaces],
            ]
        },
        {
            "code": "1",
            "name": "First Floor",
            "use": "COMMERCIAL",
            "level": 4200,
            "height": 3600,
            "spaces": [
                *[{"name": s["name"], "kind": s["kind"], "w": s["w"], "d": s["d"]} for s in floor1_spaces],
                *[{"name": s["name"], "kind": s["kind"], "w": s["w"], "d": s["d"]} for s in core_spaces],
            ]
        },
        *[
            {
                "code": str(floor_num),
                "name": f"Residential Floor {floor_num}",
                "use": "RESIDENTIAL",
                "level": 4200 + 3600 + (floor_num - 2) * 3200,
                "height": 3200,
                "spaces": [
                    *[{"name": s["name"], "kind": s["kind"], "unit": s["unit"], "w": s["w"], "d": s["d"]} for s in residential_spaces],
                    *[{"name": s["name"], "kind": s["kind"], "w": s["w"], "d": s["d"]} for s in core_spaces],
                ]
            }
            for floor_num in range(2, 10)  # floors 2-9
        ],
    ],
    "parking": [
        {"no": no, "type": typ, "w": w, "l": l}
        for no, typ, w, l in parking_bays
    ],
}

# Write JSON
output_path = str(Path(__file__).resolve().parent / "building" / "data" / "layout.json")
with open(output_path, 'w', encoding='utf-8') as f:
    json.dump(layout, f, indent=2)

print(f"\nLayout written to {output_path}")

# Final verification
total_spaces = (
    len(b1_spaces) +                    # B1: 11
    len(g_spaces) + len(core_spaces) +  # G: 12 + 9 = 21
    len(floor1_spaces) + len(core_spaces) +  # 1: 11 + 9 = 20
    8 * (len(residential_spaces) + len(core_spaces))  # floors 2-9
)
# 58 residential + 9 core = 67 per floor; 11 + 21 + 20 + 8 * 67 = 588

residential_per_floor = len(residential_spaces) + len(core_spaces)
print(f"\nResidential spaces per floor: {len(residential_spaces)} own + {len(core_spaces)} core = {residential_per_floor}")
total_spaces = 11 + 21 + 20 + 8 * residential_per_floor
print(f"Total spaces: {total_spaces}")
print(f"Expected: 588")

# Verify each above-ground floor is 1044 m²
for floor in layout["floors"]:
    if floor["code"] not in ("B1",):
        area = sum(mm2_to_sqm(s["w"], s["d"]) for s in floor["spaces"])
        print(f"Floor {floor['code']}: {area} m² (expected 1044.0)")