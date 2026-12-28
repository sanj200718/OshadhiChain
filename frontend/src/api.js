const API_URL = import.meta.env.VITE_API_URL || "/api";

export async function request(path, options) {
  let response;
  try {
    response = await fetch(`${API_URL}/${path}`, options);
  } catch {
    throw new Error("Cannot reach the server. Check your connection and try again.");
  }
  const data = await response.json().catch(() => null);
  if (!response.ok || !data) {
    const detail = data?.detail;
    const first = Array.isArray(detail) ? detail[0] : null;
    throw new Error(
      typeof detail === "string"
        ? detail
        : first
          ? `${first.loc?.at(-1) ?? "Input"}: ${first.msg}`
          : "The request failed."
    );
  }
  return data;
}

export const isFilled = (text) => String(text).trim() !== "" && Number.isFinite(Number(text));
export const toNumberOrNull = (text) => (String(text).trim() === "" ? null : Number(text));

export function validCoordinates({ latitude, longitude }) {
  const inRange = (text, limit) => String(text).trim() !== "" && Math.abs(Number(text)) <= limit;
  return inRange(latitude, 90) && inRange(longitude, 180);
}
