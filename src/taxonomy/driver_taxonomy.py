"""Industrial Valve Demand Driver Taxonomy (Categories A-I).

Defines structured external drivers, economic/operational transmission mechanisms,
exposed industries, relevant valve applications, technically supported valve families,
expected lag ranges, and known limitations.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
import pandas as pd


@dataclass(frozen=True)
class DemandDriverCategory:
    driver_id: str
    category_code: str
    category_name: str
    subcategory: str
    transmission_mechanism: str
    exposed_industries: tuple[str, ...]
    valve_applications: tuple[str, ...]
    supported_valve_families: tuple[str, ...]
    expected_direction: str  # POSITIVE, NEGATIVE, MIXED, UNCERTAIN
    expected_lag_months: str
    limitations: str


INDUSTRIAL_DRIVER_TAXONOMY: list[DemandDriverCategory] = [
    DemandDriverCategory(
        driver_id="DRV-A1",
        category_code="A",
        category_name="Industrial Manufacturing & Production",
        subcategory="Industrial Production, Capacity Utilisation & Plant Modernisation",
        transmission_mechanism=(
            "Higher capacity utilisation and industrial output trigger debottlenecking capex, "
            "process-control upgrades, and MRO valve replacements."
        ),
        exposed_industries=("Discrete Manufacturing", "Process Manufacturing", "Machinery & Equipment"),
        valve_applications=("Process isolation", "Flow modulation", "Utility steam & air control"),
        supported_valve_families=("Ball", "Butterfly", "Control", "Check"),
        expected_direction="POSITIVE",
        expected_lag_months="1-6 months (MRO) / 6-18 months (Capex)",
        limitations="Aggregate Industrial Production Index (INDPRO) conflates non-valve-intensive sectors with process manufacturing.",
    ),
    DemandDriverCategory(
        driver_id="DRV-B1",
        category_code="B",
        category_name="Energy & Natural Resources",
        subcategory="Oil, Gas, LNG, Refining & Pipeline Infrastructure",
        transmission_mechanism=(
            "Global aggregate demand shocks or upstream/midstream FIDs drive pipeline, "
            "refinery, and LNG terminal construction; precautionary oil supply shocks can delay downstream capex."
        ),
        exposed_industries=("Oil & Gas Upstream", "Midstream Pipelines", "Refining & LNG"),
        valve_applications=("High-pressure pipeline isolation", "Emergency shutdown (ESD)", "Cryogenic LNG service"),
        supported_valve_families=("Gate", "Ball", "Butterfly", "Safety", "Check"),
        expected_direction="MIXED",
        expected_lag_months="6-24 months (Project FID to valve delivery)",
        limitations="Raw Brent/WTI price changes confound supply vs demand shocks (Kilian 2009).",
    ),
    DemandDriverCategory(
        driver_id="DRV-B2",
        category_code="B",
        category_name="Energy & Natural Resources",
        subcategory="Power Generation, Hydrogen & Carbon Capture",
        transmission_mechanism=(
            "Grid expansion, thermal/nuclear maintenance, and clean-hydrogen/CCUS projects "
            "require high-temperature, high-pressure, and corrosion-resistant flow control."
        ),
        exposed_industries=("Power Generation", "Clean Hydrogen", "CCUS"),
        valve_applications=("Boiler feedwater", "Steam turbine bypass", "CO2 compression & injection"),
        supported_valve_families=("Control", "Safety", "Gate", "Check"),
        expected_direction="POSITIVE",
        expected_lag_months="9-24 months",
        limitations="Clean-hydrogen/CCUS announcements frequently experience FID delays or cancellations.",
    ),
    DemandDriverCategory(
        driver_id="DRV-C1",
        category_code="C",
        category_name="Water & Environmental Infrastructure",
        subcategory="Water Supply, Wastewater Treatment & Desalination",
        transmission_mechanism=(
            "Municipal water capex, drought-driven desalination, and environmental compliance "
            "mandates drive large-diameter isolation and flow-control procurement."
        ),
        exposed_industries=("Municipal Water", "Wastewater Treatment", "Desalination"),
        valve_applications=("Large-diameter water mains", "Sludge & chemical dosing", "RO membrane isolation"),
        supported_valve_families=("Butterfly", "Gate", "Check", "Control"),
        expected_direction="POSITIVE",
        expected_lag_months="6-18 months (Tender award to shipment)",
        limitations="Public budget approvals and EPC tender cycles create long, variable lags.",
    ),
    DemandDriverCategory(
        driver_id="DRV-D1",
        category_code="D",
        category_name="Process Industries",
        subcategory="Chemicals, Petrochemicals, Pharma, Food & Semiconductors",
        transmission_mechanism=(
            "Process plant expansions and sanitary/high-purity line additions require "
            "lined, corrosion-resistant, or sanitary actuated valves."
        ),
        exposed_industries=("Chemicals & Petrochemicals", "Pharmaceuticals", "Food & Beverage", "Semiconductors"),
        valve_applications=("Corrosive chemical handling", "Sanitary CIP/SIP", "Ultra-pure water & gas"),
        supported_valve_families=("Butterfly", "Ball", "Control", "Safety"),
        expected_direction="POSITIVE",
        expected_lag_months="3-12 months",
        limitations="Sub-industry mix (e.g., sanitary vs heavy chemical) requires Bray ERP valve_type/material granularity.",
    ),
    DemandDriverCategory(
        driver_id="DRV-E1",
        category_code="E",
        category_name="Construction & Public Infrastructure",
        subcategory="Government Infrastructure Spending & Industrial Parks",
        transmission_mechanism=(
            "Public capital expenditure crowds in private construction and industrial utility "
            "networks (district cooling, HVAC, water distribution)."
        ),
        exposed_industries=("Public Works", "Commercial HVAC", "Industrial Construction"),
        valve_applications=("Chilled/hot water balancing", "Fire protection", "District energy"),
        supported_valve_families=("Butterfly", "Ball", "Check", "Control"),
        expected_direction="POSITIVE",
        expected_lag_months="6-18 months",
        limitations="Construction spending series include non-piping civil works (roads/bridges).",
    ),
    DemandDriverCategory(
        driver_id="DRV-F1",
        category_code="F",
        category_name="Government Policy & Regulation",
        subcategory="Import Tariffs, Sanctions, Subsidies & Emissions Rules",
        transmission_mechanism=(
            "Tariffs raise landed import costs (complete pass-through per Amiti et al. 2019), "
            "inducing stockpiling before effective dates, supplier substitution, or demand contraction."
        ),
        exposed_industries=("Industrial Distributors", "EPC Contractors", "Cross-Border OEMs"),
        valve_applications=("Imported commodity valves", "Domestic-content compliant projects"),
        supported_valve_families=("Gate", "Ball", "Butterfly", "Check"),
        expected_direction="MIXED",
        expected_lag_months="-2 to +6 months (Anticipation + post-enactment shift)",
        limitations="Anticipation/front-loading can create temporary spikes followed by post-tariff troughs.",
    ),
    DemandDriverCategory(
        driver_id="DRV-G1",
        category_code="G",
        category_name="Global Trade & Supply Chains",
        subcategory="Supplier Disruptions, Port Congestion & Alloy Shortages",
        transmission_mechanism=(
            "Upstream disruptions propagate through input-output networks (Carvalho et al. 2021), "
            "delaying shipments, shifting orders to backup suppliers, and inflating lead times."
        ),
        exposed_industries=("Global Valve Supply Chain", "Steel & Nickel Alloys", "Maritime Logistics"),
        valve_applications=("Castings & forgings", "Actuator electronics", "Imported subassemblies"),
        supported_valve_families=("Gate", "Ball", "Butterfly", "Control", "Safety", "Check"),
        expected_direction="MIXED",
        expected_lag_months="0-6 months",
        limitations="Order cancellations vs supplier-substitution spikes can offset in aggregate data.",
    ),
    DemandDriverCategory(
        driver_id="DRV-H1",
        category_code="H",
        category_name="Installed-Base & Maintenance Demand",
        subcategory="Scheduled Plant Turnarounds, MRO & Retrofits",
        transmission_mechanism=(
            "Aging installed bases and scheduled refinery/chemical turnarounds generate recurring "
            "replacement, spare-parts, and actuator-retrofit orders independent of greenfield capex."
        ),
        exposed_industries=("Refining", "Chemicals", "Power Generation", "Pulp & Paper"),
        valve_applications=("Turnaround replacement", "Fugitive-emissions packing/seal upgrades", "Safety relief recertification"),
        supported_valve_families=("Safety", "Control", "Gate", "Ball", "Butterfly"),
        expected_direction="POSITIVE",
        expected_lag_months="1-4 months (Turnaround planning window)",
        limitations="Requires Bray ERP MRO-vs-project flag for direct empirical separation.",
    ),
]


def get_taxonomy_dataframe() -> pd.DataFrame:
    rows = []
    for d in INDUSTRIAL_DRIVER_TAXONOMY:
        rec = asdict(d)
        rec["exposed_industries"] = "; ".join(d.exposed_industries)
        rec["valve_applications"] = "; ".join(d.valve_applications)
        rec["supported_valve_families"] = "; ".join(d.supported_valve_families)
        rows.append(rec)
    return pd.DataFrame(rows)


def export_taxonomy_parquet(out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df = get_taxonomy_dataframe()
    df.to_parquet(out_path, index=False)
    return out_path
