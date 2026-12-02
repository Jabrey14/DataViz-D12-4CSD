# GDP and CO₂ per Person Across Economies — World Map Edition

The submission files are the 11-page PDF and editable Word report in `submission/`, the 12-slide PowerPoint in the same folder, and **DataVizD12 - CO2 and GDP Dashboard.twbx** in `dashboard/`. The workbook opens locally in Tableau Public Edition with embedded extracts and an embedded map.

## Map files and reproduction

The original Tableau Prep flows, raw workbooks, prepared datasets and analysis scripts are included.

The map uses Natural Earth 1:50m country boundaries from the natural-earth-vector v5.1.2 release and the archived 2024 snapshot. The script matches economy codes against WB_A3, ADM0_A3 and ISO_A3_EH and checks that all 191 match exactly once. Each color represents a per-person interval. Land area determines shape size. [Natural Earth boundary source](https://github.com/nvkelso/natural-earth-vector/blob/v5.1.2/geojson/ne_50m_admin_0_countries.geojson)

From the root of the extracted repository:

```text
python -m pip install -r requirements.txt
python map/build.py
python scripts/map_dashboard.py "dashboard/GDP and CO2.twbx" map/map.png "dashboard/DataVizD12 Dashboard - World Map Edition.twbx"
node scripts/presentation.mjs "submission/DataVizD12 Presentation - World Map Edition.pptx"
```

The map builder uses Windows fonts. The presentation script uses the bundled Node package @oai/artifact-tool 2.8.194.

## Reproduce the analysis

Run the following from the extracted repository root in a Python 3.12 environment. The archived flow outputs are sufficient for the statistical analysis. The figures and PDF use Arial and Times New Roman on Windows, or the DejaVu font family on Linux.

```text
python -m pip install -r requirements.txt
python scripts/analyze.py
python scripts/figures.py
python scripts/paper.py "base/DataVizD12 Final Report.pdf"
python scripts/dashboard.py
```

To insert a published dashboard link, append its quoted HTTPS URL as a second argument to the report command. Replace the report in the repository ZIP and the standalone submission copy if you use this option.

To rerun the source preparation, open each original `.tfl` in Tableau Prep Builder. Relink its Excel connection to the matching workbook under `raw/`. Check its Data and Metadata - Countries inputs, set its output to the corresponding filename in `inputs/` and run the flow. The supplied originals retain their authors’ local file references. Run the Python commands after refreshing both inputs.

The default dashboard script creates new extracts from the current analysis tables using the Tableau Hyper API. For the archived data, Tableau Prep Builder can also generate the same five extracts using `flows/Build dashboard data.tflx`. Open that supplementary flow, set all five output file locations to one writable folder, retaining the names `data1.hyper` through `data5.hyper`, and choose **Run all flows**. Then run `python scripts/dashboard.py --extract-dir "path/to/extracts"`. The supplementary flow carries the five presentation tables from this release. Use the default Python command when the analysis tables change.

## Data dictionary and checks

The key is World Bank economy code plus calendar year. Names, regions and income groups come from the archived World Bank metadata. GDP is GDP per capita in current US dollars. CO₂ is carbon dioxide excluding land use, land-use change and forestry, measured in tonnes CO₂ equivalent per capita. Both indicators are annual. Economy weights are equal. [GDP series](https://data.worldbank.org/indicator/NY.GDP.PCAP.CD) · [CO₂ series](https://data.worldbank.org/indicator/EN.GHG.CO2.PC.CE.AR5)

| Table | Grain and analytical purpose |
| --- | --- |
| `panel.csv` | One row per economy-year, 1970–2024. `Paired` means both GDP and CO₂ are observed. |
| `coverage.csv` | Counts of observed GDP, CO₂ and paired values by year. |
| `snapshot.csv` | One row for each of the 191 economies with both measures in 2024. |
| `endpoints.csv` | The same 191 economies observed in both 2012 and 2024. Unsuffixed indicators are for 2024. `GDP12` and `CO212` refer to 2012. Percentage change is 100 × (end/start − 1) for positive baselines. |
| `association.csv` | Spearman rank correlation and count for each year in the available and matched cohorts. Tied values receive their average rank. |
| `income.csv`, `region.csv` | Economy count, quartiles, median, minimum and maximum in each group in the 2024 paired sample. Quartiles use linear interpolation. |
| `outcomes.csv` | Count in each endpoint direction category. The two tied cases both have higher GDP and zero emissions reported at both endpoints. |
| `declines.csv` | Economies with rising nominal GDP and falling emissions, sorted from largest to smallest percentage emissions decline. |

A successful reproduction yields **11,935** economy-years and **9,973** complete pairs. In 2012 there are **199** annual pairs. In 2024 there are **191**. For the fixed 191, Spearman’s ρ changes from **0.823 to 0.787**. For all available pairs, it changes from **0.763 to 0.787**. The 2024 high- and low-income emissions medians differ by **5.19736** tonnes per person. **67 of 191** economies have rising nominal GDP and falling emissions per person. The two tied cases remain in the denominator. Reported zeros are retained. Missing values remain missing.

Current-dollar GDP includes price and exchange-rate movements. Per-person rates describe economy-level averages. Claims about real production, national emissions totals or policy causes require additional data.