import { DATASETS, KEYS } from "../datasets";

// Shown only when printing or saving as PDF.
export default function Report({ form, data, sourceOf }) {
  const date = new Date().toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" });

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
        </p>
      </section>

      <section>
        <h2>Result</h2>
        <p className="report-score">
          <strong>{data.prototype_score}</strong> out of 100: {data.category} suitability
        </p>
        <p>
          The score combines soil pH (35%), annual rainfall (40%) and average temperature (25%).
          Soil moisture and NDVI are shown for context and do not change it.
          Moderate means 60 to 79.9; high means 80 or above.
        </p>
      </section>

      <section>
        <h2>Inputs and how each scored</h2>
        <table>
          <thead>
            <tr><th>Parameter</th><th>Value</th><th>Where it came from</th><th>Preferred range</th><th>Score</th></tr>
          </thead>
          <tbody>
            {KEYS.map((key) => {
              const d = DATASETS[key];
              const source = sourceOf(key);
              const score = d.scored ? data.parameter_scores[d.reportKey] : null;
              const raw = form[key];
              return (
                <tr key={key}>
                  <td>{d.label}</td>
                  <td>{raw === "" ? "Not provided" : `${raw}${d.unit ? ` ${d.unit}` : ""}`}</td>
                  <td>
                    {raw === ""
                      ? "None"
                      : source
                        ? `${d.origin} (${d.kind.toLowerCase()}, ${d.resolution} pixels)`
                        : "Entered by user"}
                  </td>
                  <td>{d.scored ? d.idealText : "Not scored"}</td>
                  <td>{score != null ? `${score.toFixed(0)} / 100` : "Context only"}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </section>

      <section>
        <h2>Interpretation notes</h2>
        <ul>
          {["soil_ph", "rainfall", "temperature"].map((name) => (
            <li key={name}>{data.parameter_explanations[name]}</li>
          ))}
        </ul>
      </section>

      <section>
        <h2>Limitations</h2>
        <p>{data.warning}</p>
        <p>
          Soil pH is a machine-learning estimate from a global soil map, not measured from satellite
          images and not a laboratory result. {data.scoring_method.reference_basis}
        </p>
      </section>
    </article>
  );
}
