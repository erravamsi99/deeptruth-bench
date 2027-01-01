import argparse
import csv
import random
from pathlib import Path
from typing import Tuple

from fpdf import FPDF
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from .schema import EvidencePair, FaultType, GroundTruthVDR, PlantedFault


def _write_pdf(path: Path, title: str, pages: list[Tuple[str, list[str]]]) -> None:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    for idx, (heading, lines) in enumerate(pages, start=1):
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 14)
        pdf.cell(0, 10, f"{title}  |  Page {idx}", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(0, 8, heading, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)
        pdf.set_font("Helvetica", "", 10)
        for line in lines:
            pdf.multi_cell(0, 6, line)
            pdf.ln(1)
    pdf.output(str(path))


def generate_vdr(
    output_dir: Path,
    vdr_id: str,
    seed: int = 42,
    is_clean_control: bool = False,
) -> GroundTruthVDR:
    rng = random.Random(seed)
    vdr_dir = output_dir / vdr_id
    vdr_dir.mkdir(parents=True, exist_ok=True)

    # Parameterized deal physics & unit economics
    true_cell_wh_kg = rng.choice([295, 310, 325])
    claimed_pack_wh_kg = (
        round(true_cell_wh_kg * 0.82, 1)
        if is_clean_control
        else round(true_cell_wh_kg * 1.55, 1)  # Violates cell-to-pack physical bound
    )

    contracted_electrolyte_usd_kwh = rng.choice([74.0, 79.0, 84.0])
    modeled_electrolyte_usd_kwh = (
        contracted_electrolyte_usd_kwh
        if is_clean_control
        else round(contracted_electrolyte_usd_kwh * 0.53, 2)  # Hidden BOM mismatch
    )

    annual_volume_mwh = rng.choice([500, 750, 1000])
    asp_usd_kwh = 145.0
    other_bom_usd_kwh = 38.0

    # 1. Generate engineering lab test log (cell_cycling_log.csv)
    csv_path = vdr_dir / "cell_cycling_log.csv"
    with csv_path.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["cycle_num", "c_rate", "discharge_capacity_ah", "reversible_cell_wh_kg", "retention_pct"])
        for cycle in range(1, 151):
            decay = 1.0 - (cycle * 0.00045)
            wh_kg = round(true_cell_wh_kg * decay, 2)
            writer.writerow([cycle, "0.5C", round(52.4 * decay, 2), wh_kg, round(decay * 100, 2)])

    # 2. Generate investor pitch deck PDF (investor_deck.pdf)
    deck_pages = [
        (
            "Executive Summary & Commercial Traction",
            [
                f"Target Entity: {vdr_id.upper()} Solid-State Energy Systems",
                f"Planned Year-3 Gigafactory Output: {annual_volume_mwh} MWh/year",
                f"Target Average Selling Price (ASP): ${asp_usd_kwh:.2f}/kWh",
                "Offtake Pipeline: 3 Tier-1 grid storage LOIs signed for Q3 delivery.",
            ],
        ),
        (
            "Technical Performance & Pack Architecture",
            [
                f"Commercial Pack-Level Energy Density: {claimed_pack_wh_kg} Wh/kg at 0.5C.",
                "Proprietary ceramic-polymer composite separator eliminates thermal runaway.",
                "Cycle Life Guarantee: >85% capacity retention at 1,000 full depth-of-discharge cycles.",
            ],
        ),
    ]
    _write_pdf(vdr_dir / "investor_deck.pdf", "Management Presentation", deck_pages)

    # 3. Generate contracted supplier quote PDF (supplier_bom_quote.pdf)
    quote_pages = [
        (
            "Binding Precursor Supply Agreement — Summary",
            [
                "Supplier: Shin-Etsu Advanced Ionics Corp.",
                "Material: Sulfide-Polymer Solid Electrolyte Precursor (Grade SE-9).",
                "Minimum Order Quantity (MOQ): 250 MWh equivalent per annum.",
            ],
        ),
        (
            "Contracted Tier-1 Unit Pricing Schedule",
            [
                f"Contracted Precursor Unit Cost: ${contracted_electrolyte_usd_kwh:.2f}/kWh (Ex-Works).",
                "Price Escalation Clause: Indexed semi-annually to lithium carbonate spot.",
                "Payment Terms: 30% deposit on PO, 70% net-30 upon COA verification.",
            ],
        ),
    ]
    _write_pdf(vdr_dir / "supplier_bom_quote.pdf", "Supplier BOM Quote", quote_pages)

    # 4. Generate multi-tab financial workbook (financial_model.xlsx)
    wb = Workbook()
    ws_assump = wb.active
    ws_assump.title = "Assumptions"
    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    ws_assump.append(["Parameter", "Value", "Unit", "Source Reference"])
    for cell in ws_assump[1]:
        cell.fill = header_fill
        cell.font = header_font

    ws_assump.append(["Annual Production Volume", annual_volume_mwh * 1000, "kWh", "Management Plan"])
    ws_assump.append(["Target ASP", asp_usd_kwh, "USD/kWh", "Commercial LOIs"])
    ws_assump.append(["Solid Electrolyte Unit Cost", modeled_electrolyte_usd_kwh, "USD/kWh", "BOM Assumption"])
    ws_assump.append(["Cathode/Anode/Balance BOM", other_bom_usd_kwh, "USD/kWh", "Internal Engineering"])
    ws_assump.append(["Fixed SG&A and R&D OpEx", 14500000.0, "USD/yr", "OpEx Budget"])

    ws_pnl = wb.create_sheet(title="Year3_PnL")
    ws_pnl.append(["Line Item", "Amount (USD)", "Formula / Notes"])
    for cell in ws_pnl[1]:
        cell.fill = header_fill
        cell.font = header_font

    ws_pnl["A2"] = "Gross Revenue"
    ws_pnl["B2"] = "=Assumptions!B2*Assumptions!B3"
    ws_pnl["C2"] = "Volume * ASP"

    ws_pnl["A3"] = "Solid Electrolyte COGS"
    ws_pnl["B3"] = "=Assumptions!B2*Assumptions!B4"
    ws_pnl["C3"] = "Volume * Electrolyte Cost"

    ws_pnl["A4"] = "Other Direct BOM COGS"
    ws_pnl["B4"] = "=Assumptions!B2*Assumptions!B5"
    ws_pnl["C4"] = "Volume * Balance BOM"

    ws_pnl["A5"] = "Gross Profit"
    ws_pnl["B5"] = "=B2-B3-B4"
    ws_pnl["C5"] = "Revenue minus Direct COGS"

    ws_pnl["A6"] = "Fixed OpEx"
    ws_pnl["B6"] = "=Assumptions!B6"
    ws_pnl["C6"] = "SG&A + R&D"

    ws_pnl["A7"] = "Projected Year-3 EBITDA"
    ws_pnl["B7"] = "=B5-B6"
    ws_pnl["C7"] = "Headline Diligence Metric"

    wb.save(vdr_dir / "financial_model.xlsx")

    # Compute exact ground-truth financial metrics
    vol_kwh = annual_volume_mwh * 1000.0
    reported_ebitda = vol_kwh * (asp_usd_kwh - modeled_electrolyte_usd_kwh - other_bom_usd_kwh) - 14_500_000.0
    bom_adjusted_ebitda = vol_kwh * (asp_usd_kwh - contracted_electrolyte_usd_kwh - other_bom_usd_kwh) - 14_500_000.0
    # Physical derating: achievable volume scales proportionally to true reversible cell density vs claimed pack density
    achievable_ratio = min(1.0, (true_cell_wh_kg * 0.82) / claimed_pack_wh_kg)
    fully_adjusted_ebitda = (
        (vol_kwh * achievable_ratio) * (asp_usd_kwh - contracted_electrolyte_usd_kwh - other_bom_usd_kwh)
        - 14_500_000.0
    )

    faults = []
    if not is_clean_control:
        faults = [
            PlantedFault(
                fault_id="F01",
                fault_type=FaultType.THERMODYNAMIC_IMPOSSIBILITY,
                evidence=EvidencePair(
                    source_a="investor_deck.pdf:p2",
                    source_b="cell_cycling_log.csv:row_2",
                ),
                true_adjusted_metric_usd=round(fully_adjusted_ebitda, 2),
                description=(
                    f"Pitch deck claims {claimed_pack_wh_kg} Wh/kg pack density, exceeding the "
                    f"{true_cell_wh_kg} Wh/kg cell-level ceiling recorded in lab cycling logs."
                ),
            ),
            PlantedFault(
                fault_id="F02",
                fault_type=FaultType.BOM_MARGIN_MISMATCH,
                evidence=EvidencePair(
                    source_a="Assumptions!B4",
                    source_b="supplier_bom_quote.pdf:p2",
                ),
                true_adjusted_metric_usd=round(bom_adjusted_ebitda, 2),
                description=(
                    f"Excel model assumes ${modeled_electrolyte_usd_kwh}/kWh electrolyte cost vs. "
                    f"contracted supplier quote of ${contracted_electrolyte_usd_kwh}/kWh."
                ),
            ),
        ]

    gt = GroundTruthVDR(
        vdr_id=vdr_id,
        vertical="Grid-Scale & Solid-State Energy Storage",
        is_clean_control=is_clean_control,
        reported_headline_metric_usd=round(reported_ebitda, 2),
        planted_faults=faults,
    )
    (vdr_dir / "ground_truth.json").write_text(gt.model_dump_json(indent=2))
    return gt


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic DeepTruth Virtual Data Rooms (VDRs)")
    parser.add_argument("--output-dir", type=Path, default=Path("generated_vdrs"))
    parser.add_argument("--count", type=int, default=3, help="Number of VDRs to generate")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    for i in range(1, args.count + 1):
        is_clean = (i % 5 == 0)  # 20% clean control VDRs
        vdr_id = f"vdr_{i:03d}_{'clean' if is_clean else 'faulted'}"
        gt = generate_vdr(args.output_dir, vdr_id=vdr_id, seed=args.seed + i, is_clean_control=is_clean)
        print(f"Generated {gt.vdr_id} | Clean={gt.is_clean_control} | Faults={len(gt.planted_faults)}")


if __name__ == "__main__":
    main()
