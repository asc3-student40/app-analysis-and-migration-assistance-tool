class ApiClient {
  constructor(baseUrl = "") {
    this.baseUrl = baseUrl;
  }

  async request(path, options = {}) {
    const response = await fetch(`${this.baseUrl}${path}`, options);
    const contentType = response.headers.get("content-type") || "";

    let payload = null;
    if (contentType.includes("application/json")) {
      payload = await response.json();
    } else {
      payload = await response.text();
    }

    if (!response.ok) {
      const detail = this.extractError(payload) || `Request failed with status ${response.status}`;
      const error = new Error(detail);
      error.status = response.status;
      error.payload = payload;
      throw error;
    }

    return payload;
  }

  extractError(payload) {
    if (!payload) {
      return "Unknown error";
    }
    if (typeof payload === "string") {
      return payload;
    }
    if (payload.detail) {
      return String(payload.detail);
    }
    if (payload.error) {
      return String(payload.error);
    }
    return JSON.stringify(payload);
  }

  assessment(teamName) {
    return this.request(`/assessment/${encodeURIComponent(teamName)}`);
  }

  startAssessment(teamName) {
    return this.request(`/assessment/start/${encodeURIComponent(teamName)}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
    });
  }

  assessmentStatus(requestId) {
    return this.request(`/assessment/status/${encodeURIComponent(requestId)}`);
  }

  analyze(teamName) {
    return this.request(`/analyze/${encodeURIComponent(teamName)}`);
  }

  appCloudReadiness(teamName) {
    return this.request(`/app-cloud-readiness/${encodeURIComponent(teamName)}`);
  }

  techstack(teamName) {
    const params = new URLSearchParams({ team: teamName });
    return this.request(`/techstack?${params.toString()}`);
  }

  techQuery(query) {
    const params = new URLSearchParams({ query });
    return this.request(`/tech-query?${params.toString()}`);
  }
}

window.apiClient = new ApiClient();
