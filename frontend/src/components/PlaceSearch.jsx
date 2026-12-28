import { useRef, useState } from "react";
import { searchPlaces } from "../api";

export default function PlaceSearch({ onPick }) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const controller = useRef(null);

  async function submit(event) {
    event.preventDefault();
    if (query.trim().length < 3) return;
    controller.current?.abort();
    controller.current = new AbortController();
    setBusy(true);
    setError("");
    try {
      const found = await searchPlaces(query.trim(), controller.current.signal);
      setResults(found);
      if (found.length === 0) setError("No places found. Try a nearby town or district name.");
    } catch (err) {
      if (err.name !== "AbortError") {
        setResults(null);
        setError(err.message);
      }
    } finally {
      setBusy(false);
    }
  }

  function choose(place) {
    setResults(null);
    setQuery("");
    onPick(place);
  }

  return (
    <div>
      <label className="plain" htmlFor="place-search">Search for a place</label>
      <form className="search" onSubmit={submit}>
        <input
          id="place-search"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Town, district or village"
          autoComplete="off"
        />
        <button type="submit" className="btn" disabled={busy || query.trim().length < 3}>
          {busy ? "Searching" : "Search"}
        </button>
      </form>
      {error && <p className="error">{error}</p>}
      {results && results.length > 0 && (
        <ul className="results" aria-label="Search results">
          {results.map((place) => (
            <li key={`${place.latitude},${place.longitude}`}>
              <button type="button" onClick={() => choose(place)} title={place.full}>{place.name}</button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
