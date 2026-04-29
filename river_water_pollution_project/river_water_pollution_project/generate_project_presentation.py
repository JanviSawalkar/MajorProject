from __future__ import annotations

import argparse
from pathlib import Path
import textwrap

import matplotlib.pyplot as plt
import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_FILE = BASE_DIR / "River_Pollution_Project_Summary.pptx"
ASSET_DIR = BASE_DIR / "presentation_assets"

TITLE_COLOR = RGBColor(19, 52, 89)
ACCENT_COLOR = RGBColor(14, 116, 144)
HIGHLIGHT_COLOR = RGBColor(183, 76, 37)
TEXT_COLOR = RGBColor(40, 40, 40)
LIGHT_FILL = RGBColor(242, 247, 250)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a PowerPoint summary for the river pollution project.")
    parser.add_argument("--presenter-name", default="[Your Name]", help="Presenter name shown on the title slide.")
    parser.add_argument("--institute", default="[Institute / Department]", help="Institute or department shown on the title slide.")
    parser.add_argument("--guide", default="[Supervisor / Guide]", help="Supervisor or guide shown on the title slide.")
    parser.add_argument("--output-file", type=Path, default=OUTPUT_FILE, help="Destination .pptx file.")
    return parser.parse_args()


def set_background(slide) -> None:
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = RGBColor(252, 252, 250)


def add_header_band(slide, title: str, subtitle: str | None = None) -> None:
    band = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, 0, 0, Inches(13.33), Inches(0.95))
    band.fill.solid()
    band.fill.fore_color.rgb = TITLE_COLOR
    band.line.fill.background()

    title_box = slide.shapes.add_textbox(Inches(0.45), Inches(0.18), Inches(8.9), Inches(0.35))
    paragraph = title_box.text_frame.paragraphs[0]
    run = paragraph.add_run()
    run.text = title
    run.font.name = "Aptos Display"
    run.font.size = Pt(24)
    run.font.bold = True
    run.font.color.rgb = RGBColor(255, 255, 255)

    if subtitle:
        subtitle_box = slide.shapes.add_textbox(Inches(0.47), Inches(0.53), Inches(10.5), Inches(0.2))
        paragraph = subtitle_box.text_frame.paragraphs[0]
        run = paragraph.add_run()
        run.text = subtitle
        run.font.name = "Aptos"
        run.font.size = Pt(10)
        run.font.color.rgb = RGBColor(223, 236, 245)


def add_footer(slide, page_number: int) -> None:
    line = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, Inches(0.35), Inches(7.12), Inches(12.55), Inches(0.02))
    line.fill.solid()
    line.fill.fore_color.rgb = ACCENT_COLOR
    line.line.fill.background()

    footer = slide.shapes.add_textbox(Inches(11.85), Inches(7.15), Inches(0.6), Inches(0.2))
    paragraph = footer.text_frame.paragraphs[0]
    paragraph.alignment = PP_ALIGN.RIGHT
    run = paragraph.add_run()
    run.text = str(page_number)
    run.font.name = "Aptos"
    run.font.size = Pt(10)
    run.font.color.rgb = TITLE_COLOR


def add_bullet_list(slide, left: float, top: float, width: float, height: float, bullets: list[str], font_size: int = 18) -> None:
    text_box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    text_frame = text_box.text_frame
    text_frame.word_wrap = True
    for index, bullet in enumerate(bullets):
        paragraph = text_frame.paragraphs[0] if index == 0 else text_frame.add_paragraph()
        paragraph.text = bullet
        paragraph.level = 0
        paragraph.font.name = "Aptos"
        paragraph.font.size = Pt(font_size)
        paragraph.font.color.rgb = TEXT_COLOR
        paragraph.space_after = Pt(6)


def add_kpi_card(slide, left: float, top: float, width: float, height: float, label: str, value: str) -> None:
    shape = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = LIGHT_FILL
    shape.line.color.rgb = ACCENT_COLOR
    shape.line.width = Pt(1.2)

    label_box = slide.shapes.add_textbox(Inches(left + 0.15), Inches(top + 0.12), Inches(width - 0.3), Inches(0.28))
    paragraph = label_box.text_frame.paragraphs[0]
    run = paragraph.add_run()
    run.text = label
    run.font.name = "Aptos"
    run.font.size = Pt(12)
    run.font.color.rgb = ACCENT_COLOR

    value_box = slide.shapes.add_textbox(Inches(left + 0.15), Inches(top + 0.42), Inches(width - 0.3), Inches(0.42))
    paragraph = value_box.text_frame.paragraphs[0]
    run = paragraph.add_run()
    run.text = value
    run.font.name = "Aptos Display"
    run.font.size = Pt(24)
    run.font.bold = True
    run.font.color.rgb = TITLE_COLOR


