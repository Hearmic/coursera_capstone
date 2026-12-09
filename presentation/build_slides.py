#!/usr/bin/env python3
"""Build presentation/slides.html from the capstone's results.

SQL results are queried live from data/my_data1.db (the same queries as
4_eda_sql.ipynb) and model scores come from data/model_results.csv, so the
slides always match the notebooks. Print to PDF with presentation/print_pdf.mjs.
Standard library only.
"""
import csv
import html
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "https://github.com/Hearmic/coursera_capstone"
NB = {
    "api": "1_data_collection_api.ipynb",
    "scrape": "2_data_collection_webscraping.ipynb",
    "wrangle": "3_data_wrangling.ipynb",
    "sql": "4_eda_sql.ipynb",
    "viz": "5_eda_visualization.ipynb",
    "folium": "6_interactive_map_folium.ipynb",
    "dash": "7_spacex_dash_app.py",
    "ml": "8_machine_learning_prediction.ipynb",
}


def link(key):
    return f'<a class="gh" href="{REPO}/blob/main/{NB[key]}">{NB[key]}</a>'


def img(name, cls=""):
    return f'<img class="{cls}" src="../images/{name}" alt="">'


def bullets(items):
    return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


slides = []


def slide(title, body, kind="content", note=""):
    slides.append((title, body, kind, note))


def divider(num, title, sub=""):
    slide(title, f'<p class="sec-num">Section {num}</p><h1>{title}</h1><p class="sec-sub">{sub}</p>', "divider")


def flow(steps):
    return '<div class="flow">' + '<span class="arrow">→</span>'.join(f'<div class="step">{s}</div>' for s in steps) + "</div>"


# ------------------------------------------------------------------ SQL
db = sqlite3.connect(ROOT / "data" / "my_data1.db")
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]
MONTH_CASE = "CASE substr(\"Date\", 6, 2)\n" + "".join(
    f"    WHEN '{i:02d}' THEN '{m}'\n" for i, m in enumerate(MONTHS, 1)) + "  END"
SQL = [
    ("All launch site names",
     'SELECT DISTINCT "Launch_Site" FROM SPACEXTBL',
     "DISTINCT returns each launch site once. There are four sites: three in Florida and one in California."),
    ("Launch sites that begin with 'CCA'",
     'SELECT "Date", "Booster_Version", "Launch_Site", "Payload", "PAYLOAD_MASS__KG_", "Customer", "Landing_Outcome"\n'
     'FROM SPACEXTBL WHERE "Launch_Site" LIKE \'CCA%\' LIMIT 5',
     "LIKE 'CCA%' matches every Cape Canaveral pad; LIMIT 5 keeps the first five records. All five are early Falcon 9 v1.0 flights with no successful landing."),
    ("Total payload mass carried for NASA (CRS)",
     'SELECT SUM("PAYLOAD_MASS__KG_") AS total_payload_kg FROM SPACEXTBL WHERE "Customer" = \'NASA (CRS)\'',
     "SUM over the Commercial Resupply Services missions: 45,596 kg delivered to the International Space Station."),
    ("Average payload mass carried by F9 v1.1",
     'SELECT AVG("PAYLOAD_MASS__KG_") AS avg_payload_kg FROM SPACEXTBL WHERE "Booster_Version" = \'F9 v1.1\'',
     "AVG over launches whose booster version is exactly 'F9 v1.1': about 2,928 kg per launch."),
    ("First successful ground-pad landing",
     'SELECT MIN("Date") AS first_ground_pad_success FROM SPACEXTBL\nWHERE "Landing_Outcome" = \'Success (ground pad)\'',
     "MIN of the date: SpaceX first landed a booster on a ground pad on 22 December 2015, five years after the first Falcon 9 flight."),
    ("Drone-ship landings with payloads between 4,000 and 6,000 kg",
     'SELECT "Booster_Version" FROM SPACEXTBL\nWHERE "Landing_Outcome" = \'Success (drone ship)\'\n  AND "PAYLOAD_MASS__KG_" > 4000 AND "PAYLOAD_MASS__KG_" < 6000',
     "Four Falcon 9 FT boosters landed on a drone ship while carrying a mid-weight payload."),
    ("Successful and failed mission outcomes",
     'SELECT\n  SUM(CASE WHEN "Mission_Outcome" LIKE \'Success%\' THEN 1 ELSE 0 END) AS successful_missions,\n'
     '  SUM(CASE WHEN "Mission_Outcome" LIKE \'Failure%\' THEN 1 ELSE 0 END) AS failed_missions\nFROM SPACEXTBL',
     "Mission outcome (did the payload reach orbit?) is not landing outcome: 100 of 101 missions succeeded. LIKE 'Success%' also catches a 'Success ' value with a trailing space."),
    ("Boosters that carried the maximum payload",
     'SELECT DISTINCT "Booster_Version" FROM SPACEXTBL\nWHERE "PAYLOAD_MASS__KG_" = (SELECT MAX("PAYLOAD_MASS__KG_") FROM SPACEXTBL)',
     "A subquery finds the maximum payload (15,600 kg); twelve Block 5 boosters carried it, all Starlink-class missions."),
    ("2015 drone-ship landing failures by month",
     f'SELECT {MONTH_CASE} AS month_name,\n  "Landing_Outcome", "Booster_Version", "Launch_Site"\nFROM SPACEXTBL\n'
     'WHERE substr("Date", 0, 5) = \'2015\' AND "Landing_Outcome" = \'Failure (drone ship)\'',
     "SQLite has no month names, so a CASE on substr(Date, 6, 2) builds them. Both 2015 drone-ship failures were v1.1 boosters from CCAFS LC-40."),
    ("Landing outcomes ranked, 2010-06-04 to 2017-03-20",
     'SELECT "Landing_Outcome", COUNT(*) AS outcome_count FROM SPACEXTBL\n'
     'WHERE "Date" BETWEEN \'2010-06-04\' AND \'2017-03-20\'\nGROUP BY "Landing_Outcome" ORDER BY outcome_count DESC',
     "Between June 2010 and March 2017, 'No attempt' was the most common outcome (10). Drone-ship landings were split evenly: 5 successes, 5 failures."),
]


