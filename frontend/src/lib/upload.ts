/** Hash in the browser so the server can verify integrity of the stored object (A.8.24). */
export async function sha256Hex(file: File): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", await file.arrayBuffer());
  return Array.from(new Uint8Array(digest))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

/** PUT the file straight to object storage using the pre-signed URL from `requestUploadUrl`. */
export async function putToStorage(url: string, file: File, headers: Record<string, unknown>) {
  const res = await fetch(url, {
    method: "PUT",
    body: file,
    headers: Object.fromEntries(Object.entries(headers).map(([k, v]) => [k, String(v)])),
  });
  if (!res.ok) throw new Error(`Upload failed (${res.status})`);
}
