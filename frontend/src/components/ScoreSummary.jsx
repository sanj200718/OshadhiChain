export default function ScoreSummary({ report, weakest, onSave, onPrint, savedNote, onShowCompare }) {
  const data = report?.data;

  if (!data && report?.error) {
    return (
      <section className="panel">
        <h2>Suitability score</h2>
        <p className="error">{report.error}</p>
      </section>
    );
  }

  if (!data) {
    return (
      <section className="panel">
        <h2>Suitability score</h2>
        <p className="empty">
          Pick a location, press <b>Fetch all data</b>, and the score appears here.
          You can also type soil pH, season rainfall and season temperature yourself.
        </p>
      </section>
    );
  }

  const { prototype_score: score, category } = data;
  const busy = report.busy;
  const missing = data.scoring_method.factors_missing;

  return (
    <section className={`panel tier-${category.toLowerCase()}`} aria-live="polite">
      <h2>Suitability score</h2>
      <div className={`score-body ${busy ? "busy" : ""}`}>
        <div className="score-line">
          <span className="score-number">{score}</span>
          <span className="score-of">out of 100</span>
          <span className="score-category">{category} suitability</span>
        </div>

        <div className="scale" aria-hidden="true">
          <i className="low" /><i className="mod" /><i className="high" />
          <b style={{ left: `${score}%` }} />
        </div>
        <div className="scale-labels" aria-hidden="true">
          <span style={{ left: 0 }}>Low</span>
          <span style={{ left: "60%" }}>60</span>
          <span style={{ left: "80%" }}>80</span>
          <span style={{ right: 0 }}>High</span>
        </div>

        <p className="weakest">{weakest}</p>
        {missing.length > 0 && (
          <p className="hint">Soil texture is not set, so the score uses the other three factors.</p>
        )}
        <p className="hint">Crop season: {data.season.label}.</p>
      </div>

      <div className="actions">
        <button type="button" className="btn primary" onClick={onSave} disabled={busy}>Save to comparison</button>
        <button type="button" className="btn" onClick={onPrint} disabled={busy}>Download report (PDF)</button>
      </div>
      {savedNote && (
        <p className="saved">
          {savedNote}{" "}
          <button type="button" className="textbtn" onClick={onShowCompare}>View comparison</button>
        </p>
      )}
    </section>
  );
}