def table(cur, rows, max_rows=12):
    if len(rows) == 1 and len(cur.description) == 1:     # one value: show it as a headline number
        v = rows[0][0]
        v = f"{v:,.1f}" if isinstance(v, float) else f"{v:,}" if isinstance(v, int) else str(v)
        return f'<div class="answer"><span>{html.escape(cur.description[0][0])}</span><b>{html.escape(v)}</b></div>'
    head = "".join(f"<th>{html.escape(d[0])}</th>" for d in cur.description)
    body = ""
    for r in rows[:max_rows]:
        body += "<tr>" + "".join(f"<td>{html.escape(f'{v:,.1f}' if isinstance(v, float) else f'{v:,}' if isinstance(v, int) and v > 9999 else str(v))}</td>" for v in r) + "</tr>"
    more = f'<p class="more">… {len(rows) - max_rows} more rows</p>' if len(rows) > max_rows else ""
    return f'<table class="result"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>{more}'


# ------------------------------------------------------------------ models
models = list(csv.DictReader(open(ROOT / "data" / "model_results.csv")))
best_cv = max(models, key=lambda m: float(m["cv_accuracy"]))
pct = lambda x: f"{float(x) * 100 + 1e-9:.1f}%"   # round half up (0.8625 -> 86.3%)

# ================================================================== slides
slide("cover", f"""
<div class="cover">
  <p class="kicker">IBM Data Science Professional Certificate · Applied Data Science Capstone</p>
  <h1>Winning the Space Race with Data Science</h1>
  <p class="lede">Predicting whether a Falcon 9 first stage will land, and what that means for the price of a launch</p>
  <p class="byline">Grigoriy Adamenko<br><span>December 2026</span></p>
</div>""", "cover")

slide("Outline", bullets([
    "Executive Summary", "Introduction", "Methodology", "Results",
    "<span class='indent'>Insights drawn from EDA (visualization and SQL)</span>",
    "<span class='indent'>Launch site proximity analysis (Folium)</span>",
    "<span class='indent'>Interactive dashboard (Plotly Dash)</span>",
    "<span class='indent'>Predictive analysis (classification)</span>",
    "Conclusion", "Appendix"]), note="cols")

