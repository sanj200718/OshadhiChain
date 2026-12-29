import { DATASETS, KEYS } from "../datasets";
import { areaHa } from "../geo";
import SeasonChart from "./SeasonChart";

// Shown only when printing or saving as PDF.
export default function Report({ form, data, sourceOf, climate }) {
  const date = new Date().toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" });
  const weights = data.scoring_method.weights;
  const drainage = data.context.drainage;

  return (
    <article className="print-only report">
      <header>
        <h1>Ashwagandha land suitability report</h1>
        <p>OshadhiChain, Module 4 (preliminary screening) · Prepared {date}</p>
      </header>

      <section>
        <h2>Location</h2>
        <p>
          <strong>{form.location}</strong><br />
          Latitude {form.latitude}, longitude {form.longitude}
          {form.plot ? `. Drawn plot of ${areaHa(form.plot).toFixed(1)} ha.` : ""}
          <br />Crop season assumed: {data.season.label} (about six months from sowing).
        </p>
      </section>

      <section>
        <h2>Result</h2>
        <p className="report-score">
          <strong>{data.prototype_score}</strong> out of 100: {data.category} suitability
        </p>
        <p>
          The score combines {Object.entries(weights).map(([k, w]) => `${k.replace("_", " ")} (${Math.round(w * 100)}%)`).join(", ")}.
          Context indicators do not change it. Moderate means 60 to 79.9; high means 80 or above.
        </p>
      </section>

      <section>
        <h2>Inputs and how each scored</h2>
        <table>
          <thead>
            <tr><th>Parameter</th><th>Value</th><th>Where it came from</th><th>Preferred</th><th>Score</th></tr>
          </thead>
          <tbody>
            {KEYS.map((key) => {
              const d = DATASETS[key];
              const raw = form[key];
              const score = d.scored ? data.parameter_scores[d.reportKey] : null;
              return (
                <tr key={key}>
                  <td>{d.label}</td>
                  <td>{raw === "" ? "Not provided" : `${raw}${d.unit ? ` ${d.unit}` : ""}`}</td>
                  <td>
                    {raw === "" ? "None" : sourceOf(key) ? `${d.origin} (${d.kind.toLowerCase()}, ${d.resolution})` : "Entered by user"}
                  </td>
                  <td>{d.scored ? d.idealText : "Not scored"}</td>
                  <td>{score != null ? `${score.toFixed(0)} / 100` : "Context only"}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
        {drainage && <p>Drainage indicator (rule of thumb): {drainage.level} risk. {drainage.reason}</p>}
      </section>

      {climate && (
        <section>
          <h2>Rain and temperature through the year</h2>
          <SeasonChart monthly={climate.monthly} seasonMonths={climate.season_months} />
          <p>
            Averaged over {climate.seasons_used} seasons ({climate.period}). Season rainfall ranged from{" "}
            {climate.season_rainfall_range[0]} to {climate.season_rainfall_range[1]} mm between years.
            Rain in the last two months of the season averaged {climate.final_months_rain_mm} mm;
            the crop prefers a relatively dry season.
          </p>
        </section>
      )}

      <section>
        <h2>Interpretation notes</h2>
        <ul>
          {["soil_ph", "soil_texture", "rainfall", "temperature"].map((name) => (
            <li key={name}>{data.parameter_explanations[name]}</li>
          ))}
        </ul>
      </section>

      <section>
        <h2>Limitations</h2>
        <p>{data.warning}</p>
        <p>
          Soil pH and texture are machine-learning estimates from a global soil map, not measured from
          satellite images and not laboratory results. {data.scoring_method.reference_basis}
        </p>
      </section>
    </article>
  );
}
