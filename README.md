# Winning the Space Race with Data Science

**IBM Data Science Professional Certificate · Applied Data Science Capstone** · Grigoriy Adamenko

SpaceX prices a Falcon 9 launch at about $62 million, against $165 million or more from other
providers, mostly because it reuses the first stage. This project predicts **whether the first
stage will land**, which is what a competitor needs to estimate the cost of a SpaceX launch.

📄 **Presentation:** [`presentation/SpaceX_Capstone_Presentation.pdf`](presentation/SpaceX_Capstone_Presentation.pdf)

## Results at a glance

| | |
|---|---|
| Falcon 9 launches analysed | 90 (June 2010 to November 2020) |
| First stages that landed | 66.7% overall, from 0% before 2014 to 90% in 2019 |
| Best launch site | KSC LC-39A, 10 of 13 landed (76.9%) |
| Hardest case | GTO missions with payloads above 4,000 kg (45% landed) |
| Best model | Decision tree: 86.3% cross-validation, 83.3% test accuracy (all four models tie on the 18-launch test set) |

![Landing success rate by year](images/viz_yearly_trend.png)

## Notebooks, in order

| # | Step | File |
|---|---|---|
| 1 | Data collection: SpaceX REST API | [`1_data_collection_api.ipynb`](1_data_collection_api.ipynb) |
| 2 | Data collection: web scraping Wikipedia | [`2_data_collection_webscraping.ipynb`](2_data_collection_webscraping.ipynb) |
| 3 | Data wrangling and the landing label | [`3_data_wrangling.ipynb`](3_data_wrangling.ipynb) |
| 4 | EDA with SQL | [`4_eda_sql.ipynb`](4_eda_sql.ipynb) |
| 5 | EDA with visualization and feature engineering | [`5_eda_visualization.ipynb`](5_eda_visualization.ipynb) |
| 6 | Interactive map with Folium | [`6_interactive_map_folium.ipynb`](6_interactive_map_folium.ipynb) |
| 7 | Plotly Dash dashboard | [`7_spacex_dash_app.py`](7_spacex_dash_app.py) |
| 8 | Machine learning prediction | [`8_machine_learning_prediction.ipynb`](8_machine_learning_prediction.ipynb) |

Every notebook is saved with its outputs. The Folium maps are also saved as standalone pages in
[`maps/`](maps/) (download and open in a browser), and every chart used in the presentation is in [`images/`](images/).

## Highlights

**Launch sites hug the coast.** CCAFS SLC-40 is 0.59 km from a highway, 0.86 km from the
coastline and 1.22 km from the NASA Railroad, but almost 20 km from the nearest town.

![Distances from CCAFS SLC-40](images/map_proximity.png)

**The dashboard** compares sites and payload ranges; KSC LC-39A has the best record.

![Dash dashboard](images/dash_full.png)

**The models' errors all point one way.** Every misclassified launch was a failure predicted to
land, so a pricing model built on this would sometimes underestimate SpaceX's cost.

![Model accuracy](images/model_accuracy.png)

## Run it yourself

```bash
pip install -r requirements.txt
jupyter lab                      # notebooks 1–8, run in order from the repository root
python 7_spacex_dash_app.py      # dashboard at http://localhost:8050
```

The presentation is generated from the results: `python presentation/build_slides.py` writes
`presentation/slides.html` (the SQL slides query `data/my_data1.db` directly), and
`node presentation/print_pdf.mjs` prints it to PDF with Playwright.

## Notes on the data

- **SpaceX API outage.** `api.spacexdata.com` returned HTTP 522 during the final run, so notebook 1
  requests the course's static launch snapshot, then falls back to the course's published
  `dataset_part_1.csv` for the per-ID lookups. The live-API code is all in place.
- **Folium distances** use points checked against OpenStreetMap, so each line ends on the real feature.
- **scikit-learn** no longer accepts `max_features='auto'`; the decision-tree grid uses `'sqrt'`, its
  equivalent for classifiers.
- The SQL table contains a `'Success '` mission outcome with a trailing space; queries use `LIKE` so it is still counted.

## Repository layout

```
1_…8_          notebooks and the dashboard app, in pipeline order
data/          inputs (SQLite database, dashboard CSV) and every CSV the notebooks write
images/        charts, map and dashboard screenshots used in the presentation
maps/          Folium maps as standalone HTML
presentation/  slide generator, styles and the PDF
```

Lab templates and datasets are from IBM Skills Network (Applied Data Science Capstone).