slide("Executive Summary", f"""
<div class="two">
<div><h3>Methodology</h3>{bullets([
    "Collected launch data from the SpaceX REST API and by scraping Wikipedia",
    "Wrangled it into 90 Falcon 9 launches with a landed / did-not-land label",
    "Explored it with charts, SQL, a Folium map and a Plotly Dash dashboard",
    "Trained and tuned four classifiers (logistic regression, SVM, decision tree, KNN) with 10-fold grid search"])}</div>
<div><h3>Results</h3>{bullets([
    "<b>66.7%</b> of first stages landed overall, rising from <b>0%</b> before 2014 to <b>90%</b> in 2019",
    "Experience matters most: later flights, newer boosters (FT, Block 5) and KSC LC-39A land most often",
    "All four models predict landing with <b>83.3%</b> test accuracy; the decision tree is best on cross-validation (<b>" + pct(best_cv['cv_accuracy']) + "</b>)",
    "Every model error is an over-optimistic prediction, which matters if the model is used to price launches"])}</div>
</div>""")

slide("Introduction", f"""
<div class="two">
<div><h3>Background</h3>{bullets([
    "SpaceX advertises Falcon 9 launches at about <b>$62 million</b>; other providers charge upward of <b>$165 million</b>",
    "Most of the saving comes from reusing the first stage, which lands back on a pad or a drone ship",
    "If we can predict whether the first stage lands, we can estimate the cost of a launch, useful to a company bidding against SpaceX"])}</div>
<div><h3>Questions</h3>{bullets([
    "Which factors decide whether the first stage lands? (payload, orbit, launch site, booster, experience)",
    "How have landing outcomes changed over time?",
    "Where are launch sites placed, and why?",
    "How accurately can a classifier predict a landing, and which algorithm works best?"])}</div>
</div>""")

divider(1, "Methodology")

slide("Methodology", f"""<h3>Executive summary</h3>{bullets([
    "<b>Data collection:</b> SpaceX REST API (<code>/v4/launches/past</code> plus rocket, launch pad, payload and core lookups) and web scraping of Wikipedia's Falcon 9 launch tables with BeautifulSoup",
    "<b>Data wrangling:</b> filtered to Falcon 9, filled missing payload masses with the mean, turned 8 landing outcomes into a binary <code>Class</code> label",
    "<b>Exploratory data analysis:</b> scatter, bar and line charts with seaborn; SQL queries on SQLite",
    "<b>Interactive visual analytics:</b> Folium maps of sites, outcomes and proximities; a Plotly Dash dashboard with a site dropdown and payload slider",
    "<b>Predictive analysis:</b> standardized features, 80/20 train/test split, GridSearchCV (10-fold) over logistic regression, SVM, decision tree and KNN; evaluated on accuracy and confusion matrices"])}""")

slide("Data Collection", f"""
{bullets([
    "Two sources, combined for a complete picture of every Falcon 9 launch up to November 2020:",
    "<b>SpaceX REST API</b>: structured launch records with IDs that are resolved to booster, launch pad, payload and core details",
    "<b>Wikipedia</b>: the 'List of Falcon 9 and Falcon Heavy launches' page, parsed table by table",
    "Both feed one dataset of 90 Falcon 9 launches with 17 features, used by every later step"])}
{flow(["SpaceX API<br><small>JSON</small>", "json_normalize<br><small>flat table</small>", "Wikipedia<br><small>HTML tables</small>", "BeautifulSoup<br><small>rows → dict</small>", "pandas DataFrame<br><small>90 launches</small>"])}""")

slide("Data Collection – SpaceX API", f"""
{flow(["GET /v4/launches/past", "json_normalize", "Keep 1 core + 1 payload,<br>launches ≤ 13 Nov 2020", "Look up rocket, launchpad,<br>payload, core by ID", "Filter Falcon 9", "Fill missing PayloadMass<br>with the mean", "dataset_part_1.csv"])}
{bullets([
    "107 raw launch records → 94 after keeping single-core, single-payload launches before 13 Nov 2020 → 90 Falcon 9 launches",
    "<b>Note:</b> api.spacexdata.com was offline (HTTP 522) when the notebook was last run, so the lookup step falls back to the course's published output of this lab; all code for the live path is in the notebook",
    f"Notebook: {link('api')}"])}""")