def add_table(slide, left: float, top: float, width: float, height: float, dataframe: pd.DataFrame, font_size: int = 11) -> None:
    rows, cols = dataframe.shape
    table = slide.shapes.add_table(rows + 1, cols, Inches(left), Inches(top), Inches(width), Inches(height)).table

    for column_index, column_name in enumerate(dataframe.columns):
        cell = table.cell(0, column_index)
        cell.text = str(column_name)
        cell.fill.solid()
        cell.fill.fore_color.rgb = TITLE_COLOR
        for paragraph in cell.text_frame.paragraphs:
            for run in paragraph.runs:
                run.font.name = "Aptos"
                run.font.size = Pt(font_size)
                run.font.bold = True
                run.font.color.rgb = RGBColor(255, 255, 255)

    for row_index in range(rows):
        for column_index in range(cols):
            cell = table.cell(row_index + 1, column_index)
            value = dataframe.iat[row_index, column_index]
            cell.text = str(value)
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor(255, 255, 255) if row_index % 2 == 0 else LIGHT_FILL
            for paragraph in cell.text_frame.paragraphs:
                for run in paragraph.runs:
                    run.font.name = "Aptos"
                    run.font.size = Pt(font_size)
                    run.font.color.rgb = TEXT_COLOR


def add_image(slide, image_path: Path, left: float, top: float, width: float, height: float | None = None) -> None:
    if height is None:
        slide.shapes.add_picture(str(image_path), Inches(left), Inches(top), width=Inches(width))
    else:
        slide.shapes.add_picture(str(image_path), Inches(left), Inches(top), width=Inches(width), height=Inches(height))


def add_note_box(slide, left: float, top: float, width: float, height: float, title: str, lines: list[str]) -> None:
    shape = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor(248, 242, 237)
    shape.line.color.rgb = HIGHLIGHT_COLOR

    title_box = slide.shapes.add_textbox(Inches(left + 0.15), Inches(top + 0.1), Inches(width - 0.3), Inches(0.24))
    paragraph = title_box.text_frame.paragraphs[0]
    run = paragraph.add_run()
    run.text = title
    run.font.name = "Aptos"
    run.font.size = Pt(12)
    run.font.bold = True
    run.font.color.rgb = HIGHLIGHT_COLOR

    if lines:
        add_bullet_list(slide, left + 0.15, top + 0.38, width - 0.3, height - 0.48, lines, font_size=12)


def phase_test_metrics() -> pd.DataFrame:
    xgb = pd.read_csv(BASE_DIR / "model_outputs" / "test_metrics.csv")
    xgb = xgb[xgb["station"] == "ALL"][ ["model", "mae", "rmse"] ]

    rnn = pd.read_csv(BASE_DIR / "rnn_outputs" / "test_metrics.csv")
    rnn = rnn[(rnn["station"] == "ALL") & (rnn["split"] == "test")][["model", "mae", "rmse"]]

    graph = pd.read_csv(BASE_DIR / "phase2_outputs" / "test_metrics.csv")
    graph = graph[(graph["station"] == "ALL") & (graph["split"] == "test")][["model", "mae", "rmse"]]

    attribution = pd.read_csv(BASE_DIR / "phase3_outputs" / "metrics.csv")
    attribution = attribution[attribution["split"] == "test"].copy()
    attribution["model"] = "phase3_attribution"
    attribution = attribution[["model", "mae", "rmse"]]

    metrics = pd.concat([xgb, rnn, graph, attribution], ignore_index=True)
    metrics["display_model"] = metrics["model"].replace({
        "seasonal_naive": "Seasonal Naive",
        "xgboost": "XGBoost",
        "gru": "GRU",
        "lstm": "LSTM",
        "st_graph_gru": "Graph GRU",
        "phase3_attribution": "Phase 3 Attribution",
    })
    return metrics[["display_model", "mae", "rmse"]].rename(columns={"display_model": "Model", "mae": "MAE", "rmse": "RMSE"})


def top_industries_by_station(limit: int = 3) -> pd.DataFrame:
    summary = pd.read_csv(BASE_DIR / "phase3_outputs" / "test_station_industry_summary.csv")
    top = summary[summary["rank_within_station"] <= limit].copy()
    top["industry"] = top["industry_name"].str.slice(0, 52)
    top["avg_%"] = top["mean_contribution_percent"].map(lambda value: f"{value:.1f}")
    top = top[["station", "rank_within_station", "industry", "avg_%"]]
    top.columns = ["Station", "Rank", "Industry", "Avg %"]
    return top


