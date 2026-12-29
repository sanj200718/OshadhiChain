import { useEffect, useRef, useState } from "react";
import "./App.css";
import LocationMap from "./location";
import DataRow from "./components/DataRow";
import PlaceSearch from "./components/PlaceSearch";
import ScoreSummary from "./components/ScoreSummary";
import SeasonChart from "./components/SeasonChart";
import Compare from "./components/Compare";
import Report from "./components/Report";
import { request, isFilled, toNumberOrNull, validCoordinates } from "./api";
import { areaHa, centroid, plotParam } from "./geo";
import {
  DATASETS, FETCHERS, KEYS, SCORED_KEYS, CONTEXT_KEYS, REQUIRED_KEYS, SCORED_NAMES,
  EMPTY_VALUES, EXAMPLES, MONTHS, YEAR,
} from "./datasets";

const STORAGE_KEY = "oshadhichain.saved-sites.v2";
const MAX_SAVED = 8;
const DEFAULT_SOWING_MONTH = "8";

const initialForm = {
  location: "Vellore, Tamil Nadu",
  latitude: "12.9165",
  longitude: "79.1325",
  sowing_month: DEFAULT_SOWING_MONTH,
  plot: null, // [[lat, lng], ...] when a boundary has been drawn
  ...EMPTY_VALUES,
};

function useSavedSites() {
  const [sites, setSites] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY)) || [];
    } catch {
      return [];
    }
  });
  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(sites));
    } catch {
      /* storage unavailable: the comparison just lasts for this visit */
    }
  }, [sites]);
  return [sites, setSites];
}