slide("Data Collection – Scraping", f"""
{flow(["requests.get(Wikipedia URL)", "BeautifulSoup(html)", "find_all('table')", "Extract column names<br>from &lt;th&gt;", "Parse each row<br>into launch_dict", "DataFrame → CSV"])}
{bullets([
    "Uses a fixed revision of the page (June 2021) so the result is reproducible",
    "Helper functions clean each cell: date and time, booster version, landing status, payload mass",
    "Result: <b>121 launch records</b> with 11 columns, saved as <code>data/spacex_web_scraped.csv</code>",
    f"Notebook: {link('scrape')}"])}""")

slide("Data Wrangling", f"""
{flow(["Load dataset_part_1", "Launches per site<br>value_counts()", "Launches per orbit", "Landing outcomes<br>(8 types)", "bad_outcomes set", "Class: 0 / 1", "dataset_part_2.csv"])}
{bullets([
    "The <code>Outcome</code> column combines success and landing type, e.g. <i>True ASDS</i> (landed on a drone ship), <i>False Ocean</i>, <i>None None</i> (no attempt)",
    "Five outcomes count as failures: False ASDS, False Ocean, False RTLS, None ASDS, None None",
    "<code>Class = 0</code> for those, <code>1</code> otherwise. Mean of Class = <b>0.667</b>: two-thirds of first stages landed",
    f"Notebook: {link('wrangle')}"])}""")

slide("EDA with Data Visualization", f"""
<table class="plain"><thead><tr><th>Chart</th><th>Why</th></tr></thead><tbody>
<tr><td>Scatter: flight number vs. payload, launch site, orbit</td><td>Does experience (more flights) improve landings, and does that differ by site or orbit?</td></tr>
<tr><td>Scatter: payload vs. launch site and orbit</td><td>Do heavier payloads make landings harder, and where?</td></tr>
<tr><td>Bar: success rate per orbit</td><td>Compare a rate across categories, with launch counts shown so tiny groups are not over-read</td></tr>
<tr><td>Line: success rate per year</td><td>Show the trend over time</td></tr>
</tbody></table>
{bullets(["Then one-hot encoded Orbit, LaunchSite, LandingPad and Serial into 80 numeric features (<code>dataset_part_3.csv</code>) for machine learning",
          f"Notebook: {link('viz')}"])}""")

slide("EDA with SQL", f"""
{bullets([
    "Loaded the SpaceX table (101 launches) into SQLite and queried it from Jupyter with the <code>%sql</code> magic",
    "Queries written:"])}
<ul class="cols2">
<li>Distinct launch sites</li><li>Sites beginning with 'CCA' (LIKE)</li>
<li>Total payload for NASA (CRS) (SUM)</li><li>Average payload for F9 v1.1 (AVG)</li>
<li>First ground-pad landing (MIN)</li><li>Drone-ship landings with 4,000–6,000 kg payloads</li>
<li>Successful vs. failed missions (CASE + SUM)</li><li>Boosters with the maximum payload (subquery)</li>
<li>2015 drone-ship failures by month (CASE on substr)</li><li>Landing outcomes ranked in a date range (GROUP BY, ORDER BY)</li>
</ul>
{bullets([f"Notebook: {link('sql')}"])}""")

slide("Build an Interactive Map with Folium", f"""
<table class="plain"><thead><tr><th>Map object</th><th>Why</th></tr></thead><tbody>
<tr><td><b>Circle + label</b> at each launch site</td><td>See where the four sites are relative to the coast and the Equator</td></tr>
<tr><td><b>MarkerCluster</b> of green / red markers</td><td>One marker per launch; clusters keep 56 overlapping launches readable, colours show which sites succeed</td></tr>
<tr><td><b>MousePosition</b></td><td>Read coordinates of nearby features off the map</td></tr>
<tr><td><b>PolyLine + distance label</b> to coast, highway, railway, city</td><td>Measure what a launch site is close to (Haversine distance)</td></tr>
</tbody></table>
{bullets(["Proximity points were checked against OpenStreetMap so each line ends on the real feature",
          f"Notebook: {link('folium')}"])}""")