def station_top_industries(station: str, limit: int = 5) -> pd.DataFrame:
    summary = pd.read_csv(BASE_DIR / "phase3_outputs" / "test_station_industry_summary.csv")
    station_df = summary[summary["station"] == station].nsmallest(limit, columns=["rank_within_station"]).copy()
    station_df["Industry"] = station_df["industry_name"].map(lambda value: textwrap.shorten(str(value), width=55, placeholder="..."))
    station_df["Avg %"] = station_df["mean_contribution_percent"].map(lambda value: f"{value:.1f}")
    return station_df[["rank_within_station", "Industry", "Avg %"]].rename(columns={"rank_within_station": "Rank"})


def sensor_mapping_counts() -> tuple[pd.DataFrame, pd.DataFrame]:
    mapping = pd.read_csv(BASE_DIR / "phase3_sensor_candidates" / "industry_sensor_mapping_master.csv")
    summary = pd.read_csv(BASE_DIR / "phase3_sensor_candidates" / "sensor_candidate_summary.csv")
    earliest = mapping.groupby("earliest_sensor", as_index=False).agg(rows=("SNo", "count"))
    earliest.columns = ["Earliest sensor", "Rows"]
    summary.columns = ["Sensor", "Candidate rows"]
    return earliest, summary


def ensure_asset_dir() -> None:
    ASSET_DIR.mkdir(parents=True, exist_ok=True)


def build_model_comparison_chart() -> Path:
    ensure_asset_dir()
    metrics = phase_test_metrics().copy()
    chart_path = ASSET_DIR / "model_comparison_mae.png"
    plt.figure(figsize=(8, 4.5))
    bars = plt.bar(metrics["Model"], metrics["MAE"], color=["#6c8fb6", "#5b7aa3", "#3f95a9", "#74a6b8", "#a7b9c9", "#b74c25"])
    plt.ylabel("Test MAE")
    plt.title("Model Comparison on Held-Out Test Data")
    plt.xticks(rotation=20, ha="right")
    plt.grid(axis="y", alpha=0.2)
    for bar, value in zip(bars, metrics["MAE"]):
        plt.text(bar.get_x() + bar.get_width() / 2, value + 0.005, f"{value:.3f}", ha="center", va="bottom", fontsize=9)
    plt.tight_layout()
    plt.savefig(chart_path, dpi=200, bbox_inches="tight")
    plt.close()
    return chart_path


def build_sector_chart() -> Path:
    ensure_asset_dir()
    summary = pd.read_csv(BASE_DIR / "phase3_attribution_data" / "sector_summary.csv").sort_values("total_base_flow", ascending=False).head(8)
    chart_path = ASSET_DIR / "sector_flow_summary.png"
    plt.figure(figsize=(8, 4.5))
    plt.barh(summary["sector"], summary["total_base_flow"], color="#0e7490")
    plt.gca().invert_yaxis()
    plt.xlabel("Total proxy base flow")
    plt.title("Sector Pressure Base by Flow Proxy")
    plt.grid(axis="x", alpha=0.2)
    plt.tight_layout()
    plt.savefig(chart_path, dpi=200, bbox_inches="tight")
    plt.close()
    return chart_path


def build_station_contribution_chart() -> Path:
    ensure_asset_dir()
    summary = pd.read_csv(BASE_DIR / "phase3_outputs" / "test_station_industry_summary.csv")
    summary = summary[summary["rank_within_station"] <= 3].copy()
    summary["station_rank"] = summary["station"] + " R" + summary["rank_within_station"].astype(str)
    chart_path = ASSET_DIR / "station_top_polluters.png"
    plt.figure(figsize=(8.2, 4.8))
    plt.barh(summary["station_rank"], summary["mean_contribution_percent"], color="#133459")
    plt.xlabel("Average contribution %")
    plt.title("Top-3 Average Attribution Shares by Station")
    plt.grid(axis="x", alpha=0.2)
    plt.tight_layout()
    plt.savefig(chart_path, dpi=200, bbox_inches="tight")
    plt.close()
    return chart_path


