/* ==========================================================================
   FuturePath AI — Interactive Application Logic
   Clean, dependency-free vanilla JS with localStorage persistence.
   ========================================================================== */

(function () {
  'use strict';

  const STORAGE_KEY = 'futurepath_ai_state_v1';
  const DATA = window.FUTUREPATH_DATA;
  const API = window.FuturePathAPI;
  const GAUGE_CIRCUMFERENCE = 2 * Math.PI * 48; // r = 48 => ~301.59
  let isAuthenticated = false;
  let backendOnline = false;
  let intelligenceData = null;
  let intelTimer = null;

  const defaultState = {
    role: 'fullstack',
    skillsByRole: {},
    savedOpps: ['opp-1'],
    completedTasks: {},
    profile: null,
    chatHistory: [
      {
        sender: 'bot',
        text: 'Welcome to FuturePath AI Campus Assistant! Ask me about internship prep, active scholarships, your top skill gaps, resume tips, or balancing exams and projects.'
      }
    ],
    oppFilter: 'all',
    oppSearch: '',
    lastParsedNotice: null
  };

  function loadState() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return structuredCloneSafe(defaultState);
      const parsed = JSON.parse(raw);
      return {
        ...structuredCloneSafe(defaultState),
        ...parsed,
        skillsByRole: parsed.skillsByRole || {},
        completedTasks: parsed.completedTasks || {},
        savedOpps: Array.isArray(parsed.savedOpps) ? parsed.savedOpps : ['opp-1'],
        chatHistory: Array.isArray(parsed.chatHistory) && parsed.chatHistory.length
          ? parsed.chatHistory
          : defaultState.chatHistory.slice()
      };
    } catch {
      return structuredCloneSafe(defaultState);
    }
  }

  function structuredCloneSafe(obj) {
    return JSON.parse(JSON.stringify(obj));
  }

  const state = loadState();

  function saveState() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch {
      // Gracefully ignore storage quota / privacy mode issues
    }
  }

  function getSelectedSkills(roleId) {
    const role = DATA.roles[roleId] || DATA.roles.fullstack;
    if (!Array.isArray(state.skillsByRole[role.id])) {
      state.skillsByRole[role.id] = role.defaultSelected.slice();
    }
    return state.skillsByRole[role.id];
  }

  function escapeHtml(value) {
    return String(value)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function showToast(message) {
    const container = document.getElementById('toastContainer');
    if (!container) return;
    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => {
      toast.classList.add('is-leaving');
      setTimeout(() => toast.remove(), 250);
    }, 3200);
  }

  function computeRoleMetrics(roleId) {
    const role = DATA.roles[roleId] || DATA.roles.fullstack;
    const selected = getSelectedSkills(role.id);

    // Use live Scikit-learn TF-IDF + Cosine Similarity results when available
    if (
      intelligenceData &&
      intelligenceData.skill_gap &&
      intelligenceData.skill_gap.career_goal.slug === role.id
    ) {
      const sg = intelligenceData.skill_gap;
      return {
        role,
        selected,
        matched: sg.matched_skills.map((m) => m.skill),
        matchedDetails: sg.matched_skills,
        missing: sg.missing_skills,
        strengthen: sg.strengthen_skills || [],
        learningOrder: sg.suggested_learning_order || [],
        tfidfSimilarity: sg.tfidf_similarity,
        pct: sg.skill_development_percentage,
        portfolioFit: sg.portfolio_fit,
        tier: sg.tier,
        boosted: sg.progress_boosted_skills || [],
        fromEngine: true
      };
    }

    const matched = role.coreSkills.filter((skill) => selected.includes(skill));
    const missing = role.coreSkills.filter((skill) => !selected.includes(skill));
    const pct = Math.round((matched.length / role.coreSkills.length) * 100);
    const portfolioFit = Math.min(98, Math.max(32, Math.round(role.portfolioScore * 0.65 + pct * 0.42)));

    let tier = 'Getting Started';
    if (pct >= 85) tier = 'Placement Ready';
    else if (pct >= 65) tier = 'Strong Momentum';
    else if (pct >= 40) tier = 'Building Momentum';

    return {
      role,
      selected,
      matched,
      matchedDetails: matched.map((skill) => ({ skill, proficiency: 'Intermediate', boosted_by_progress: false })),
      missing,
      strengthen: [],
      learningOrder: missing.map((skill, idx) => ({
        order: idx + 1,
        skill,
        status: 'Missing',
        reason: 'Required core competency.'
      })),
      tfidfSimilarity: null,
      pct,
      portfolioFit,
      tier,
      boosted: [],
      fromEngine: false
    };
  }

  function computeOpportunityMatch(opp) {
    if (typeof opp.matching_score === 'number') return opp.matching_score;
    const userSkills = new Set(getSelectedSkills(state.role));
    Object.values(state.skillsByRole).forEach((arr) => {
      if (Array.isArray(arr)) arr.forEach((s) => userSkills.add(s));
    });
    const overlap = opp.skills.filter((s) => userSkills.has(s)).length;
    const base = 52 + Math.round((overlap / Math.max(1, opp.skills.length)) * 44);
    return Math.min(98, base);
  }

  function scheduleIntelligenceRefresh(immediate = false) {
    if (!backendOnline || !API || !API.isAvailable) return;
    if (intelTimer) clearTimeout(intelTimer);
    const run = async () => {
      try {
        const completedList = Object.entries(state.completedTasks)
          .filter(([, done]) => Boolean(done))
          .map(([code]) => code);
        const res = await API.analyzeIntelligence({
          career_goal_slug: state.role,
          technical_skills: getSelectedSkills(state.role),
          skill_proficiency: state.profile?.skill_proficiency || {},
          branch: state.profile?.major || 'Computer Science',
          academic_year: state.profile?.year || '3rd Year',
          cgpa: state.profile?.cgpa === '' ? null : state.profile?.cgpa,
          career_interests: state.profile?.career_interests || [],
          career_goals_text: state.profile?.career_goals_text || '',
          completed_tasks: completedList
        });
        intelligenceData = res;
        if (Array.isArray(res.opportunities) && res.opportunities.length) {
          DATA.opportunities = res.opportunities;
        }
        syncAllModules(true);
      } catch {
        // Silently retain last valid view if request fails
      }
    };
    if (immediate) run();
    else intelTimer = setTimeout(run, 180);
  }

  function setGaugeValue(circleEl, percentEl, pct) {
    if (!circleEl || !percentEl) return;
    const clamped = Math.max(0, Math.min(100, pct));
    const offset = GAUGE_CIRCUMFERENCE - (clamped / 100) * GAUGE_CIRCUMFERENCE;
    circleEl.style.strokeDasharray = `${GAUGE_CIRCUMFERENCE}`;
    circleEl.style.strokeDashoffset = `${offset}`;
    percentEl.textContent = `${clamped}%`;
  }

  function downloadFile(filename, content, mimeType) {
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  function generateIcs(title, description, yyyymmdd) {
    const cleanDate = yyyymmdd || '20270115';
    const ics = [
      'BEGIN:VCALENDAR',
      'VERSION:2.0',
      'PRODID:-//FuturePath AI//Campus Notice Reminder//EN',
      'BEGIN:VEVENT',
      `UID:${Date.now()}@futurepath.ai`,
      `DTSTAMP:${cleanDate}T090000Z`,
      `DTSTART;VALUE=DATE:${cleanDate}`,
      `SUMMARY:${title.replace(/\r?\n/g, ' ')}`,
      `DESCRIPTION:${description.replace(/\r?\n/g, ' ')}`,
      'END:VEVENT',
      'END:VCALENDAR'
    ].join('\r\n');
    downloadFile('futurepath-deadline-reminder.ics', ics, 'text/calendar;charset=utf-8');
    showToast('Calendar reminder (.ics) downloaded!');
  }

  /* ========================================================================
     Navigation, Scroll Spy & Mobile Drawer
     ======================================================================== */
  function initNavigation() {
    const header = document.getElementById('siteHeader');
    const toggle = document.getElementById('mobileMenuToggle');
    const drawer = document.getElementById('mobileDrawer');
    const navLinks = Array.from(document.querySelectorAll('.nav-link[data-nav]'));
    const sections = navLinks
      .map((link) => document.getElementById(link.dataset.nav))
      .filter(Boolean);

    function closeDrawer() {
      drawer.classList.remove('is-open');
      toggle.classList.remove('is-open');
      toggle.setAttribute('aria-expanded', 'false');
      drawer.setAttribute('aria-hidden', 'true');
    }

    toggle.addEventListener('click', () => {
      const open = drawer.classList.toggle('is-open');
      toggle.classList.toggle('is-open', open);
      toggle.setAttribute('aria-expanded', String(open));
      drawer.setAttribute('aria-hidden', String(!open));
    });

    drawer.querySelectorAll('a').forEach((link) => {
      link.addEventListener('click', closeDrawer);
    });

    document.getElementById('btnMobileLogin').addEventListener('click', () => {
      closeDrawer();
      openModal('loginModal');
    });

    document.getElementById('btnMobileGetStarted').addEventListener('click', () => {
      closeDrawer();
      openOnboardingModal();
    });

    const mobileLogoutBtn = document.getElementById('btnMobileLogout');
    if (mobileLogoutBtn) {
      mobileLogoutBtn.addEventListener('click', () => {
        closeDrawer();
        document.getElementById('btnLogout').click();
      });
    }

    window.addEventListener('scroll', () => {
      header.classList.toggle('is-scrolled', window.scrollY > 18);

      const scrollPos = window.scrollY + 140;
      let activeId = 'home';
      sections.forEach((sec) => {
        if (sec.offsetTop <= scrollPos) activeId = sec.id;
      });
      navLinks.forEach((link) => {
        link.classList.toggle('is-active', link.dataset.nav === activeId);
      });
    }, { passive: true });
  }

  /* ========================================================================
     Profile UI Synchronization
     ======================================================================== */
  function renderProfileUI() {
    const navActions = document.getElementById('navActions');
    const navUser = document.getElementById('navUser');
    const navUserAvatar = document.getElementById('navUserAvatar');
    const navUserName = document.getElementById('navUserName');
    const navUserRole = document.getElementById('navUserRole');
    const heroGreetingText = document.getElementById('heroGreetingText');
    const labProfileText = document.getElementById('labProfileText');
    const mobileGuest = document.getElementById('mobileDrawerGuestActions');
    const mobileUser = document.getElementById('mobileDrawerUserActions');

    if (state.profile && state.profile.name) {
      const parts = state.profile.name.trim().split(/\s+/);
      const initials = parts.slice(0, 2).map((p) => p[0].toUpperCase()).join('');
      const roleTitle = (DATA.roles[state.role] || DATA.roles.fullstack).title;

      navActions.classList.add('hidden');
      navUser.classList.remove('hidden');
      if (mobileGuest) mobileGuest.classList.add('hidden');
      if (mobileUser) mobileUser.classList.remove('hidden');
      navUserAvatar.textContent = initials || 'FP';
      navUserName.textContent = parts[0];
      navUserRole.textContent = roleTitle;

      heroGreetingText.textContent = `Welcome back, ${parts[0]} · Tracking ${roleTitle} readiness`;
      labProfileText.textContent = `Signed in: ${parts[0]} (${state.profile.year || 'Student'})`;
    } else {
      navActions.classList.remove('hidden');
      navUser.classList.add('hidden');
      if (mobileGuest) mobileGuest.classList.remove('hidden');
      if (mobileUser) mobileUser.classList.add('hidden');
      heroGreetingText.textContent = 'No credit card needed · Personalized in under 2 minutes';
      labProfileText.textContent = 'Exploring as Guest';
    }
  }

  /* ========================================================================
     Hero Console Preview
     ======================================================================== */
  function renderHeroConsole() {
    const select = document.getElementById('heroRoleSelect');
    if (select && select.value !== state.role) select.value = state.role;

    const { role, matched, missing, pct, portfolioFit } = computeRoleMetrics(state.role);

    setGaugeValue(
      document.getElementById('heroGaugeCircle'),
      document.getElementById('heroGaugePercent'),
      pct
    );

    document.getElementById('heroScoreTitle').textContent = role.title;
    document.getElementById('heroScoreSubtitle').textContent =
      `You match ${matched.length} of ${role.coreSkills.length} core industry benchmarks.`;
    document.getElementById('heroBarCore').style.width = `${pct}%`;
    document.getElementById('heroBarPortfolio').style.width = `${portfolioFit}%`;

    const gapChips = document.getElementById('heroGapChips');
    if (missing.length === 0) {
      gapChips.innerHTML = `<span class="skill-chip matched">All core skills matched!</span>`;
    } else {
      gapChips.innerHTML = missing
        .slice(0, 4)
        .map((skill) => `<span class="skill-chip missing">+ ${escapeHtml(skill)}</span>`)
        .join('');
    }

    // Top 3 Matches inside console
    const matchesList = document.getElementById('heroMatchesList');
    const ranked = DATA.opportunities
      .map((opp) => ({ opp, score: computeOpportunityMatch(opp) }))
      .sort((a, b) => b.score - a.score)
      .slice(0, 3);

    matchesList.innerHTML = ranked
      .map(
        ({ opp, score }) => `
        <div class="console-match-item">
          <div>
            <h4>${escapeHtml(opp.title)}</h4>
            <span>${escapeHtml(opp.org)} · Due ${escapeHtml(opp.deadlineLabel)}</span>
          </div>
          <span class="match-score-pill">${score}% Fit</span>
        </div>`
      )
      .join('');
  }

  function initHeroConsole() {
    const tabs = document.querySelectorAll('[data-console-tab]');
    const panels = document.querySelectorAll('[data-console-panel]');

    tabs.forEach((tab) => {
      tab.addEventListener('click', () => {
        const target = tab.dataset.consoleTab;
        tabs.forEach((t) => {
          const active = t === tab;
          t.classList.toggle('is-active', active);
          t.setAttribute('aria-selected', String(active));
        });
        panels.forEach((p) => {
          p.classList.toggle('is-active', p.dataset.consolePanel === target);
        });
      });
    });

    document.getElementById('heroRoleSelect').addEventListener('change', (e) => {
      state.role = e.target.value;
      saveState();
      syncAllModules();
      showToast(`Target track updated to ${DATA.roles[state.role].title}`);
    });

    document.getElementById('btnHeroDownloadIcs').addEventListener('click', () => {
      generateIcs(
        'Merit-cum-Means Scholarship Renewal Deadline',
        'Submit transcript, fee receipt, and income certificate on Academic Portal.',
        '20270112'
      );
    });

    const miniChat = document.getElementById('heroMiniChat');
    document.querySelectorAll('[data-hero-prompt]').forEach((chip) => {
      chip.addEventListener('click', () => {
        const prompt = chip.dataset.heroPrompt;
        const userEl = document.createElement('div');
        userEl.className = 'chat-bubble user';
        userEl.textContent = prompt;
        miniChat.appendChild(userEl);

        const botEl = document.createElement('div');
        botEl.className = 'chat-bubble bot';
        botEl.innerHTML = `<span class="chat-sender">FuturePath AI</span>${escapeHtml(getAssistantReply(prompt))}`;
        miniChat.appendChild(botEl);
        miniChat.scrollTop = miniChat.scrollHeight;
      });
    });
  }

  /* ========================================================================
     Interactive Feature Lab Tabs & Jump Links
     ======================================================================== */
  function activateLabTab(tabName, shouldScroll = false) {
    const tabs = document.querySelectorAll('[data-lab-tab]');
    const panels = document.querySelectorAll('[data-lab-panel]');
    tabs.forEach((t) => {
      const active = t.dataset.labTab === tabName;
      t.classList.toggle('is-active', active);
      t.setAttribute('aria-selected', String(active));
    });
    panels.forEach((p) => {
      p.classList.toggle('is-active', p.dataset.labPanel === tabName);
    });
    if (shouldScroll) {
      document.getElementById('feature-lab').scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }

  function initLabTabs() {
    document.querySelectorAll('[data-lab-tab]').forEach((tab) => {
      tab.addEventListener('click', () => activateLabTab(tab.dataset.labTab, false));
    });

    document.querySelectorAll('[data-jump-lab]').forEach((trigger) => {
      trigger.addEventListener('click', (e) => {
        e.stopPropagation();
        activateLabTab(trigger.dataset.jumpLab, true);
      });
    });
  }

  /* ========================================================================
     Module 1: Skill Gap Analyzer
     ======================================================================== */
  function renderSkillGapLab() {
    const select = document.getElementById('labRoleSelect');
    if (select && select.value !== state.role) select.value = state.role;

    const { role, selected, matched, matchedDetails, missing, learningOrder, tfidfSimilarity, pct, tier, fromEngine } = computeRoleMetrics(state.role);
    document.getElementById('skillSelectedCount').textContent = `${matched.length} of ${role.coreSkills.length} matched`;

    const grid = document.getElementById('skillToggleGrid');
    grid.innerHTML = role.coreSkills
      .map((skill) => {
        const isSelected = selected.includes(skill);
        return `<button type="button" class="skill-toggle-btn ${isSelected ? 'is-selected' : ''}" data-skill-toggle="${escapeHtml(skill)}" aria-pressed="${isSelected}">
          <span>${isSelected ? '✓' : '+'}</span> ${escapeHtml(skill)}
        </button>`;
      })
      .join('');

    grid.querySelectorAll('[data-skill-toggle]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const skill = btn.dataset.skillToggle;
        const list = getSelectedSkills(state.role);
        const idx = list.indexOf(skill);
        if (idx >= 0) list.splice(idx, 1);
        else list.push(skill);
        saveState();
        syncAllModules();
      });
    });

    setGaugeValue(
      document.getElementById('labGaugeCircle'),
      document.getElementById('labGaugePercent'),
      pct
    );

    const engineBadge = document.getElementById('labEngineBadge');
    if (engineBadge) {
      engineBadge.textContent = fromEngine && tfidfSimilarity !== null
        ? `TF-IDF Cosine: ${tfidfSimilarity}%`
        : 'Preview Mode';
    }

    document.getElementById('labReadinessTier').textContent = tier;
    document.getElementById('labReadinessTitle').textContent = `${role.title} Readiness`;
    document.getElementById('labReadinessMessage').textContent = missing.length
      ? `Skill development is at ${pct}%. Prioritize ${missing.slice(0, 2).join(' and ')} next to boost your match rating.`
      : 'Outstanding! You cover every core benchmark for this role—focus on portfolio polish and mock interviews.';

    document.getElementById('labMatchedList').innerHTML = matchedDetails.length
      ? matchedDetails
          .map((m) => {
            const label = m.boosted_by_progress ? `${m.skill} ↑` : m.skill;
            const title = m.boosted_by_progress ? `Boosted via completed roadmap task (${m.proficiency})` : m.proficiency;
            return `<span class="skill-chip matched" title="${escapeHtml(title)}">✓ ${escapeHtml(label)}</span>`;
          })
          .join('')
      : `<span class="skill-chip missing">No skills selected yet</span>`;

    document.getElementById('labMissingList').innerHTML = missing.length
      ? missing.map((s) => `<span class="skill-chip missing">+ ${escapeHtml(s)}</span>`).join('')
      : `<span class="skill-chip matched">Zero core gaps remaining</span>`;

    const orderList = document.getElementById('labLearningOrder');
    if (orderList) {
      orderList.innerHTML = learningOrder.length
        ? learningOrder
            .slice(0, 4)
            .map(
              (item) => `<li><strong>${escapeHtml(item.skill)}</strong> (${escapeHtml(item.status)})</li>`
            )
            .join('')
        : '<li><strong>All core skills covered</strong> — proceed to capstone & interviews.</li>';
    }

    document.getElementById('labRecommendationText').textContent = role.recommendation;
  }

  function initSkillGapLab() {
    document.getElementById('labRoleSelect').addEventListener('change', (e) => {
      state.role = e.target.value;
      saveState();
      syncAllModules();
    });

    document.getElementById('btnResetSkills').addEventListener('click', () => {
      state.skillsByRole[state.role] = DATA.roles[state.role].defaultSelected.slice();
      saveState();
      syncAllModules();
      showToast('Skill selection reset to baseline benchmark.');
    });

    document.getElementById('btnSyncRoadmap').addEventListener('click', () => {
      activateLabTab('roadmap', false);
      showToast(`Roadmap synced with your ${DATA.roles[state.role].title} gaps!`);
    });
  }

  /* ========================================================================
     Module 2: Opportunity Matcher
     ======================================================================== */
  function badgeClassForCategory(cat) {
    if (cat === 'Internship') return 'badge-teal';
    if (cat === 'Scholarship') return 'badge-navy';
    if (cat === 'Hackathon') return 'badge-amber';
    return 'badge-rose';
  }

  function eligBadgeClass(status) {
    if (status === 'Eligible') return 'eligible';
    if (status === 'Partially Eligible') return 'partial';
    return 'check';
  }

  function renderOpportunities() {
    const grid = document.getElementById('oppGrid');
    const savedCountEl = document.getElementById('savedOppCount');
    savedCountEl.textContent = String(state.savedOpps.length);

    document.querySelectorAll('[data-opp-filter]').forEach((pill) => {
      pill.classList.toggle('is-active', pill.dataset.oppFilter === state.oppFilter);
    });

    const query = state.oppSearch.trim().toLowerCase();
    const filtered = DATA.opportunities
      .map((opp) => ({ opp, score: computeOpportunityMatch(opp) }))
      .filter(({ opp }) => {
        if (state.oppFilter === 'saved' && !state.savedOpps.includes(opp.id)) return false;
        if (state.oppFilter !== 'all' && state.oppFilter !== 'saved' && opp.category !== state.oppFilter) return false;
        if (!query) return true;
        return (
          opp.title.toLowerCase().includes(query) ||
          opp.org.toLowerCase().includes(query) ||
          opp.category.toLowerCase().includes(query) ||
          opp.skills.some((s) => s.toLowerCase().includes(query))
        );
      })
      .sort((a, b) => b.score - a.score);

    if (!filtered.length) {
      grid.innerHTML = `<div class="empty-state">No matching opportunities found. Try clearing your filter or search query.</div>`;
      return;
    }

    grid.innerHTML = filtered
      .map(({ opp, score }) => {
        const isSaved = state.savedOpps.includes(opp.id);
        const eligStatus = opp.eligibility_status || 'Check Eligibility';
        const missingList = Array.isArray(opp.missing_requirements) && opp.missing_requirements.length
          ? opp.missing_requirements.slice(0, 2).join(', ')
          : 'None — meets listed requirements';
        const topReason = Array.isArray(opp.reasons) && opp.reasons.length
          ? opp.reasons[0]
          : 'Ranked using your selected role and skills.';
        return `
        <article class="opp-card">
          <div class="opp-card-top">
            <div class="opp-badges-group">
              <span class="badge ${badgeClassForCategory(opp.category)}">${escapeHtml(opp.category)}</span>
              <span class="elig-badge ${eligBadgeClass(eligStatus)}">${escapeHtml(eligStatus)}</span>
            </div>
            <span class="notice-date-pill">${escapeHtml(opp.deadlineLabel)}</span>
          </div>
          <h4>${escapeHtml(opp.title)}</h4>
          <div class="opp-org">${escapeHtml(opp.org)} · ${escapeHtml(opp.location)}</div>
          <div class="opp-match-bar">
            <div class="opp-match-bar-head">
              <span>${opp.score_breakdown ? `TF-IDF ${opp.score_breakdown.tfidf_similarity}%` : 'Profile Fit'}</span>
              <span>${score}% Match</span>
            </div>
            <div class="mini-track"><div class="mini-fill" style="width:${score}%"></div></div>
          </div>
          <div class="opp-intel-notes">
            <div><strong>Why:</strong> ${escapeHtml(topReason)}</div>
            <div class="${Array.isArray(opp.missing_requirements) && opp.missing_requirements.length ? 'opp-missing-line' : ''}">
              <strong>Missing:</strong> ${escapeHtml(missingList)}
            </div>
          </div>
          <div class="opp-meta-row">
            <strong>${escapeHtml(opp.stipend)}</strong>
          </div>
          <div class="opp-card-actions">
            <button type="button" class="btn btn-outline btn-sm" data-open-opp="${escapeHtml(opp.id)}">View Details</button>
            <button type="button" class="bookmark-btn ${isSaved ? 'is-saved' : ''}" data-save-opp="${escapeHtml(opp.id)}" aria-label="${isSaved ? 'Remove bookmark' : 'Bookmark opportunity'}">
              ${isSaved ? '★ Saved' : '☆ Save'}
            </button>
          </div>
        </article>`;
      })
      .join('');

    grid.querySelectorAll('[data-save-opp]').forEach((btn) => {
      btn.addEventListener('click', () => toggleSaveOpp(btn.dataset.saveOpp));
    });

    grid.querySelectorAll('[data-open-opp]').forEach((btn) => {
      btn.addEventListener('click', () => openOppDetailModal(btn.dataset.openOpp));
    });
  }

  function toggleSaveOpp(id) {
    const idx = state.savedOpps.indexOf(id);
    if (idx >= 0) {
      state.savedOpps.splice(idx, 1);
      showToast('Removed from saved opportunities.');
    } else {
      state.savedOpps.push(id);
      showToast('Opportunity bookmarked!');
    }
    saveState();
    renderOpportunities();
  }

  function openOppDetailModal(id) {
    const opp = DATA.opportunities.find((o) => o.id === id);
    if (!opp) return;
    const score = computeOpportunityMatch(opp);
    const isSaved = state.savedOpps.includes(opp.id);

    document.getElementById('oppModalBadges').innerHTML = `
      <span class="badge ${badgeClassForCategory(opp.category)}">${escapeHtml(opp.category)}</span>
      <span class="badge badge-teal">${score}% Match</span>
      ${opp.eligibility_status ? `<span class="elig-badge ${eligBadgeClass(opp.eligibility_status)}">${escapeHtml(opp.eligibility_status)}</span>` : ''}
    `;
    document.getElementById('oppModalTitle').textContent = opp.title;
    document.getElementById('oppModalOrg').textContent = `${opp.org} · ${opp.location}`;
    const breakdownHtml = opp.score_breakdown
      ? `<div class="detail-box"><strong>Score Breakdown (TF-IDF Engine):</strong> Skill Coverage ${opp.score_breakdown.skill_coverage}% · TF-IDF Cosine Similarity ${opp.score_breakdown.tfidf_similarity}% · Eligibility Fit ${opp.score_breakdown.eligibility_score}%</div>`
      : '';
    const reasonsHtml = Array.isArray(opp.reasons) && opp.reasons.length
      ? `<div class="detail-box"><strong>Why Recommended:</strong><ul style="margin:6px 0 0 18px;list-style:disc;">${opp.reasons.map((r) => `<li>${escapeHtml(r)}</li>`).join('')}</ul></div>`
      : '';
    const missingReqHtml = Array.isArray(opp.missing_requirements) && opp.missing_requirements.length
      ? `<div class="detail-box" style="border-color:rgba(217,119,6,0.3);background:#fffbeb;"><strong>Missing Requirements:</strong> ${escapeHtml(opp.missing_requirements.join(' · '))}</div>`
      : '';
    document.getElementById('oppModalBody').innerHTML = `
      <div class="detail-box" style="border-color:rgba(217,119,6,0.3);background:#fffbeb;"><strong>SAMPLE DATA:</strong> Demonstration entry only — not a real opportunity or official deadline.</div>
      <p>${escapeHtml(opp.summary)}</p>
      ${breakdownHtml}
      ${reasonsHtml}
      ${missingReqHtml}
      <div class="detail-box"><strong>Eligibility Criteria:</strong> ${escapeHtml(opp.eligibility)}</div>
      <div class="detail-box"><strong>Reward / Schedule:</strong> ${escapeHtml(opp.stipend)} · ${escapeHtml(opp.deadlineLabel)}</div>
      <div>
        <strong style="font-size:0.84rem;color:#0b1f3a;display:block;margin-bottom:6px;">Key Skills</strong>
        <div class="chip-row">${opp.skills.map((s) => `<span class="skill-chip ${Array.isArray(opp.missing_skills) && opp.missing_skills.includes(s) ? 'missing' : 'matched'}">${escapeHtml(s)}</span>`).join('')}</div>
      </div>
    `;

    const saveBtn = document.getElementById('btnOppModalSave');
    saveBtn.textContent = isSaved ? '★ Saved' : '☆ Bookmark';
    saveBtn.onclick = () => {
      toggleSaveOpp(opp.id);
      saveBtn.textContent = state.savedOpps.includes(opp.id) ? '★ Saved' : '☆ Bookmark';
    };

    document.getElementById('btnOppModalRemind').onclick = () => {
      generateIcs(opp.title, `${opp.org} (${opp.category}) — ${opp.summary}`, opp.deadline.replace(/-/g, ''));
    };

    openModal('oppModal');
  }

  function initOpportunities() {
    document.querySelectorAll('[data-opp-filter]').forEach((pill) => {
      pill.addEventListener('click', () => {
        state.oppFilter = pill.dataset.oppFilter;
        saveState();
        renderOpportunities();
      });
    });

    document.getElementById('oppSearchInput').addEventListener('input', (e) => {
      state.oppSearch = e.target.value;
      renderOpportunities();
    });
  }

  /* ========================================================================
     Module 3: Learning Roadmap
     ======================================================================== */
  function renderRoadmap() {
    const role = DATA.roles[state.role] || DATA.roles.fullstack;
    const allTasks = role.roadmap.flatMap((p) => p.tasks);
    const doneCount = allTasks.filter((t) => state.completedTasks[t.id]).length;
    const pct = allTasks.length ? Math.round((doneCount / allTasks.length) * 100) : 0;

    document.getElementById('roadmapTitle').textContent = `${role.title} Roadmap`;
    document.getElementById('roadmapSubtitle').textContent = role.subtitle;
    document.getElementById('roadmapProgressLabel').textContent = `${doneCount} of ${allTasks.length} milestones completed`;
    document.getElementById('roadmapProgressPercent').textContent = `${pct}%`;
    document.getElementById('roadmapProgressFill').style.width = `${pct}%`;

    const container = document.getElementById('roadmapPhases');
    const priorityMap = {};
    if (
      intelligenceData &&
      intelligenceData.roadmap &&
      intelligenceData.roadmap.career_goal_slug === role.id
    ) {
      intelligenceData.roadmap.tasks.forEach((t) => {
        priorityMap[t.task_code] = t.priority;
      });
    }

    container.innerHTML = role.roadmap
      .map(
        (phase) => `
        <div class="roadmap-phase-card">
          <div class="roadmap-phase-head">
            <h5>${escapeHtml(phase.phase)}</h5>
            <span class="badge badge-navy">${escapeHtml(phase.duration)}</span>
          </div>
          <div class="roadmap-task-list">
            ${phase.tasks
              .map((task) => {
                const checked = Boolean(state.completedTasks[task.id]);
                const pLabel = priorityMap[task.id] || (checked ? 'Completed' : 'Planned');
                const pClass = checked ? 'done' : (pLabel.includes('High Priority') ? 'high' : 'normal');
                return `
                <label class="roadmap-task ${checked ? 'is-done' : ''}">
                  <input type="checkbox" data-roadmap-task="${escapeHtml(task.id)}" ${checked ? 'checked' : ''} />
                  <span>
                    <span class="task-title">${escapeHtml(task.title)}</span>
                    <span class="task-meta">${escapeHtml(task.skill)} · Est. ${escapeHtml(task.hours)}<span class="task-priority-pill ${pClass}">${escapeHtml(pLabel)}</span></span>
                  </span>
                </label>`;
              })
              .join('')}
          </div>
        </div>`
      )
      .join('');

    container.querySelectorAll('[data-roadmap-task]').forEach((checkbox) => {
      checkbox.addEventListener('change', async () => {
        const taskCode = checkbox.dataset.roadmapTask;
        const done = checkbox.checked;
        state.completedTasks[taskCode] = done;
        saveState();
        renderRoadmap();
        if (backendOnline && isAuthenticated && API) {
          try {
            const res = await API.saveProgress(taskCode, done);
            if (res && res.intelligence) {
              intelligenceData = res.intelligence;
              if (Array.isArray(res.intelligence.opportunities)) {
                DATA.opportunities = res.intelligence.opportunities;
              }
              syncAllModules(true);
              showToast('Progress saved — skill gaps & opportunity matches recalculated!');
            }
          } catch {
            scheduleIntelligenceRefresh(true);
          }
        } else {
          scheduleIntelligenceRefresh(false);
        }
      });
    });
  }

  function initRoadmap() {
    document.getElementById('btnResetRoadmap').addEventListener('click', () => {
      const role = DATA.roles[state.role];
      role.roadmap.forEach((phase) => phase.tasks.forEach((t) => delete state.completedTasks[t.id]));
      saveState();
      renderRoadmap();
      showToast('Roadmap checklist reset.');
    });

    document.getElementById('btnExportRoadmap').addEventListener('click', () => {
      const role = DATA.roles[state.role];
      const lines = [
        `FUTUREPATH AI — ${role.title.toUpperCase()} STUDY PLAN`,
        `Tagline: Find Your Direction. Build Your Future. Discover Opportunities. Take the Next Step.`,
        '============================================================',
        ''
      ];
      role.roadmap.forEach((phase) => {
        lines.push(`${phase.phase} (${phase.duration})`);
        phase.tasks.forEach((t) => {
          const mark = state.completedTasks[t.id] ? '[x]' : '[ ]';
          lines.push(`  ${mark} ${t.title} (${t.skill}, ${t.hours})`);
        });
        lines.push('');
      });
      downloadFile(`futurepath-${role.id}-roadmap.txt`, lines.join('\n'), 'text/plain;charset=utf-8');
      showToast('Study plan (.txt) downloaded!');
    });
  }

  /* ========================================================================
     Module 4: Campus Assistant
     ======================================================================== */
  function getAssistantReply(query) {
    const q = query.toLowerCase();
    const { role, missing, pct } = computeRoleMetrics(state.role);

    if (q.includes('gap') || q.includes('skill') || q.includes('focus')) {
      return missing.length
        ? `For ${role.title}, you're currently at ${pct}% readiness. Prioritize ${missing.slice(0, 2).join(' and ')} first—closing those unlocks stronger matches in the Opportunity Matcher.`
        : `You're at 100% core skill readiness for ${role.title}! Focus next on deploying a capstone project and practicing system design or case-study walkthroughs.`;
    }

    if (q.includes('scholarship') || q.includes('grant') || q.includes('funding')) {
      return 'Two strong scholarships are open in Opportunity Matcher right now: the National Merit-cum-Means STEM Scholarship (₹1.2L/yr, due 14 Jan 2027) and the Women in Computing Leadership Grant (₹80k + mentorship, due 12 Feb 2027). Keep your marksheet and income certificate ready in PDF format.';
    }

    if (q.includes('internship') || q.includes('prep') || q.includes('plan')) {
      return `6-week internship sprint for ${role.title}: Weeks 1–2 polish core fundamentals & refresh 15 interview prompts; Weeks 3–4 build one measurable project addressing a real gap (${missing[0] || 'testing/deployment'}); Weeks 5–6 tailor your 1-page resume and apply early to top matches like NovaGrid Technologies.`;
    }

    if (q.includes('resume') || q.includes('cv')) {
      return 'Keep your student resume to 1 page, lead every bullet with an action verb + metric (e.g., "Reduced API load time by 34%"), place 2–3 deployed projects above coursework, and match keywords directly from the Opportunity Matcher listing.';
    }

    if (q.includes('exam') || q.includes('balance') || q.includes('time') || q.includes('hackathon')) {
      return 'Try the 70/20/10 semester split: 70% core academics & exam revision during midsem/endsem weeks, 20% steady roadmap milestones (3 focused hours/week), and 10% high-signal events like hackathons or applications exported directly from Notice Intelligence.';
    }

    if (q.includes('notice') || q.includes('deadline') || q.includes('circular')) {
      return 'Head to the Notice Intelligence tab and paste any college PDF or email text. It automatically detects the deadline, priority level, issuing department, eligibility rules, and gives you a one-click .ics calendar reminder.';
    }

    return `Great question! As your FuturePath AI assistant for ${role.title} (${pct}% ready), I recommend starting by checking your priority gaps (${missing.slice(0, 2).join(', ') || 'portfolio polish'}), bookmarking your top 2 opportunities, and converting upcoming circulars inside Notice Intelligence.`;
  }

  function renderChat() {
    const container = document.getElementById('assistantMessages');
    container.innerHTML = state.chatHistory
      .map(
        (msg) => `
        <div class="chat-bubble ${msg.sender === 'user' ? 'user' : 'bot'}">
          ${msg.sender === 'bot' ? '<span class="chat-sender">FuturePath AI</span>' : ''}
          ${escapeHtml(msg.text)}
        </div>`
      )
      .join('');
    container.scrollTop = container.scrollHeight;
  }

  function sendChatMessage(text) {
    const trimmed = text.trim();
    if (!trimmed) return;
    state.chatHistory.push({ sender: 'user', text: trimmed });
    const reply = getAssistantReply(trimmed);
    state.chatHistory.push({ sender: 'bot', text: reply });
    saveState();
    renderChat();
  }

  function initAssistant() {
    renderChat();
    const form = document.getElementById('assistantForm');
    const input = document.getElementById('assistantInput');

    form.addEventListener('submit', (e) => {
      e.preventDefault();
      sendChatMessage(input.value);
      input.value = '';
    });

    document.querySelectorAll('[data-chat-prompt]').forEach((btn) => {
      btn.addEventListener('click', () => sendChatMessage(btn.dataset.chatPrompt));
    });

    document.getElementById('btnClearChat').addEventListener('click', () => {
      state.chatHistory = defaultState.chatHistory.slice();
      saveState();
      renderChat();
      showToast('Conversation cleared.');
    });
  }

  /* ========================================================================
     Module 5: Notice Intelligence Parser
     ======================================================================== */
  function parseRawNotice(rawText) {
    const text = (rawText || '').trim();
    const lower = text.toLowerCase();

    // Category detection
    let category = 'Campus Notice';
    if (/placement|recruit|drive|interview|ats resume|ctc|package/.test(lower)) category = 'Placement Drive';
    else if (/scholarship|grant|stipend|merit-cum-means|financial aid/.test(lower)) category = 'Scholarship';
    else if (/hackathon|pitch|sprint|team of|prize pool|innovation/.test(lower)) category = 'Hackathon';
    else if (/exam|mid-sem|end-sem|timetable|assessment/.test(lower)) category = 'Examination';

    // Priority detection
    let priority = 'Standard';
    let priorityClass = 'badge-navy';
    if (/mandatory|urgent|deadline|closes|final call|last date/.test(lower)) {
      priority = 'High Priority';
      priorityClass = 'badge-rose';
    } else if (/open|invited|renewal|register/.test(lower)) {
      priority = 'Actionable';
      priorityClass = 'badge-amber';
    }

    // Subject / Title extraction
    const subjectMatch = text.match(/(?:subject|title|notice)\s*:\s*(.+)/i);
    const title = subjectMatch
      ? subjectMatch[1].trim()
      : (text.split('\n').find((line) => line.trim().length > 10) || 'Extracted Campus Notice').trim().slice(0, 90);

    // Date / Deadline extraction
    const dateRegex = /(\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4}(?:,\s*\d{1,2}:\d{2}\s*(?:AM|PM)(?:\s*IST)?)?)/i;
    const deadlineLineMatch = text.match(/(?:deadline|closes|last date|due)[^:\n]*:\s*([^\n.]+)/i);
    const deadline = deadlineLineMatch
      ? deadlineLineMatch[1].trim()
      : (text.match(dateRegex)?.[1] || 'Verify on portal');

    // Issuing department extraction
    const deptMatch = text.match(/(?:issued by|office of the|department of)\s*:?\s*([^\n]+)/i);
    const department = deptMatch ? deptMatch[1].trim() : 'Academic Administration';

    // Eligibility extraction
    const eligMatch = text.match(/(?:cgpa\s*(?:>=|≥|of)?\s*\d(?:\.\d)?[^.\n]*|all\s+(?:eligible|undergraduate|final-year)[^.\n]*|students enrolled[^.\n]*)/i);
    const eligibility = eligMatch ? eligMatch[0].trim().slice(0, 110) : 'Check department circular criteria';

    // Action items extraction
    const bulletLines = text
      .split('\n')
      .map((line) => line.trim())
      .filter((line) => /^(?:\d+[.)]|[-•*])\s+/.test(line))
      .map((line) => line.replace(/^(?:\d+[.)]|[-•*])\s+/, '').trim());

    const actions = bulletLines.length
      ? bulletLines.slice(0, 4)
      : [
          'Review full eligibility criteria and verify required student ID documents.',
          'Set a calendar reminder at least 48 hours prior to submission.',
          'Confirm final submission receipt on your official campus portal.'
        ];

    const effort = actions.length >= 3 ? '25–45 mins' : '15–20 mins';

    // Convert readable deadline to YYYYMMDD for .ics if matched
    const parsedDateObj = new Date(deadline.replace(/,\s*\d+:\d+.*$/i, ''));
    let icsDate = '20270115';
    if (!Number.isNaN(parsedDateObj.getTime())) {
      const y = parsedDateObj.getFullYear();
      const m = String(parsedDateObj.getMonth() + 1).padStart(2, '0');
      const d = String(parsedDateObj.getDate()).padStart(2, '0');
      icsDate = `${y}${m}${d}`;
    }

    return { category, priority, priorityClass, title, deadline, department, eligibility, effort, actions, icsDate };
  }

  function renderParsedNotice(parsed) {
    state.lastParsedNotice = parsed;
    document.getElementById('parsedCategory').textContent = parsed.category;
    const prBadge = document.getElementById('parsedPriority');
    prBadge.textContent = parsed.priority;
    prBadge.className = `badge ${parsed.priorityClass}`;
    document.getElementById('parsedTitle').textContent = parsed.title;
    document.getElementById('parsedDeadline').textContent = parsed.deadline;
    document.getElementById('parsedDepartment').textContent = parsed.department;
    document.getElementById('parsedEligibility').textContent = parsed.eligibility;
    document.getElementById('parsedEffort').textContent = parsed.effort;
    document.getElementById('parsedActionItems').innerHTML = parsed.actions
      .map((a) => `<li>${escapeHtml(a)}</li>`)
      .join('');
  }

  function initNoticeLab() {
    const textarea = document.getElementById('noticeTextarea');
    textarea.value = DATA.sampleNotices.placement;
    renderParsedNotice(parseRawNotice(textarea.value));

    document.querySelectorAll('[data-sample-notice]').forEach((chip) => {
      chip.addEventListener('click', () => {
        document.querySelectorAll('[data-sample-notice]').forEach((c) => c.classList.remove('is-active'));
        chip.classList.add('is-active');
        textarea.value = DATA.sampleNotices[chip.dataset.sampleNotice] || '';
        renderParsedNotice(parseRawNotice(textarea.value));
        showToast('Sample circular analyzed!');
      });
    });

    document.getElementById('btnParseNotice').addEventListener('click', () => {
      const rawText = textarea.value.trim();
      if (!rawText) {
        showToast('Please paste a notice or pick a sample circular first.');
        return;
      }
      const parsed = parseRawNotice(rawText);
      renderParsedNotice(parsed);
      showToast('Notice decoded into structured deadlines & actions!');
      if (backendOnline && isAuthenticated && API) {
        API.saveNotice({
          title: parsed.title,
          raw_text: rawText,
          category: parsed.category,
          priority: parsed.priority,
          deadline: parsed.deadline,
          department: parsed.department,
          eligibility: parsed.eligibility,
          actions: parsed.actions
        }).catch(() => {});
      }
    });

    document.getElementById('btnClearNotice').addEventListener('click', () => {
      textarea.value = '';
      textarea.focus();
    });

    document.getElementById('btnExportNoticeIcs').addEventListener('click', () => {
      if (!state.lastParsedNotice) return;
      generateIcs(
        state.lastParsedNotice.title,
        `Actions: ${state.lastParsedNotice.actions.join(' | ')}`,
        state.lastParsedNotice.icsDate
      );
    });
  }

  /* ========================================================================
     How It Works Spotlight
     ======================================================================== */
  function initJourneySteps() {
    const cards = document.querySelectorAll('.step-card[data-step]');
    function selectStep(idx) {
      const info = DATA.journeySteps[idx];
      if (!info) return;
      cards.forEach((c) => c.classList.toggle('is-active', Number(c.dataset.step) === idx));
      document.getElementById('spotlightKicker').textContent = info.kicker;
      document.getElementById('spotlightTitle').textContent = info.title;
      document.getElementById('spotlightDesc').textContent = info.desc;
      document.getElementById('spotlightTags').innerHTML = info.tags
        .map((tag) => `<span>${escapeHtml(tag)}</span>`)
        .join('');
      document.getElementById('spotlightMetricNum').textContent = info.metricNum;
      document.getElementById('spotlightMetricLabel').textContent = info.metricLabel;
    }

    cards.forEach((card) => {
      card.addEventListener('click', () => selectStep(Number(card.dataset.step)));
      card.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          selectStep(Number(card.dataset.step));
        }
      });
    });

    document.getElementById('btnStepCreateProfile').addEventListener('click', (e) => {
      e.stopPropagation();
      openOnboardingModal();
    });
  }

  /* ========================================================================
     Modals: Login, Onboarding (3 Steps), Info
     ======================================================================== */
  function openModal(id) {
    const el = document.getElementById(id);
    if (!el) return;
    el.hidden = false;
    document.body.style.overflow = 'hidden';
  }

  function closeModal(id) {
    const el = document.getElementById(id);
    if (!el) return;
    el.hidden = true;
    if (!document.querySelector('.modal-overlay:not([hidden])')) {
      document.body.style.overflow = '';
    }
  }

  function initModals() {
    document.querySelectorAll('[data-close-modal]').forEach((btn) => {
      btn.addEventListener('click', () => closeModal(btn.dataset.closeModal));
    });

    document.querySelectorAll('.modal-overlay').forEach((overlay) => {
      overlay.addEventListener('click', (e) => {
        if (e.target === overlay) closeModal(overlay.id);
      });
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        document.querySelectorAll('.modal-overlay:not([hidden])').forEach((m) => closeModal(m.id));
      }
    });

    // Header & CTA triggers
    document.getElementById('btnOpenLogin').addEventListener('click', () => openModal('loginModal'));
    document.getElementById('btnOpenGetStarted').addEventListener('click', openOnboardingModal);
    document.getElementById('btnHeroExplore').addEventListener('click', openOnboardingModal);
    document.getElementById('btnCtaGetStarted').addEventListener('click', openOnboardingModal);
    document.getElementById('btnOpenProfile').addEventListener('click', openOnboardingModal);

    document.getElementById('btnLogout').addEventListener('click', async () => {
      if (backendOnline && API) {
        try {
          await API.logout();
        } catch {
          // Ignore network glitches during logout cleanup
        }
      }
      isAuthenticated = false;
      state.profile = null;
      saveState();
      renderProfileUI();
      showToast('Signed out cleanly. Guest mode active.');
    });

    // Login Form
    const loginPass = document.getElementById('loginPassword');
    const togglePass = document.getElementById('toggleLoginPassword');
    togglePass.addEventListener('click', () => {
      const showing = loginPass.type === 'text';
      loginPass.type = showing ? 'password' : 'text';
      togglePass.textContent = showing ? 'Show' : 'Hide';
    });

    document.getElementById('btnDemoLogin').addEventListener('click', () => {
      document.getElementById('loginEmail').value = 'ananya.verma@campus.edu';
      document.getElementById('loginPassword').value = 'FuturePath@2026';
      document.getElementById('loginError').textContent = '';
    });

    document.getElementById('switchToGetStarted').addEventListener('click', () => {
      closeModal('loginModal');
      openOnboardingModal();
    });

    document.getElementById('loginForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const email = document.getElementById('loginEmail').value.trim();
      const password = loginPass.value;
      const remember = document.getElementById('loginRemember').checked;
      const err = document.getElementById('loginError');
      const submitBtn = document.getElementById('btnLoginSubmit');

      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
        err.textContent = 'Please enter a valid campus email address.';
        return;
      }
      if (!password) {
        err.textContent = 'Please enter your password.';
        return;
      }

      err.textContent = '';
      if (API && API.isAvailable) {
        submitBtn.disabled = true;
        submitBtn.textContent = 'Signing in...';
        try {
          const res = await API.login({ email, password, remember });
          backendOnline = true;
          isAuthenticated = true;
          applyServerProfile(res.user, res.profile, res.progress);
          saveState();
          syncAllModules();
          closeModal('loginModal');
          loginPass.value = '';
          showToast(res.message || `Welcome back, ${state.profile.name.split(' ')[0]}!`);
        } catch (apiErr) {
          if (apiErr.offline) {
            // Fallback gracefully when served without Flask
            fallbackLocalLogin(email);
            closeModal('loginModal');
          } else {
            err.textContent = apiErr.message || 'Invalid email or password.';
          }
        } finally {
          submitBtn.disabled = false;
          submitBtn.textContent = 'Sign In';
        }
        return;
      }

      fallbackLocalLogin(email);
      closeModal('loginModal');
    });

    function fallbackLocalLogin(email) {
      const rawName = email.split('@')[0].replace(/[._-]+/g, ' ');
      const prettyName = rawName.replace(/\b\w/g, (c) => c.toUpperCase());
      state.profile = {
        ...(state.profile || {}),
        name: state.profile?.name || prettyName,
        email,
        year: state.profile?.year || '3rd Year'
      };
      saveState();
      renderProfileUI();
      showToast(`Signed in (offline preview), ${state.profile.name.split(' ')[0]}!`);
    }

    // Footer Info Modals
    document.querySelectorAll('[data-info-modal]').forEach((trigger) => {
      trigger.addEventListener('click', (e) => {
        e.preventDefault();
        const key = trigger.dataset.infoModal;
        const data = DATA.infoModals[key];
        if (!data) return;
        document.getElementById('infoModalTag').textContent = data.tag;
        document.getElementById('infoModalTitle').textContent = data.title;
        document.getElementById('infoModalBody').innerHTML = data.html;
        openModal('infoModal');
      });
    });
  }

  function applyServerProfile(user, profile, progress) {
    if (profile) {
      const roleSlug = profile.career_goal_slug && DATA.roles[profile.career_goal_slug]
        ? profile.career_goal_slug
        : state.role;
      state.role = roleSlug;
      if (Array.isArray(profile.technical_skills)) {
        state.skillsByRole[roleSlug] = profile.technical_skills.slice();
      }
      state.profile = {
        name: profile.full_name || user?.name || 'Student',
        email: user?.email || state.profile?.email || '',
        major: profile.branch || 'Computer Science',
        year: profile.academic_year || '3rd Year',
        cgpa: profile.cgpa != null ? String(profile.cgpa) : '',
        preferred_language: profile.preferred_language || 'English',
        learning_preferences: Array.isArray(profile.learning_preferences)
          ? profile.learning_preferences
          : ['Hands-on Projects', 'Interactive Labs'],
        skill_proficiency: profile.skill_proficiency || {},
        career_interests: Array.isArray(profile.career_interests) ? profile.career_interests : [],
        career_goals_text: profile.career_goals_text || '',
        is_sample: Boolean(profile.is_sample)
      };
    } else if (user) {
      state.profile = {
        name: user.name,
        email: user.email,
        major: 'Computer Science',
        year: '3rd Year',
        cgpa: '',
        preferred_language: 'English',
        learning_preferences: ['Hands-on Projects', 'Interactive Labs'],
        skill_proficiency: {},
        career_interests: [],
        career_goals_text: ''
      };
    }
    if (progress && typeof progress === 'object') {
      state.completedTasks = { ...progress };
    }
  }

  let onboardStep = 1;
  let onboardTempSkills = [];
  let onboardTempProficiency = {};
  let onboardTempPrefs = [];
  let profileEditMode = false;

  const PROFICIENCY_LEVELS = ['Beginner', 'Intermediate', 'Advanced', 'Expert'];

  function renderProficiencyList() {
    const container = document.getElementById('proficiencyList');
    if (!container) return;
    if (!onboardTempSkills.length) {
      container.innerHTML = '';
      return;
    }
    container.innerHTML = onboardTempSkills
      .map((skill) => {
        const level = onboardTempProficiency[skill] || 'Intermediate';
        const options = PROFICIENCY_LEVELS.map(
          (lv) => `<option value="${lv}" ${lv === level ? 'selected' : ''}>${lv}</option>`
        ).join('');
        return `<div class="proficiency-item">
          <span>${escapeHtml(skill)}</span>
          <select data-prof-skill="${escapeHtml(skill)}" aria-label="Proficiency for ${escapeHtml(skill)}">${options}</select>
        </div>`;
      })
      .join('');

    container.querySelectorAll('[data-prof-skill]').forEach((sel) => {
      sel.addEventListener('change', () => {
        onboardTempProficiency[sel.dataset.profSkill] = sel.value;
      });
    });
  }

  function renderLearningPrefs() {
    document.querySelectorAll('#learningPrefsGrid [data-pref]').forEach((btn) => {
      const pref = btn.dataset.pref;
      const active = onboardTempPrefs.includes(pref);
      btn.classList.toggle('is-selected', active);
      btn.textContent = `${active ? '✓' : '+'} ${pref}`;
    });
  }

  function renderOnboardingSkills(roleId) {
    const role = DATA.roles[roleId] || DATA.roles.fullstack;
    const grid = document.getElementById('onboardingSkillGrid');
    grid.innerHTML = role.coreSkills
      .map((skill) => {
        const active = onboardTempSkills.includes(skill);
        return `<button type="button" class="skill-toggle-btn ${active ? 'is-selected' : ''}" data-ob-skill="${escapeHtml(skill)}">
          ${active ? '✓' : '+'} ${escapeHtml(skill)}
        </button>`;
      })
      .join('');

    grid.querySelectorAll('[data-ob-skill]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const s = btn.dataset.obSkill;
        const idx = onboardTempSkills.indexOf(s);
        if (idx >= 0) {
          onboardTempSkills.splice(idx, 1);
          delete onboardTempProficiency[s];
        } else {
          onboardTempSkills.push(s);
          onboardTempProficiency[s] = onboardTempProficiency[s] || 'Intermediate';
        }
        renderOnboardingSkills(roleId);
        renderProficiencyList();
      });
    });
    renderProficiencyList();
  }

  function updateOnboardingStepUI() {
    const labels = profileEditMode
      ? [
          'Step 1 of 3 · Identity Details',
          'Step 2 of 3 · Academic & Preferences',
          'Step 3 of 3 · Skills, Proficiency & Goals'
        ]
      : [
          'Step 1 of 3 · Account Basics',
          'Step 2 of 3 · Academic & Preferences',
          'Step 3 of 3 · Skills, Proficiency & Goals'
        ];
    document.getElementById('onboardingStepLabel').textContent = labels[onboardStep - 1];
    document.querySelectorAll('[data-onboard-step]').forEach((el) => {
      el.classList.toggle('is-active', Number(el.dataset.onboardStep) === onboardStep);
    });
    document.querySelectorAll('[data-step-indicator]').forEach((dot) => {
      const n = Number(dot.dataset.stepIndicator);
      dot.classList.toggle('is-active', n === onboardStep);
      dot.classList.toggle('is-done', n < onboardStep);
    });
    document.getElementById('btnOnboardBack').hidden = onboardStep === 1;
    document.getElementById('btnOnboardNext').hidden = onboardStep === 3;
    const submitBtn = document.getElementById('btnOnboardSubmit');
    submitBtn.hidden = onboardStep !== 3;
    submitBtn.textContent = profileEditMode ? 'Save Profile Changes' : 'Create Account';
    document.getElementById('onboardingError').textContent = '';
  }

  function openOnboardingModal() {
    onboardStep = 1;
    profileEditMode = Boolean(isAuthenticated && state.profile);

    document.getElementById('onboardingModalTitle').textContent = profileEditMode
      ? 'Edit Your Student Profile'
      : 'Create Your FuturePath Account';
    document.getElementById('onboardingSubtitle').textContent = profileEditMode
      ? 'Update your academic details, skill proficiency, interests, language, and career goals.'
      : 'Register once and save your academic profile securely in the FuturePath SQLite database.';

    const pwdRow = document.getElementById('registerPasswordRow');
    const emailInput = document.getElementById('profileEmail');
    if (pwdRow) pwdRow.classList.toggle('hidden', profileEditMode);
    emailInput.readOnly = profileEditMode;

    document.getElementById('profileName').value = state.profile?.name || '';
    emailInput.value = state.profile?.email || '';
    document.getElementById('profilePassword').value = '';
    document.getElementById('profileConfirmPassword').value = '';
    document.getElementById('profileMajor').value = state.profile?.major || 'Computer Science';
    document.getElementById('profileYear').value = state.profile?.year || '3rd Year';
    document.getElementById('profileCgpa').value = state.profile?.cgpa || '';
    document.getElementById('profileLanguage').value = state.profile?.preferred_language || 'English';
    document.getElementById('profileRole').value = state.role;
    document.getElementById('profileInterests').value = Array.isArray(state.profile?.career_interests)
      ? state.profile.career_interests.join(', ')
      : '';
    document.getElementById('profileGoalsText').value = state.profile?.career_goals_text || '';

    onboardTempSkills = getSelectedSkills(state.role).slice();
    onboardTempProficiency = { ...(state.profile?.skill_proficiency || {}) };
    onboardTempSkills.forEach((s) => {
      onboardTempProficiency[s] = onboardTempProficiency[s] || 'Intermediate';
    });
    onboardTempPrefs = Array.isArray(state.profile?.learning_preferences) && state.profile.learning_preferences.length
      ? state.profile.learning_preferences.slice()
      : ['Hands-on Projects', 'Interactive Labs'];

    renderLearningPrefs();
    renderOnboardingSkills(state.role);
    updateOnboardingStepUI();
    openModal('onboardingModal');
  }

  function initOnboarding() {
    document.querySelectorAll('#learningPrefsGrid [data-pref]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const pref = btn.dataset.pref;
        const idx = onboardTempPrefs.indexOf(pref);
        if (idx >= 0) onboardTempPrefs.splice(idx, 1);
        else onboardTempPrefs.push(pref);
        renderLearningPrefs();
      });
    });

    document.getElementById('profileRole').addEventListener('change', (e) => {
      onboardTempSkills = getSelectedSkills(e.target.value).slice();
      onboardTempSkills.forEach((s) => {
        onboardTempProficiency[s] = onboardTempProficiency[s] || 'Intermediate';
      });
      renderOnboardingSkills(e.target.value);
    });

    document.getElementById('btnOnboardNext').addEventListener('click', () => {
      const err = document.getElementById('onboardingError');
      if (onboardStep === 1) {
        const name = document.getElementById('profileName').value.trim();
        const email = document.getElementById('profileEmail').value.trim();
        if (name.length < 2) {
          err.textContent = 'Please enter your full name (at least 2 characters).';
          return;
        }
        if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
          err.textContent = 'Please provide a valid email address.';
          return;
        }
        if (!profileEditMode && API && API.isAvailable) {
          const pwd = document.getElementById('profilePassword').value;
          const confirm = document.getElementById('profileConfirmPassword').value;
          if (pwd.length < 8 || !/[A-Za-z]/.test(pwd) || !/\d/.test(pwd)) {
            err.textContent = 'Password must be 8+ characters and include at least one letter and one number.';
            return;
          }
          if (pwd !== confirm) {
            err.textContent = 'Passwords do not match.';
            return;
          }
        }
      }
      onboardStep = Math.min(3, onboardStep + 1);
      updateOnboardingStepUI();
    });

    document.getElementById('btnOnboardBack').addEventListener('click', () => {
      onboardStep = Math.max(1, onboardStep - 1);
      updateOnboardingStepUI();
    });

    document.getElementById('onboardingForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const err = document.getElementById('onboardingError');
      const submitBtn = document.getElementById('btnOnboardSubmit');
      const targetRole = document.getElementById('profileRole').value;
      const name = document.getElementById('profileName').value.trim();
      const email = document.getElementById('profileEmail').value.trim();
      const cgpaRaw = document.getElementById('profileCgpa').value.trim();
      const interests = document
        .getElementById('profileInterests')
        .value.split(',')
        .map((s) => s.trim())
        .filter(Boolean);

      const profilePayload = {
        full_name: name,
        branch: document.getElementById('profileMajor').value,
        academic_year: document.getElementById('profileYear').value,
        cgpa: cgpaRaw === '' ? null : Number(cgpaRaw),
        technical_skills: onboardTempSkills.slice(),
        skill_proficiency: { ...onboardTempProficiency },
        career_interests: interests,
        career_goal_slug: targetRole,
        career_goals_text: document.getElementById('profileGoalsText').value.trim(),
        preferred_language: document.getElementById('profileLanguage').value,
        learning_preferences: onboardTempPrefs.slice()
      };

      err.textContent = '';

      if (API && API.isAvailable) {
        submitBtn.disabled = true;
        submitBtn.textContent = profileEditMode ? 'Saving...' : 'Creating account...';
        try {
          if (profileEditMode && isAuthenticated) {
            const res = await API.updateProfile(profilePayload, false);
            applyServerProfile({ name, email }, res.profile, null);
            showToast(res.message || 'Profile updated in database!');
          } else {
            const res = await API.register({
              name,
              email,
              password: document.getElementById('profilePassword').value,
              confirm_password: document.getElementById('profileConfirmPassword').value,
              profile: profilePayload
            });
            backendOnline = true;
            isAuthenticated = true;
            applyServerProfile(res.user, res.profile, res.progress);
            showToast(`Account created! Welcome to FuturePath AI, ${name.split(' ')[0]}.`);
          }
          saveState();
          syncAllModules();
          closeModal('onboardingModal');
          activateLabTab('skill-gap', !profileEditMode);
        } catch (apiErr) {
          if (apiErr.offline) {
            fallbackLocalProfileSave(targetRole, email, profilePayload);
            closeModal('onboardingModal');
            activateLabTab('skill-gap', true);
          } else {
            err.textContent = apiErr.message || 'Could not save your profile. Please review your entries.';
          }
        } finally {
          submitBtn.disabled = false;
          submitBtn.textContent = profileEditMode ? 'Save Profile Changes' : 'Create Account';
        }
        return;
      }

      fallbackLocalProfileSave(targetRole, email, profilePayload);
      closeModal('onboardingModal');
      activateLabTab('skill-gap', true);
    });

    function fallbackLocalProfileSave(targetRole, email, payload) {
      state.role = targetRole;
      state.skillsByRole[targetRole] = payload.technical_skills.slice();
      state.profile = {
        name: payload.full_name,
        email,
        major: payload.branch,
        year: payload.academic_year,
        cgpa: payload.cgpa != null ? String(payload.cgpa) : '',
        preferred_language: payload.preferred_language,
        learning_preferences: payload.learning_preferences,
        skill_proficiency: payload.skill_proficiency,
        career_interests: payload.career_interests,
        career_goals_text: payload.career_goals_text
      };
      saveState();
      syncAllModules();
      showToast(`Profile saved locally! Ready for ${payload.full_name.split(' ')[0]}.`);
    }
  }

  /* ========================================================================
     CTA Newsletter Form
     ======================================================================== */
  function initNewsletter() {
    const form = document.getElementById('newsletterForm');
    const emailInput = document.getElementById('newsletterEmail');
    const feedback = document.getElementById('newsletterFeedback');

    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const email = emailInput.value.trim();
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
        feedback.textContent = 'Please enter a valid campus email address.';
        feedback.className = 'cta-footnote is-error';
        return;
      }
      feedback.textContent = `You're subscribed! Weekly opportunity digests will go to ${email}.`;
      feedback.className = 'cta-footnote is-success';
      emailInput.value = '';
      showToast('Subscribed to FuturePath weekly opportunity digest!');
    });
  }

  /* ========================================================================
     Scroll Reveal & Animated Counters
     ======================================================================== */
  function animateCounter(el) {
    const target = Number(el.dataset.count) || 0;
    const suffix = el.dataset.suffix || '';
    const duration = 1200;
    const start = performance.now();

    function frame(now) {
      const progress = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - progress, 3);
      const current = Math.round(target * eased);
      el.textContent = current.toLocaleString() + suffix;
      if (progress < 1) requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }

  function initVisualEffects() {
    const aboutImg = document.getElementById('aboutIllustration');
    const fallback = document.getElementById('aboutImgFallback');
    if (aboutImg && fallback) {
      aboutImg.addEventListener('error', () => {
        aboutImg.hidden = true;
        fallback.hidden = false;
      });
    }

    const reveals = document.querySelectorAll('.reveal');
    if ('IntersectionObserver' in window) {
      const observer = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting) {
              entry.target.classList.add('is-visible');
              observer.unobserve(entry.target);
            }
          });
        },
        { threshold: 0.12 }
      );
      reveals.forEach((el) => observer.observe(el));

      const statsObserver = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting) {
              animateCounter(entry.target);
              statsObserver.unobserve(entry.target);
            }
          });
        },
        { threshold: 0.4 }
      );
      document.querySelectorAll('.stat-value[data-count]').forEach((el) => statsObserver.observe(el));
    } else {
      reveals.forEach((el) => el.classList.add('is-visible'));
      document.querySelectorAll('.stat-value[data-count]').forEach((el) => {
        el.textContent = Number(el.dataset.count).toLocaleString() + (el.dataset.suffix || '');
      });
    }
  }

  function syncAllModules(skipRefresh = false) {
    renderProfileUI();
    renderHeroConsole();
    renderSkillGapLab();
    renderOpportunities();
    renderRoadmap();
    if (!skipRefresh) {
      scheduleIntelligenceRefresh(false);
    }
  }

  async function hydrateFromBackend() {
    if (!API || !API.isAvailable) return;
    try {
      const meRes = await API.me();
      backendOnline = true;
      if (meRes && meRes.authenticated) {
        isAuthenticated = true;
        applyServerProfile(meRes.user, meRes.profile, meRes.progress);
        saveState();
      } else {
        isAuthenticated = false;
      }
      await scheduleIntelligenceRefresh(true);
    } catch {
      backendOnline = false;
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    initNavigation();
    initHeroConsole();
    initLabTabs();
    initSkillGapLab();
    initOpportunities();
    initRoadmap();
    initAssistant();
    initNoticeLab();
    initJourneySteps();
    initModals();
    initOnboarding();
    initNewsletter();
    syncAllModules();
    initVisualEffects();
    hydrateFromBackend();
  });
})();