slide("Build a Dashboard with Plotly Dash", f"""
<table class="plain"><thead><tr><th>Component</th><th>Why</th></tr></thead><tbody>
<tr><td><b>Dropdown</b>: all sites or one site</td><td>Switch between comparing sites and drilling into one</td></tr>
<tr><td><b>Pie chart</b>: successes by site, or success vs. failure for one site</td><td>Shows shares at a glance</td></tr>
<tr><td><b>Range slider</b>: payload mass</td><td>Filter to light or heavy payloads</td></tr>
<tr><td><b>Scatter</b>: payload vs. outcome, coloured by booster version</td><td>See whether payload or booster drives success</td></tr>
</tbody></table>
{bullets(["Callbacks update both charts when the dropdown or slider changes",
          f"App: {link('dash')} (run <code>python 7_spacex_dash_app.py</code>, open http://localhost:8050)"])}""")

slide("Predictive Analysis (Classification)", f"""
{flow(["Features X<br><small>80 columns</small>", "StandardScaler", "train_test_split<br><small>80/20, random_state=2</small>", "GridSearchCV<br><small>cv = 10</small>", "4 models", "Test accuracy +<br>confusion matrix", "Pick best"])}
{bullets([
    "<b>Logistic regression</b>: C ∈ {0.01, 0.1, 1}",
    "<b>SVM</b>: kernel (linear, rbf, poly, sigmoid), C and γ over 10⁻³…10³",
    "<b>Decision tree</b>: criterion, splitter, max depth 2–18, leaf and split sizes",
    "<b>KNN</b>: k = 1–10, algorithm, p (Manhattan / Euclidean)",
    f"Notebook: {link('ml')}"])}""")

slide("Results", f"""
<div class="three">
<div class="stat"><b>90%</b><span>landing success in 2019, up from 0% before 2014</span></div>
<div class="stat"><b>76.9%</b><span>success at KSC LC-39A, the best launch site (10 of 13)</span></div>
<div class="stat"><b>83.3%</b><span>test accuracy for every model; decision tree best in cross-validation ({pct(best_cv['cv_accuracy'])})</span></div>
</div>
{bullets([
    "<b>EDA:</b> success grows with flight number; orbit matters (SSO, VLEO high; GTO about half); heavy payloads land less often in GTO",
    "<b>Interactive analytics:</b> every site is on the coast, within about a kilometre of road and rail and 20 km from the nearest town; the dashboard shows the FT booster as the most reliable",
    "<b>Predictive:</b> landing can be predicted well from flight history, payload, orbit and booster; the remaining errors are all false 'will land' predictions"])}""")

# --------------------------------------------------- Section 2: EDA results
divider(2, "Insights drawn from EDA")
viz = [
    ("Flight Number vs. Launch Site", "viz_flight_site.png", [
        "Most early flights flew from CCAFS SLC 40, and most of them failed (red)",
        "At every site, later flights land far more often: success grows with experience",
        "KSC LC 39A only started hosting launches after flight 25, when the technology had matured"]),
    ("Payload vs. Launch Site", "viz_payload_site.png", [
        "VAFB SLC 4E never launched a payload above 10,000 kg (its maximum is 9,600 kg)",
        "Above 8,000 kg, 20 of 23 launches landed (87%): heavy payloads do not stop a landing",
        "Light payloads at CCAFS SLC 40 show many failures, mostly from the early years"]),
    ("Success Rate vs. Orbit Type", "viz_orbit_success.png", [
        "ES-L1, GEO, HEO and SSO reached 100%, but only SSO has more than one launch (5)",
        "VLEO (86% of 14) is the strongest large group",
        "GTO, the most common orbit (27 launches), lands only about half the time"]),
    ("Flight Number vs. Orbit Type", "viz_flight_orbit.png", [
        "In LEO, success clearly follows the number of flights",
        "In GTO there is no visible link between flight number and success",
        "VLEO launches (Starlink) all came late and mostly landed"]),
    ("Payload vs. Orbit Type", "viz_payload_orbit.png", [
        "With payloads above 4,000 kg, Polar (86%), LEO (75%) and ISS (100%) land more often",
        "GTO goes the other way: heavy GTO payloads landed 45% of the time vs. 71% for light ones",
        "A GTO mission uses more fuel, leaving less for the first stage to come back"]),
    ("Launch Success Yearly Trend", "viz_yearly_trend.png", [
        "No landing succeeded before 2014",
        "The rate climbed to 83% in 2017 and peaked at 90% in 2019",
        "Dips in 2018 (61%) and 2020 (84%) show progress was not perfectly smooth"]),
]
for title, image, pts in viz:
    slide(title, f'<div class="fig">{img(image)}</div>{bullets(pts)}', note="chart")

