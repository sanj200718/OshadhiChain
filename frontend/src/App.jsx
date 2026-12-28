import { useEffect, useRef, useState } from "react";
import "./App.css";
import LocationMap from "./location";
import DataRow from "./components/DataRow";
import ScoreSummary from "./components/ScoreSummary";
import Compare from "./components/Compare";
import Report from "./components/Report";
import { request, isFilled, toNumberOrNull, validCoordinates } from "./api";
import { DATASETS, KEYS, SCORED_KEYS, SCORED_NAMES, EMPTY_VALUES, EXAMPLES, YEAR } from "./datasets";

const STORAGE_KEY = "oshadhichain.saved-sites";
const MAX_SAVED = 8;

const initialForm = {
  location: "Vellore, Tamil Nadu",
  latitude: "12.9165",
  longitude: "79.1325",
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
      /* storage unavailable: comparison just lasts for this visit */
    }
  }, [sites]);
  return [sites, setSites];
}

function App() {
  const [view, setView] = useState("analyse");
  const [form, setForm] = useState(initialForm);
  const [fetched, setFetched] = useState({}); // field -> { status, data, error }
  const [report, setReport] = useState(null); // { data, busy, error }
  const [geoError, setGeoError] = useState("");
  const [savedNote, setSavedNote] = useState("");
  const [sites, setSites] = useSavedSites();

  // Bumped when the site moves, so late responses for the old site are ignored.
  const siteVersion = useRef(0);
  const reportVersion = useRef(0);

  // New coordinates invalidate every environmental value, typed or fetched.
  function moveSite(changes) {
    siteVersion.current += 1;
    setFetched({});
    setGeoError("");
    setSavedNote("");
    setForm((previous) => ({ ...previous, ...EMPTY_VALUES, ...changes }));
  }

  function update(event) {
    const { name, value } = event.target;
    setSavedNote("");
    if (name === "latitude" || name === "longitude") moveSite({ [name]: value });
    else setForm((previous) => ({ ...previous, [name]: value }));
  }

  function pickOnMap(latitude, longitude) {
    const lat = latitude.toFixed(5);
    const lng = longitude.toFixed(5);
    moveSite({ latitude: lat, longitude: lng, location: `Selected point (${lat}, ${lng})` });
  }

  function useMyLocation() {
    if (!navigator.geolocation) {
      setGeoError("This browser cannot share your location. Click the map instead.");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      ({ coords }) =>
        moveSite({ latitude: coords.latitude.toFixed(5), longitude: coords.longitude.toFixed(5), location: "My location" }),
      () => setGeoError("Location access was blocked. Click the map instead.")
    );
  }

  async function fetchDataset(key, coords = form) {
    const dataset = DATASETS[key];
    const version = siteVersion.current;
    const set = (state) => setFetched((previous) => ({ ...previous, [key]: state }));

    if (!validCoordinates(coords)) {
      set({ status: "error", error: "Enter valid latitude and longitude first." });
      return;
    }
    set({ status: "loading" });

    const params = new URLSearchParams({
      latitude: coords.latitude,
      longitude: coords.longitude,
      ...(dataset.year && { year: YEAR }),
    });

    try {
      const data = await request(`${dataset.path}?${params}`);
      if (version !== siteVersion.current) return;
      set({ status: "ok", data });
      setForm((previous) => ({ ...previous, [key]: String(data[dataset.resultKey]) }));
    } catch (err) {
      if (version === siteVersion.current) set({ status: "error", error: err.message });
    }
  }

  const fetchAll = (coords = form) => KEYS.forEach((key) => fetchDataset(key, coords));
  const anyLoading = KEYS.some((key) => fetched[key]?.status === "loading");

  function chooseExample(event) {
    const example = EXAMPLES[Number(event.target.value)];
    if (!example) return;
    const coords = { latitude: String(example.latitude), longitude: String(example.longitude) };
    moveSite({ ...coords, location: example.name });
    fetchAll(coords);
  }

  // A source is only credited while the field still holds the fetched value.
  function sourceOf(key) {
    const data = fetched[key]?.data;
    return data && form[key] === String(data[DATASETS[key].resultKey]) ? data : null;
  }

  // The report recalculates whenever a valid set of inputs changes.
  const ready =
    validCoordinates(form) && form.location.trim() !== "" && SCORED_KEYS.every((k) => isFilled(form[k]));
  const body = ready
    ? {
        location: form.location.trim(),
        latitude: Number(form.latitude),
        longitude: Number(form.longitude),
        soil_ph: Number(form.soil_ph),
        annual_rainfall_mm: Number(form.annual_rainfall_mm),
        avg_temp_c: Number(form.avg_temp_c),
        soil_moisture_pct: toNumberOrNull(form.soil_moisture_pct),
        ndvi: toNumberOrNull(form.ndvi),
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
  let weakest = "";
  if (data) {
    const low = SCORED_KEYS.map((k) => DATASETS[k].reportKey)
      .map((name) => [name, data.parameter_scores[name]])
      .filter(([, score]) => score < 80)
      .sort((a, b) => a[1] - b[1]);
    weakest = low.length
      ? `Held back by ${low.map(([name, score]) => `${SCORED_NAMES[name]} (${score.toFixed(0)}/100)`).join(" and ")}.`
      : "Soil pH, rainfall and temperature are all in or near their preferred ranges.";
  }

  function saveSite() {
    if (!data) return;
    const entry = {
      id: Date.now(),
      name: form.location.trim(),
      latitude: Number(form.latitude),
      longitude: Number(form.longitude),
      savedAt: new Date().toISOString(),
      score: data.prototype_score,
      category: data.category,
      scores: data.parameter_scores,
      values: Object.fromEntries(
        KEYS.map((k) => [k, { value: toNumberOrNull(form[k]), fetched: Boolean(sourceOf(k)) }])
      ),
    };
    setSites((previous) => [entry, ...previous].slice(0, MAX_SAVED));
    setSavedNote(`Saved. You can keep up to ${MAX_SAVED} locations.`);
  }

  function openSite(site) {
    siteVersion.current += 1;
    setFetched({});
    setSavedNote("");
    setForm({
      location: site.name,
      latitude: String(site.latitude),
      longitude: String(site.longitude),
      ...Object.fromEntries(KEYS.map((k) => [k, site.values[k].value == null ? "" : String(site.values[k].value)])),
    });
    setView("analyse");
  }

  function printReport() {
    const previous = document.title;
    document.title = `OshadhiChain report - ${form.location}`;
    window.print();
    document.title = previous;
  }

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
            Preliminary screening tool. Scores come from prototype rules that have not been
            validated in the field. Confirm with a soil test before planting.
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
                  <label className="plain" htmlFor="example">Try an example</label>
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
                          id={name}
                          name={name}
                          type="number"
                          step="any"
                          value={form[name]}
                          onChange={update}
                          min={name === "latitude" ? -90 : -180}
                          max={name === "latitude" ? 90 : 180}
                        />
                      </div>
                    ))}
                  </div>
                  <button type="button" className="textbtn spaced" onClick={useMyLocation}>Use my current location</button>
                  {geoError && <p className="error">{geoError}</p>}
                </section>

                <form className="panel" onSubmit={(event) => event.preventDefault()}>
                  <div className="panel-head">
                    <h2>Land data</h2>
                    <button type="button" className="btn primary" onClick={() => fetchAll()} disabled={anyLoading || !validCoordinates(form)}>
                      {anyLoading ? "Fetching..." : "Fetch all data"}
                    </button>
                  </div>
                  <p className="hint">
                    Fetch values from satellite and climate datasets, or type your own. Only NDVI
                    describes your exact point. Soil pH is a model estimate, so a laboratory soil
                    test is more reliable.
                  </p>
                  {KEYS.map((key) => (
                    <DataRow
                      key={key}
                      field={key}
                      value={form[key]}
                      state={fetched[key] || {}}
                      source={sourceOf(key)}
                      score={data ? data.parameter_scores[DATASETS[key].reportKey] : null}
                      explanation={data?.parameter_explanations?.[DATASETS[key].reportKey]}
                      onChange={update}
                      onFetch={() => fetchDataset(key)}
                    />
                  ))}
                </form>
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
                <LocationMap latitude={form.latitude} longitude={form.longitude} onSelect={pickOnMap} />
                <section className="panel">
                  <h2>How the score works</h2>
                  <p className="plain-text">
                    Soil pH counts 35%, annual rainfall 40% and average temperature 25%. Each is
                    scored from 0 to 100 against a preferred range, then combined. Surface soil
                    moisture and NDVI are shown for context and do not change the score.
                    80 and above is high, 60 to 79.9 is moderate, and below 60 is low.
                  </p>
                </section>
              </div>
            </div>
          )}
        </main>

        <footer className="footer">
          OshadhiChain · Data: Sentinel-2, CHIRPS, ERA5-Land, NASA SMAP, OpenLandMap via Google Earth Engine
        </footer>
      </div>

      {data && <Report form={form} data={data} sourceOf={sourceOf} />}
    </>
  );
}

export default App;
