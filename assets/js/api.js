/* ==========================================================================
   FuturePath AI — Frontend REST API Client
   Communicates with the Flask + SQLite backend on the same origin.
   Gracefully signals offline/unavailable when index.html is opened via file://.
   ========================================================================== */

(function () {
  'use strict';

  const isHttp = window.location.protocol === 'http:' || window.location.protocol === 'https:';

  async function request(path, options = {}) {
    if (!isHttp) {
      const err = new Error('Backend API requires running the Flask server (python app.py).');
      err.offline = true;
      throw err;
    }

    const config = {
      method: options.method || 'GET',
      credentials: 'same-origin',
      headers: {
        Accept: 'application/json',
        ...(options.body ? { 'Content-Type': 'application/json' } : {}),
        ...(options.headers || {})
      },
      body: options.body ? JSON.stringify(options.body) : undefined
    };

    let response;
    try {
      response = await fetch(path, config);
    } catch {
      const err = new Error('Unable to reach FuturePath AI server. Please ensure Flask is running.');
      err.offline = true;
      throw err;
    }

    let payload = null;
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }

    if (!response.ok) {
      const err = new Error(
        (payload && payload.message) || `Request failed with status ${response.status}.`
      );
      err.status = response.status;
      err.errors = (payload && payload.errors) || {};
      throw err;
    }

    return payload;
  }

  window.FuturePathAPI = {
    isAvailable: isHttp,
    health: () => request('/api/health'),
    me: () => request('/api/auth/me'),
    register: (data) => request('/api/auth/register', { method: 'POST', body: data }),
    login: (data) => request('/api/auth/login', { method: 'POST', body: data }),
    logout: () => request('/api/auth/logout', { method: 'POST' }),
    getProfile: () => request('/api/profile'),
    createProfile: (data) => request('/api/profile', { method: 'POST', body: data }),
    updateProfile: (data, partial = false) =>
      request('/api/profile', { method: partial ? 'PATCH' : 'PUT', body: data }),
    listSkills: () => request('/api/skills'),
    listCareerGoals: () => request('/api/career-goals'),
    listOpportunities: (category, q) => {
      const params = new URLSearchParams();
      if (category && category !== 'all') params.set('category', category);
      if (q) params.set('q', q);
      const qs = params.toString();
      return request(`/api/opportunities${qs ? `?${qs}` : ''}`);
    },
    getProgress: () => request('/api/progress'),
    saveProgress: (task_code, is_completed, notes = '') =>
      request('/api/progress', {
        method: 'POST',
        body: { task_code, is_completed, notes }
      }),
    listNotices: () => request('/api/notices'),
    saveNotice: (notice) => request('/api/notices', { method: 'POST', body: notice }),
    analyzeIntelligence: (payload = {}) =>
      request('/api/intelligence/analyze', { method: 'POST', body: payload }),
    getRecommendations: (career_goal_slug, category) => {
      const params = new URLSearchParams();
      if (career_goal_slug) params.set('career_goal_slug', career_goal_slug);
      if (category && category !== 'all') params.set('category', category);
      const qs = params.toString();
      return request(`/api/intelligence/recommendations${qs ? `?${qs}` : ''}`);
    }
  };
})();