for title, query, expl in SQL:
    cur = db.execute(query)
    rows = cur.fetchall()
    slide(title, f'<div class="sql"><pre><code>{html.escape(query)}</code></pre>{table(cur, rows)}</div><p class="explain">{expl}</p>', note="sql")

# --------------------------------------------------- Section 3: Folium
divider(3, "Launch Sites Proximities Analysis")
slide("All launch sites on the map", f'<div class="fig wide">{img("map_sites.png")}</div>' + bullets([
    "Three sites are in Florida (Cape Canaveral and Kennedy Space Center), one in California (Vandenberg)",
    "All sit on the coast, and all are as far south as the mainland US allows (28.5° N in Florida, 34.6° N in California): the Earth's rotation helps more closer to the Equator"]), note="chart")
slide("Launch outcomes by site", f'<div class="pair">{img("map_outcomes_florida.png")}{img("map_outcomes_ksc.png")}</div>' + bullets([
    "Left: launches cluster at each pad (33 at the two CCAFS pads, 13 at KSC LC-39A)",
    "Right: expanding the KSC LC-39A cluster: green = landed, red = did not land. 10 of 13 landed, the best rate of any site"]), note="chart")
slide("Distances from CCAFS SLC-40 to its proximities", f'<div class="pair">{img("map_proximity.png")}{img("map_proximity_zoom.png")}</div>' + """
<table class="plain compact"><thead><tr><th>Highway</th><th>Coastline</th><th>Railway</th><th>Nearest town (Cape Canaveral)</th></tr></thead>
<tbody><tr><td>0.59 km</td><td>0.86 km</td><td>1.22 km</td><td>19.67 km</td></tr></tbody></table>
<p class="explain">Road and rail sit right next to the pad (heavy parts and fuel arrive by road and rail), the ocean is under a kilometre away, and people live nearly 20 km away in case a launch fails.</p>""", note="chart")

# --------------------------------------------------- Section 4: Dash
divider(4, "Build a Dashboard with Plotly Dash")
slide("Launch success count for all sites", f'<div class="fig mid">{img("dash_pie_all.png")}</div>' + bullets([
    "KSC LC-39A has the largest share of all successful landings (41.7%), ahead of CCAFS LC-40 (29.2%)",
    "VAFB SLC-4E (16.7%) and CCAFS SLC-40 (12.5%) had fewer launches in this dataset"]), note="chart")
slide("Launch site with the highest success ratio", f'<div class="fig mid">{img("dash_pie_ksc.png")}</div>' + bullets([
    "KSC LC-39A: 10 of 13 launches landed (76.9% success, 23.1% failure)",
    "The next best, CCAFS SLC-40, landed 3 of 7 (42.9%)"]), note="chart")
slide("Payload vs. launch outcome for all sites", f'<div class="pair contain">{img("dash_scatter_low.png")}{img("dash_scatter_high.png")}</div>' + bullets([
    "Left: 0–5,000 kg, 45% success (42 launches). Right: 5,000–10,000 kg, 36% success (14 launches)",
    "The booster matters more than the payload: FT boosters landed 67% of the time overall (80% under 5,000 kg); v1.1 landed 1 of 15"]), note="chart")