def build_presentation(args: argparse.Namespace) -> Presentation:
    model_chart = build_model_comparison_chart()
    sector_chart = build_sector_chart()
    station_chart = build_station_contribution_chart()
    earliest, summary = sensor_mapping_counts()

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_background(slide)
    background = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, 0, 0, Inches(13.33), Inches(7.5))
    background.fill.solid()
    background.fill.fore_color.rgb = RGBColor(245, 248, 250)
    background.line.fill.background()
    accent = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, Inches(0), Inches(0), Inches(13.33), Inches(1.35))
    accent.fill.solid()
    accent.fill.fore_color.rgb = TITLE_COLOR
    accent.line.fill.background()

    title = slide.shapes.add_textbox(Inches(0.75), Inches(1.55), Inches(10.8), Inches(1.1))
    paragraph = title.text_frame.paragraphs[0]
    run = paragraph.add_run()
    run.text = "Forecasting River Water Quality and Identifying Likely Industrial Pollution Sources"
    run.font.name = "Aptos Display"
    run.font.size = Pt(24)
    run.font.bold = True
    run.font.color.rgb = TITLE_COLOR

    subtitle = slide.shapes.add_textbox(Inches(0.78), Inches(2.7), Inches(10.8), Inches(0.5))
    paragraph = subtitle.text_frame.paragraphs[0]
    run = paragraph.add_run()
    run.text = "Haridwar to Varanasi corridor | Monthly water-quality analysis | March 2026"
    run.font.name = "Aptos"
    run.font.size = Pt(15)
    run.font.color.rgb = ACCENT_COLOR

    meta_box = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE, Inches(0.78), Inches(3.45), Inches(5.4), Inches(1.65))
    meta_box.fill.solid()
    meta_box.fill.fore_color.rgb = RGBColor(250, 251, 252)
    meta_box.line.color.rgb = ACCENT_COLOR
    add_bullet_list(slide, 0.98, 3.65, 4.95, 1.15, [f"Prepared by: {args.presenter_name}", f"Institute: {args.institute}", f"Guide: {args.guide}"], font_size=15)
    add_kpi_card(slide, 6.8, 3.55, 1.9, 1.15, "Stations", "5")
    add_kpi_card(slide, 8.95, 3.55, 2.1, 1.15, "Mapped industries", "703")
    add_kpi_card(slide, 11.3, 3.55, 1.4, 1.15, "Years", "2012-24")
    add_note_box(slide, 6.8, 5.15, 5.9, 1.0, "One-line claim", ["Phase 3 attribution improves learned-model accuracy and produces first-pass ranked industry contribution percentages."])
    add_footer(slide, 1)

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_background(slide)
    add_header_band(slide, "Problem Statement", "Objective and study design")
    add_bullet_list(slide, 0.6, 1.3, 5.9, 4.8, ["Forecast monthly river pollution levels using historical water-quality measurements.", "Model upstream-to-downstream dependence across five monitoring stations.", "Estimate which upstream industries are most likely contributing to observed pollution spikes.", "Report ranked contribution percentages that can guide inspection priority."], font_size=19)
    add_note_box(slide, 6.85, 1.45, 5.6, 1.65, "Study corridor", ["Stations: Haridwar, Kannauj, Kanpur, Prayagraj, Varanasi.", "Monthly variables: DO, BOD, pH, temperature."])
    add_note_box(slide, 6.85, 3.45, 5.6, 1.65, "Phase structure", ["Phase 1: forecasting benchmarks.", "Phase 2: graph model.", "Phase 3: industry attribution."])
    add_footer(slide, 2)

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_background(slide)
    add_header_band(slide, "Workflow Overview", "From raw CSVs to attribution outputs")
    add_bullet_list(slide, 0.75, 1.45, 11.8, 4.8, ["1. Merge station CSVs and create lagged monthly forecasting features.", "2. Benchmark seasonal naive, XGBoost, GRU, LSTM, and graph GRU models.", "3. Filter the industrial inventory to keep only upstream-corridor candidates.", "4. Map each industry to the earliest sensor it can affect.", "5. Convert the mapped inventory into monthly sector and industry pressure signals.", "6. Run counterfactual attribution to estimate likely industry contribution shares."], font_size=17)
    add_footer(slide, 3)

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_background(slide)
    add_header_band(slide, "Model Results", "Held-out test performance")
    metrics_table = phase_test_metrics().copy()
    metrics_table["MAE"] = metrics_table["MAE"].map(lambda value: f"{value:.3f}")
    metrics_table["RMSE"] = metrics_table["RMSE"].map(lambda value: f"{value:.3f}")
    add_table(slide, 0.55, 1.35, 4.6, 2.6, metrics_table, font_size=12)
    add_image(slide, model_chart, 5.55, 1.45, 6.7)
    add_note_box(slide, 0.65, 4.35, 12.0, 1.3, "Key takeaway", ["Seasonal naive is still the strongest benchmark overall, but the Phase 3 attribution model is the best learned model on test MAE and RMSE."])
    add_footer(slide, 4)

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_background(slide)
    add_header_band(slide, "Forecast Examples", "Observed versus predicted BOD on test months")
    add_image(slide, BASE_DIR / "model_outputs" / "test_plots" / "kanpur_test_forecast.png", 0.55, 1.35, 5.95)
    add_image(slide, BASE_DIR / "model_outputs" / "test_plots" / "varanasi_test_forecast.png", 6.75, 1.35, 5.95)
    add_note_box(slide, 0.7, 6.15, 12.0, 0.75, "Why these stations", ["Kanpur and Varanasi illustrate difficult downstream behavior and show how forecast quality varies along the corridor."])
    add_footer(slide, 5)

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_background(slide)
    add_header_band(slide, "Industry Filtering and Mapping", "How the raw inventory was converted into station-relevant candidates")
    add_table(slide, 0.55, 1.4, 3.9, 2.5, earliest, font_size=12)
    add_table(slide, 4.75, 1.4, 3.25, 2.5, summary, font_size=12)
    add_note_box(slide, 8.35, 1.4, 4.2, 2.35, "Important rule", ["Token-based location matching avoids false positives such as matching 'mau' inside 'Jajmau'.", "Two Ghazipur rows were removed as downstream of the study corridor."])
    add_note_box(slide, 0.55, 4.35, 12.0, 1.25, "Interpretation", ["A sensor's candidate set is cumulative: an industry mapped to Kannauj remains a candidate for Kanpur, Prayagraj, and Varanasi."])
    add_footer(slide, 6)

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_background(slide)
    add_header_band(slide, "Attribution Logic", "How percentages are produced")
    add_bullet_list(slide, 0.6, 1.35, 6.2, 4.9, ["Build monthly pressure scores from wastewater flow, sector risk, seasonal operation profile, and travel-lag decay.", "Train a model using river history plus sector pressure features.", "Remove one sector at a time and measure the positive drop in predicted BOD.", "Split that sector contribution across industries according to their pressure share within the same station-month."], font_size=17)
    add_image(slide, sector_chart, 7.0, 1.55, 5.25)
    add_note_box(slide, 7.0, 5.55, 5.25, 0.8, "Meaning of %", ["Current percentages are model-attributed shares under the proxy pressure model, not direct proof of legal liability."])
    add_footer(slide, 7)

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_background(slide)
    add_header_band(slide, "Top Polluter Snapshot", "Average top-3 attribution shares across stations")
    add_image(slide, station_chart, 0.65, 1.5, 6.1)
    add_table(slide, 7.1, 1.45, 5.3, 4.9, top_industries_by_station(limit=3), font_size=10)
    add_footer(slide, 8)

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_background(slide)
    add_header_band(slide, "Station-Wise Suspected Polluters I", "Top industries from the current attribution prototype")
    for index, station in enumerate(["Haridwar", "Kannauj", "Kanpur"]):
        left = 0.55 + index * 4.2
        add_note_box(slide, left, 1.35, 3.8, 0.7, station, [])
        add_table(slide, left, 2.0, 3.8, 3.5, station_top_industries(station, limit=5), font_size=9)
    add_footer(slide, 9)

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_background(slide)
    add_header_band(slide, "Station-Wise Suspected Polluters II", "Downstream stations and their top ranked contributors")
    for index, station in enumerate(["Prayagraj", "Varanasi"]):
        left = 0.8 + index * 6.1
        add_note_box(slide, left, 1.35, 5.6, 0.7, station, [])
        add_table(slide, left, 2.0, 5.6, 3.8, station_top_industries(station, limit=5), font_size=10)
    add_footer(slide, 10)

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_background(slide)
    add_header_band(slide, "Conclusion and Next Steps", "What this prototype establishes and what should come next")
    add_bullet_list(slide, 0.65, 1.35, 12.0, 5.4, ["The pipeline now moves from forecasting to first-pass industrial source attribution in a reproducible way.", "Industry pressure features improve learned-model performance relative to earlier ML and deep-learning models.", "The attribution percentages are useful for prioritization, but they still rely on proxy monthly pressure assumptions.", "The strongest next upgrade is to add geocoding, drain mapping, and real operating or discharge records per industry."], font_size=18)
    add_footer(slide, 11)

    return prs


def main() -> None:
    args = parse_args()
    presentation = build_presentation(args)
    presentation.save(args.output_file)
    print(f"Wrote presentation: {args.output_file}")


if __name__ == "__main__":
    main()