function App() {
  const [view, setView] = useState("analyse");
  const [form, setForm] = useState(initialForm);
  const [fetched, setFetched] = useState({}); // fetcher id -> { status, data, error }
  const [report, setReport] = useState(null); // { data, busy, error }
  const [geoError, setGeoError] = useState("");
  const [savedNote, setSavedNote] = useState("");
  const [sites, setSites] = useSavedSites();

  // Counters so responses for an old site or an old sowing month are ignored.
  const versions = useRef({ site: 0, climate: 0 });
  const reportVersion = useRef(0);

  // A new site invalidates every environmental value, typed or fetched.
  function moveSite(changes) {
    versions.current.site += 1;
    setFetched({});
    setGeoError("");
    setSavedNote("");
    setForm((previous) => ({ ...previous, ...EMPTY_VALUES, plot: null, ...changes }));
  }

  // A new sowing month changes the crop season, so only the season values go.
  function changeSowingMonth(value) {
    versions.current.climate += 1;
    setFetched(({ climate, ...rest }) => rest);
    setSavedNote("");
    setForm((previous) => ({ ...previous, sowing_month: value, season_rainfall_mm: "", season_temp_c: "" }));
  }

  function update(event) {
    const { name, value } = event.target;
    setSavedNote("");
    if (name === "latitude" || name === "longitude") moveSite({ [name]: value });
    else if (name === "sowing_month") changeSowingMonth(value);
    else setForm((previous) => ({ ...previous, [name]: value }));
  }

  async function fetchData(id, coords = form) {
    const fetcher = FETCHERS[id];
    const started = { ...versions.current };
    const stale = () =>
      started.site !== versions.current.site || (id === "climate" && started.climate !== versions.current.climate);
    const set = (state) => setFetched((previous) => ({ ...previous, [id]: state }));

    if (!validCoordinates(coords)) {
      set({ status: "error", error: "Enter valid latitude and longitude first." });
      return;
    }
    set({ status: "loading" });

    const params = new URLSearchParams({ latitude: coords.latitude, longitude: coords.longitude });
    if (fetcher.year) params.set("year", YEAR);
    if (id === "climate") params.set("sowing_month", coords.sowing_month);
    if (fetcher.plot && coords.plot) params.set("plot", plotParam(coords.plot));

    try {
      const data = await request(`${fetcher.path}?${params}`);
      if (stale()) return;
      set({ status: "ok", data });
      setForm((previous) => {
        const next = { ...previous };
        KEYS.forEach((key) => {
          const dataset = DATASETS[key];
          const value = dataset.fetcher === id ? data[dataset.resultKey] : null;
          if (value != null) next[key] = String(value);
        });
        return next;
      });
    } catch (err) {
      if (!stale()) set({ status: "error", error: err.message });
    }
  }

  const fetchAll = (coords = form) => Object.keys(FETCHERS).forEach((id) => fetchData(id, coords));
  const anyLoading = Object.values(fetched).some((state) => state.status === "loading");

  function goTo(name, latitude, longitude) {
    const coords = {
      latitude: Number(latitude).toFixed(5),
      longitude: Number(longitude).toFixed(5),
      plot: null,
      sowing_month: form.sowing_month,
    };
    moveSite({ location: name, latitude: coords.latitude, longitude: coords.longitude });
    fetchAll(coords);
  }

  function chooseExample(event) {
    const example = EXAMPLES[Number(event.target.value)];
    if (example) goTo(example.name, example.latitude, example.longitude);
  }

  function pickOnMap(latitude, longitude) {
    const lat = latitude.toFixed(5);
    const lng = longitude.toFixed(5);
    moveSite({ latitude: lat, longitude: lng, location: `Selected point (${lat}, ${lng})` });
  }

  function plotDrawn(vertices) {
    const middle = centroid(vertices);
    const coords = {
      latitude: middle.lat.toFixed(5),
      longitude: middle.lng.toFixed(5),
      plot: vertices,
      sowing_month: form.sowing_month,
    };
    moveSite({
      location: `Drawn plot (${areaHa(vertices).toFixed(1)} ha)`,
      latitude: coords.latitude,
      longitude: coords.longitude,
      plot: vertices,
    });
    fetchAll(coords);
  }

  function useMyLocation() {
    if (!navigator.geolocation) {
      setGeoError("This browser cannot share your location. Click the map instead.");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => moveSite({ latitude: coords.latitude.toFixed(5), longitude: coords.longitude.toFixed(5), location: "My location" }),
      () => setGeoError("Location access was blocked. Click the map instead.")
    );
  }

  // A source is only credited while the field still holds the fetched value.
  function sourceOf(key) {
    const dataset = DATASETS[key];
    const data = fetched[dataset.fetcher]?.data;
    const value = data?.[dataset.resultKey];
    return value != null && form[key] === String(value) ? data : null;
  }

  // The report recalculates whenever a valid set of inputs changes.
  const ready =
    validCoordinates(form) && form.location.trim() !== "" && REQUIRED_KEYS.every((key) => isFilled(form[key]));
  const body = ready
    ? {
        location: form.location.trim(),
        latitude: Number(form.latitude),
        longitude: Number(form.longitude),
        soil_ph: Number(form.soil_ph),
        season_rainfall_mm: Number(form.season_rainfall_mm),
        season_temp_c: Number(form.season_temp_c),
        soil_texture: form.soil_texture || null,
        soil_moisture_pct: toNumberOrNull(form.soil_moisture_pct),
        ndvi: toNumberOrNull(form.ndvi),
        slope_deg: toNumberOrNull(form.slope_deg),
        sowing_month: Number(form.sowing_month),
      }
    : null;
  const bodyKey = body && JSON.stringify(body);

  useEffect(() => {
    if (!bodyKey) {
      reportVersion.current += 1;
      setReport(null);
      return undefined;
    }
    const id = ++reportVersion.current;
    setReport((previous) => ({ ...previous, busy: true, error: null }));
    const timer = setTimeout(async () => {
      try {
        const data = await request("analyze", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: bodyKey,
        });
        if (id === reportVersion.current) setReport({ data, busy: false });
      } catch (err) {
        if (id === reportVersion.current) setReport({ error: err.message, busy: false });
      }
    }, 350);
    return () => clearTimeout(timer);
  }, [bodyKey]);

  const data = report?.data;
  const climate = fetched.climate?.data;
  const climateShown = climate && String(climate.sowing_month) === form.sowing_month ? climate : null;

  let weakest = "";
  if (data) {
    const low = Object.keys(data.scoring_method.weights)
      .map((name) => [name, data.parameter_scores[name]])
      .filter(([, score]) => score < 80)
      .sort((a, b) => a[1] - b[1]);
    weakest = low.length
      ? `Held back by ${low.map(([name, score]) => `${SCORED_NAMES[name]} (${score.toFixed(0)}/100)`).join(" and ")}.`
      : "Every scored factor is in or near its preferred range.";
  }

  function saveSite() {
    if (!data) return;
    const entry = {
      id: Date.now(),
      name: form.location.trim(),
      latitude: Number(form.latitude),
      longitude: Number(form.longitude),
      plot: form.plot,
      areaHa: form.plot ? areaHa(form.plot) : null,
      season: data.season.label,
      savedAt: new Date().toISOString(),
      score: data.prototype_score,
      category: data.category,
      scores: data.parameter_scores,
      values: Object.fromEntries(
        KEYS.map((key) => [
          key,
          { value: DATASETS[key].type === "select" ? form[key] || null : toNumberOrNull(form[key]), fetched: Boolean(sourceOf(key)) },
        ])
      ),
    };
    setSites((previous) => [entry, ...previous].slice(0, MAX_SAVED));
    setSavedNote(`Saved. You can keep up to ${MAX_SAVED} locations.`);
  }

  function openSite(site) {
    versions.current.site += 1;
    setFetched({});
    setSavedNote("");
    setForm({
      location: site.name,
      latitude: String(site.latitude),
      longitude: String(site.longitude),
      sowing_month: DEFAULT_SOWING_MONTH,
      plot: site.plot || null,
      ...Object.fromEntries(KEYS.map((key) => [key, site.values[key]?.value == null ? "" : String(site.values[key].value)])),
    });
    setView("analyse");
  }

  function printReport() {
    const previous = document.title;
    document.title = `OshadhiChain report - ${form.location}`;
    window.print();
    document.title = previous;
  }

  function renderRow(key) {
    const dataset = DATASETS[key];
    return (
      <DataRow
        key={key}
        field={key}
        value={form[key]}
        state={fetched[dataset.fetcher] || {}}
        source={sourceOf(key)}
        score={data && dataset.scored ? data.parameter_scores[dataset.reportKey] : null}
        explanation={data?.parameter_explanations?.[dataset.reportKey]}
        onChange={update}
        onFetch={() => fetchData(dataset.fetcher)}
      />
    );
  }

  const drainage = data?.context?.drainage;

  return (
    <>
      <div className="screen">
        <header className="topbar">
          <div className="topbar-inner">
            <div className="brand">
              <span className="brand-name">OshadhiChain</span>
              <span className="brand-sub">Module 4: soil suitability for Ashwagandha</span>
            </div>
            <nav aria-label="Sections">
              <button type="button" className={view === "analyse" ? "tab on" : "tab"} onClick={() => setView("analyse")}>
                Analyse
              </button>
              <button type="button" className={view === "compare" ? "tab on" : "tab"} onClick={() => setView("compare")}>
                Compare{sites.length > 0 ? ` (${sites.length})` : ""}
              </button>
            </nav>
          </div>
        </header>

        <main className="page">
          <p className="notice">
            Preliminary screening tool. Scores come from prototype rules that have not been validated in
            the field. Confirm with a soil test before planting.
          </p>

          {view === "compare" ? (
            <Compare
              sites={sites}
              onOpen={openSite}
              onRemove={(id) => setSites((previous) => previous.filter((s) => s.id !== id))}
              onClear={() => setSites([])}
              onBack={() => setView("analyse")}
            />
          ) : (
            <div className="grid">
              <div className="col-main">
                <section className="panel">
                  <h2>Location</h2>
                  <PlaceSearch onPick={(place) => goTo(place.name, place.latitude, place.longitude)} />

                  <label className="plain" htmlFor="example">Or try an example</label>
                  <select id="example" value="" onChange={chooseExample}>
                    <option value="">Choose a place to load and fetch its data</option>
                    {EXAMPLES.map((example, index) => (
                      <option key={example.name} value={index}>{example.name}</option>
                    ))}
                  </select>

                  <label className="plain" htmlFor="location">Location name</label>
                  <input id="location" name="location" value={form.location} onChange={update} maxLength={200} />

                  <div className="two">
                    {["latitude", "longitude"].map((name) => (
                      <div key={name}>
                        <label className="plain" htmlFor={name}>{name === "latitude" ? "Latitude" : "Longitude"}</label>
                        <input
                          id={name} name={name} type="number" step="any" value={form[name]} onChange={update}
                          min={name === "latitude" ? -90 : -180} max={name === "latitude" ? 90 : 180}
                        />
                      </div>
                    ))}
                  </div>
                  <button type="button" className="textbtn spaced" onClick={useMyLocation}>Use my current location</button>
                  {geoError && <p className="error">{geoError}</p>}

                  <label className="plain" htmlFor="sowing_month">Sowing month</label>
                  <select id="sowing_month" name="sowing_month" value={form.sowing_month} onChange={update}>
                    {MONTHS.map((month, index) => <option key={month} value={index + 1}>{month}</option>)}
                  </select>
                  <p className="hint">
                    Ashwagandha is sown with the rains and ready 150 to 170 days later (TNAU). Rainfall and
                    temperature are taken over the six months from this month. Changing it clears those two values.
                  </p>
                </section>

                <form className="panel" onSubmit={(event) => event.preventDefault()}>
                  <div className="panel-head">
                    <h2>Scored inputs</h2>
                    <button type="button" className="btn primary" onClick={() => fetchAll()} disabled={anyLoading || !validCoordinates(form)}>
                      {anyLoading ? "Fetching..." : "Fetch all data"}
                    </button>
                  </div>
                  <p className="hint">
                    Fetch values from satellite, climate and soil datasets, or type your own. Only NDVI
                    describes your exact point. Soil pH and texture are model estimates, so a laboratory
                    soil test is more reliable.
                  </p>
                  {SCORED_KEYS.map(renderRow)}
                </form>

                <section className="panel">
                  <h2>Context indicators</h2>
                  <p className="hint">Shown for insight. These do not change the score.</p>
                  {CONTEXT_KEYS.map(renderRow)}
                  {drainage && (
                    <div className="row">
                      <div className="row-head">
                        <span className="label-like">Drainage risk</span>
                        <span className="tag">Rule of thumb</span>
                      </div>
                      <p className="plain-text"><b>{drainage.level}.</b> {drainage.reason}</p>
                    </div>
                  )}
                </section>
              </div>

              <div className="col-side">
                <ScoreSummary
                  report={report}
                  weakest={weakest}
                  onSave={saveSite}
                  onPrint={printReport}
                  savedNote={savedNote}
                  onShowCompare={() => setView("compare")}
                />

                {climateShown && (
                  <section className="panel">
                    <h2>Rain and temperature through the year</h2>
                    <SeasonChart monthly={climateShown.monthly} seasonMonths={climateShown.season_months} />
                    <p className="plain-text">
                      Season rain averaged {climateShown.season_rainfall_mm} mm over {climateShown.seasons_used} seasons
                      ({climateShown.period}), ranging from {climateShown.season_rainfall_range[0]} to{" "}
                      {climateShown.season_rainfall_range[1]} mm between years. Rain in the last two months of the
                      season averaged {climateShown.final_months_rain_mm} mm; the crop prefers a relatively dry season.
                    </p>
                  </section>
                )}

                <LocationMap
                  latitude={form.latitude}
                  longitude={form.longitude}
                  plot={form.plot}
                  onSelect={pickOnMap}
                  onPlotDrawn={plotDrawn}
                  onPlotClear={() => moveSite({ latitude: form.latitude, longitude: form.longitude, location: form.location })}
                />

                <section className="panel">
                  <h2>How the score works</h2>
                  <p className="plain-text">
                    Soil pH (25%), rainfall over the crop season (30%), season temperature (20%) and soil
                    texture (25%) are each scored from 0 to 100 against reference ranges from Tamil Nadu
                    Agricultural University, then combined. If soil texture is missing the other three are
                    scaled up. Moisture, NDVI, organic carbon, elevation and slope are context only. 80 and
                    above is high, 60 to 79.9 is moderate, and below 60 is low.
                  </p>
                </section>
              </div>
            </div>
          )}
        </main>

        <footer className="footer">
          OshadhiChain · Data: Sentinel-2, CHIRPS, ERA5-Land, NASA SMAP, SRTM, OpenLandMap via Google Earth Engine · Place search: OpenStreetMap Nominatim
        </footer>
      </div>

      {data && <Report form={form} data={data} sourceOf={sourceOf} climate={climateShown} />}
    </>
  );
}

export default App;