# --------------------------------------------------- Section 5: ML
divider(5, "Predictive Analysis (Classification)")
rows = "".join(f"<tr><td>{m['model']}</td><td>{pct(m['cv_accuracy'])}</td><td>{pct(m['test_accuracy'])}</td></tr>" for m in models)
slide("Classification Accuracy", f'<div class="two wide-left"><div class="fig">{img("model_accuracy.png")}</div><div>'
      f'<table class="plain compact"><thead><tr><th>Model</th><th>CV</th><th>Test</th></tr></thead><tbody>{rows}</tbody></table>'
      + bullets([f"All four reach <b>83.3%</b> on the 18-launch test set: one launch is worth 5.6 points, so the test set cannot separate them",
                 f"The <b>decision tree</b> has the highest cross-validation accuracy ({pct(best_cv['cv_accuracy'])}) and is the best model here, by a small margin"]) + "</div></div>")
slide("Confusion Matrix", f'<div class="two wide-left"><div class="fig mid">{img("cm_tree.png")}</div><div>' + bullets([
    "Decision tree on the 18 test launches (the other three models give the same matrix)",
    "<b>12</b> landings predicted correctly, <b>3</b> failures caught",
    "<b>3 false positives:</b> failures predicted to land. <b>0 false negatives:</b> no real landing was missed",
    "The model's only mistake is being too optimistic"]) + "</div></div>")

slide("Conclusions", bullets([
    "Experience is the strongest signal: landing success rose from 0% before 2014 to 90% in 2019, and later flight numbers land far more often",
    "Orbit matters: SSO and VLEO land reliably, GTO only about half the time, and heavier GTO payloads land even less",
    "KSC LC-39A has the best record (76.9%); newer boosters (FT, B4, B5) far outperform v1.0 and v1.1",
    "Launch sites are coastal, close to road and rail, and kept about 20 km from towns",
    f"A tuned decision tree predicts landings with 83.3% test accuracy ({pct(best_cv['cv_accuracy'])} in cross-validation), enough to estimate whether a launch will reuse its first stage"]))

slide("Innovative Insights", f"""
<div class="three">
<div class="card"><h3>The model's errors have a direction</h3><p>All errors are false 'will land' predictions. A competitor pricing against SpaceX with this model would sometimes <b>underestimate</b> SpaceX's cost, the riskier mistake. Raising the decision threshold would trade a few correct landings for fewer of these.</p></div>
<div class="card"><h3>Heavy GTO missions are the hard case</h3><p>Across all orbits, heavy payloads do not hurt: 87% of launches above 8,000 kg landed. In GTO they do: 45% above 4,000 kg vs. 71% below. A single 'payload' feature hides this; an orbit × payload interaction would expose it.</p></div>
<div class="card"><h3>18 test launches are too few</h3><p>All four models tie at 15 of 18. Model choice should rest on cross-validation (or repeated splits), not on one small test set.</p></div>
</div>""")

slide("Appendix", f"""
<div class="two"><div><h3>Repository</h3><p><a class="gh" href="{REPO}">{REPO}</a></p>
<ul class="files">{''.join(f'<li><a class="gh" href="{REPO}/blob/main/{f}">{f}</a></li>' for f in NB.values())}</ul></div>
<div><h3>Notes on the data</h3>{bullets([
    "api.spacexdata.com was offline (HTTP 522) during the final run; the API notebook falls back to the course's published dataset_part_1.csv",
    "SQL data has a 'Success ' value with a trailing space; queries use LIKE so it still counts",
    "Folium proximity points were verified against OpenStreetMap (nearest coastline, NASA Railroad, Samuel C. Phillips Parkway, Cape Canaveral)",
    "scikit-learn removed max_features='auto'; the decision-tree grid uses its classifier equivalent, 'sqrt'"])}</div></div>""")

# ================================================================== render
out = []
for n, (title, body, kind, note) in enumerate(slides, 1):
    head = "" if kind in ("cover", "divider") else f"<header><h2>{title}</h2></header>"
    foot = "" if kind == "cover" else f'<footer><span>Winning the Space Race with Data Science</span><span>{n}</span></footer>'
    out.append(f'<section class="slide {kind} {note}">{head}<div class="body">{body}</div>{foot}</section>')

(ROOT / "presentation" / "slides.html").write_text(f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Winning the Space Race with Data Science, Grigoriy Adamenko</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap">
<link rel="stylesheet" href="slides.css"></head><body>
{''.join(out)}
</body></html>""")
print(len(slides), "slides")
