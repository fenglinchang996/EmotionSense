async function parseErrorMessage(response: Response, errorPrefix: string): Promise<string> {
  try {
    const data = await response.json();
    if (typeof data?.detail === "string") {
      return `${errorPrefix}: ${data.detail}`;
    }
    if (Array.isArray(data?.detail)) {
      const messages = data.detail
        .map((item: { msg?: unknown }) => (typeof item?.msg === "string" ? item.msg : null))
        .filter((msg: string | null): msg is string => Boolean(msg));
      if (messages.length > 0) {
        return `${errorPrefix}: ${messages.join("; ")}`;
      }
    }
  } catch {
    // ignore non-JSON error body
  }
  return `${errorPrefix}: HTTP ${response.status}`;
}

export async function requestJson<T>(
  url: string,
  errorPrefix: string,
  init?: RequestInit,
): Promise<T> {
  const response = await fetch(url, init);

  if (!response.ok) {
    throw new Error(await parseErrorMessage(response, errorPrefix));
  }

  return response.json() as Promise<T>;
}
