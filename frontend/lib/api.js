const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function fetchVideos() {
  try {
    const res = await fetch(`${API_BASE}/api/videos`);
    if (!res.ok) {
      return [];
    }
    const payload = await res.json();
    return payload.videos || [];
  } catch (err) {
    return [];
  }
}

export async function uploadVideo(file) {
  try {
    const formData = new FormData();
    formData.append("file", file);
    const res = await fetch(`${API_BASE}/api/upload`, {
      method: "POST",
      body: formData,
    });
    if (!res.ok) {
      throw new Error("upload failed");
    }
    return res.json();
  } catch (err) {
    throw new Error("backend unreachable");
  }
}

export async function generateReport() {
  const res = await fetch(`${API_BASE}/api/report`);
  if (!res.ok) {
    throw new Error("report failed");
  }
  return res.json();
}

export async function downloadReport() {
  const res = await fetch(`${API_BASE}/api/report/download`);
  if (!res.ok) {
    throw new Error("download failed");
  }
  const text = await res.text();
  const disposition = res.headers.get("content-disposition") || "";
  const match = disposition.match(/filename="?([^";]+)"?/i);
  const filename = match ? match[1] : "report.txt";
  return { text, filename };
}
