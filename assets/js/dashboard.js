/* ==========================================================================
   FuturePath AI — Student Dashboard Controller
   ========================================================================== */

(function () {
  'use strict';

  const API = window.FuturePathAPI;
  let currentLang = 'en';
  let activeView = 'overview';
  let currentGoal = null;
  let activeOppCat = 'all';
  let lastSummary = null;
  let selectedNoticeId = null;
  let charts = { skills: null, roadmap: null, opportunities: null };

  const I18N = {
    en: {
      companionLabel: 'Smart Campus Companion',
      navOverview: 'Overview',
      navSkills: 'Skill Gap Analysis',
      navOpportunities: 'Opportunities',
      navRoadmap: 'Learning Roadmap',
      navNotices: 'Notice Intelligence',
      navAssistant: 'FuturePath AI Assistant',
      navProfile: 'Profile Settings',
      backHome: 'Landing Page',
      loadingMsg: 'Syncing with FuturePath AI backend...',
      welcomeTag: 'Student Intelligence Dashboard',
      uploadPdfBtn: 'Upload Notice PDF',
      askAssistantBtn: 'Ask FuturePath AI',
      kpiSkillDev: 'Skill Development',
      kpiTfidf: 'TF-IDF Similarity',
      kpiRoadmap: 'Roadmap Tasks',
      kpiRoadmapSub: 'Saved in SQLite',
      kpiDeadlines: 'Verified Notices',
      kpiNoticeSub: 'With page citations',
      chartSkillTitle: 'Skill Development & Proficiency',
      chartRoadmapTitle: 'Roadmap Completion Status',
      profileSummaryTitle: 'Student Profile Summary',
      editProfileBtn: 'Edit Profile →',
      deadlinesTitle: 'Upcoming Verified Deadlines',
      viewAllBtn: 'Manage PDFs →',
      chartOppTitle: 'Top Opportunity Match Scores',
      activitiesTitle: 'Recent Activities',
      roadmapSub: 'Check off tasks to save progress in SQLite and recalculate skill gaps and opportunity scores live.',
      pdfUploadTitle: 'Upload Notice PDF (PyMuPDF)',
      choosePdf: 'Select a campus notice PDF file',
      pdfHint: 'Extracts text page-by-page with source page citations',
      extractBtn: 'Extract & Analyze PDF',
      savedNoticesLabel: 'Uploaded & Verified Notices',
      noticeDetailsTitle: 'Select a notice to inspect',
      selectNoticePrompt: 'Upload a PDF or click any notice on the left to view deadlines, eligibility, instructions, required documents, and page references.',
      askNoticeTitle: 'Ask a Question About This Notice',
      askNoticeSub: 'Strictly grounded in the extracted PDF text — unsupported questions are refused clearly.',
      askBtn: 'Ask',
      assistantSub: 'Grounded strictly in your student profile, roadmap progress, matched opportunities, and verified uploaded notices.',
      sendBtn: 'Send',
      saveProfileBtn: 'Save Profile Changes',
      signOutBtn: 'Sign out',
      signInBtn: 'Sign in / Register'
    },
    te: {
      companionLabel: 'స్మార్ట్ క్యాంపస్ సహాయకుడు',
      navOverview: 'సమీక్ష',
      navSkills: 'నైపుణ్య లోటు విశ్లేషణ',
      navOpportunities: 'అవకాశాలు',
      navRoadmap: 'లెర్నింగ్ రోడ్‌మ్యాప్',
      navNotices: 'నోటీస్ ఇంటెలిజెన్స్',
      navAssistant: 'FuturePath AI అసిస్టెంట్',
      navProfile: 'ప్రొఫైల్ సెట్టింగ్స్',
      backHome: 'హోమ్ పేజీ',
      loadingMsg: 'FuturePath AI బ్యాకెండ్‌తో సింక్ అవుతోంది...',
      welcomeTag: 'విద్యార్థి ఇంటెలిజెన్స్ డ్యాష్‌బోర్డ్',
      uploadPdfBtn: 'నోటీసు PDF అప్‌లోడ్',
      askAssistantBtn: 'FuturePath AI ని అడగండి',
      kpiSkillDev: 'నైపుణ్య అభివృద్ధి',
      kpiTfidf: 'TF-IDF సారూప్యత',
      kpiRoadmap: 'రోడ్‌మ్యాప్ పనులు',
      kpiRoadmapSub: 'SQLite లో సేవ్ చేయబడింది',
      kpiDeadlines: 'ధృవీకరించిన నోటీసులు',
      kpiNoticeSub: 'పేజీ ఆధారాలతో',
      chartSkillTitle: 'నైపుణ్య అభివృద్ధి & నైపుణ్య స్థాయి',
      chartRoadmapTitle: 'రోడ్‌మ్యాప్ పురోగతి స్థితి',
      profileSummaryTitle: 'విద్యార్థి ప్రొఫైల్ సారాంశం',
      editProfileBtn: 'ప్రొఫైల్ సవరించండి →',
      deadlinesTitle: 'రాబోయే ధృవీకరించిన గడువులు',
      viewAllBtn: 'PDFలను నిర్వహించండి →',
      chartOppTitle: 'అత్యుత్తమ అవకాశ మ్యాచ్ స్కోర్లు',
      activitiesTitle: 'ఇటీవలి కార్యకలాపాలు',
      roadmapSub: 'పనులను టిక్ చేస్తే పురోగతి SQLite లో సేవ్ అయి, నైపుణ్య లోట్లు & అవకాశ స్కోర్లు వెంటనే మారుతాయి.',
      pdfUploadTitle: 'నోటీసు PDF అప్‌లోడ్ (PyMuPDF)',
      choosePdf: 'క్యాంపస్ నోటీసు PDF ఫైల్‌ను ఎంచుకోండి',
      pdfHint: 'ప్రతి పేజీ నుండి పాఠ్యాన్ని పేజీ నంబర్లతో సంగ్రహిస్తుంది',
      extractBtn: 'PDF విశ్లేషించండి',
      savedNoticesLabel: 'అప్‌లోడ్ చేసిన నోటీసులు',
      noticeDetailsTitle: 'వివరాలు చూడటానికి నోటీసును ఎంచుకోండి',
      selectNoticePrompt: 'గడువులు, అర్హత, సూచనలు మరియు అవసరమైన పత్రాల కోసం ఎడమవైపు నోటీసును క్లిక్ చేయండి లేదా PDF అప్‌లోడ్ చేయండి.',
      askNoticeTitle: 'ఈ నోటీసు గురించి ప్రశ్న అడగండి',
      askNoticeSub: 'కేవలం సంగ్రహించిన PDF పాఠ్యం ఆధారంగానే సమాధానాలు ఇవ్వబడతాయి.',
      askBtn: 'అడగండి',
      assistantSub: 'మీ ప్రొఫైల్, రోడ్‌మ్యాప్, అవకాశాలు మరియు ధృవీకరించిన నోటీసుల ఆధారంగా మాత్రమే సమాధానాలు.',
      sendBtn: 'పంపండి',
      saveProfileBtn: 'ప్రొఫైల్ మార్పులు సేవ్ చేయండి',
      signOutBtn: 'సైన్ అవుట్',
      signInBtn: 'సైన్ ఇన్ / రిజిస్టర్'
    }
  };

  function escapeHtml(v) {
    return String(v == null ? '' : v)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function showToast(msg) {
    const c = document.getElementById('toastContainer');
    const el = document.createElement('div');
    el.className = 'toast';
    el.textContent = msg;
    c.appendChild(el);
    setTimeout(() => {
      el.classList.add('is-leaving');
      setTimeout(() => el.remove(), 220);
    }, 3000);
  }

  function setLoading(isLoading) {
    document.getElementById('dashLoadingBar').hidden = !isLoading;
  }

  function showError(msg) {
    const b = document.getElementById('dashErrorBanner');
    if (!msg) {
      b.hidden = true;
      b.textContent = '';
    } else {
      b.hidden = false;
      b.textContent = msg;
    }
  }

  const GOAL_LABELS = {
    en: {
      ml: 'AI/ML Engineer',
      datascientist: 'Data Scientist',
      fullstack: 'Full Stack Developer',
      software: 'Software Engineer',
      data: 'Data Analyst',
      product: 'Product Designer'
    },
    te: {
      ml: 'AI/ML ఇంజనీర్',
      datascientist: 'డేటా సైంటిస్ట్',
      fullstack: 'ఫుల్ స్టాక్ డెవలపర్',
      software: 'సాఫ్ట్‌వేర్ ఇంజనీర్',
      data: 'డేటా అనలిస్ట్',
      product: 'ప్రొడక్ట్ డిజైనర్'
    }
  };

  function applyLanguage(lang) {
    currentLang = lang === 'te' ? 'te' : 'en';
    document.querySelectorAll('[data-lang]').forEach((btn) => {
      btn.classList.toggle('is-active', btn.dataset.lang === currentLang);
    });
    const dict = I18N[currentLang];
    document.querySelectorAll('[data-i18n]').forEach((el) => {
      const key = el.dataset.i18n;
      if (dict[key]) el.textContent = dict[key];
    });
    // Translate career goal dropdown option labels
    const goalLabels = GOAL_LABELS[currentLang];
    ['dashGoalSelect', 'dpGoal'].forEach((id) => {
      const sel = document.getElementById(id);
      if (!sel) return;
      Array.from(sel.options).forEach((opt) => {
        if (goalLabels[opt.value]) opt.textContent = goalLabels[opt.value];
      });
    });
    document.getElementById('dashChatInput').placeholder =
      currentLang === 'te' ? 'ఇంగ్లీష్ లేదా తెలుగులో అడగండి...' : 'Ask in English or Telugu...';
    const titleKey = {
      overview: 'navOverview',
      skills: 'navSkills',
      opportunities: 'navOpportunities',
      roadmap: 'navRoadmap',
      notices: 'navNotices',
      assistant: 'navAssistant',
      profile: 'navProfile'
    }[activeView] || 'navOverview';
    document.getElementById('dashPageTitle').textContent = dict[titleKey];
    if (lastSummary) {
      renderWelcome(lastSummary);
    }
  }

  function switchView(viewName) {
    activeView = viewName || 'overview';
    document.querySelectorAll('.dash-nav-item').forEach((btn) => {
      btn.classList.toggle('is-active', btn.dataset.dashView === viewName);
    });
    document.querySelectorAll('.dash-view').forEach((panel) => {
      panel.classList.toggle('is-active', panel.dataset.dashPanel === viewName);
    });
    const dict = I18N[currentLang];
    const titleKey = {
      overview: 'navOverview',
      skills: 'navSkills',
      opportunities: 'navOpportunities',
      roadmap: 'navRoadmap',
      notices: 'navNotices',
      assistant: 'navAssistant',
      profile: 'navProfile'
    }[viewName] || 'navOverview';
    document.getElementById('dashPageTitle').textContent = dict[titleKey];
    document.getElementById('dashSidebar').classList.remove('is-open');
    document.getElementById('dashBackdrop').hidden = true;
  }

  function renderWelcome(data) {
    const name = data.welcome_name || 'Student';
    document.getElementById('dashWelcomeHeading').textContent =
      currentLang === 'te'
        ? `స్వాగతం, ${name}!`
        : `Welcome back, ${name}!`;
    document.getElementById('dashWelcomeSub').textContent =
      currentLang === 'te'
        ? `${data.skill_gap.career_goal.title} లక్ష్యం కోసం మీ నైపుణ్య అభివృద్ధి (${data.skill_gap.skill_development_percentage}%), ధృవీకరించిన గడువులు మరియు అవకాశాలను ఇక్కడ ట్రాక్ చేయండి.`
        : `Tracking ${data.skill_gap.career_goal.title} readiness (${data.skill_gap.skill_development_percentage}%), verified notice deadlines, roadmap tasks, and TF-IDF opportunity matches.`;
  }

  function renderCharts(chartData) {
    if (typeof window.Chart === 'undefined') {
      document.querySelectorAll('.chart-wrap').forEach((w) => {
        if (!w.querySelector('.chart-offline-note')) {
          w.innerHTML = '<p class="dash-muted-sub" style="padding:20px;text-align:center;">Chart.js CDN unavailable offline — live metrics remain visible above.</p>';
        }
      });
      return;
    }

    const commonFont = { family: "'Inter', system-ui, sans-serif", size: 11 };

    // 1. Skill Proficiency Bar Chart
    const ctxSkills = document.getElementById('chartSkills');
    if (charts.skills) charts.skills.destroy();
    charts.skills = new window.Chart(ctxSkills, {
      type: 'bar',
      data: {
        labels: chartData.skills.labels,
        datasets: [
          {
            label: 'Proficiency Score (%)',
            data: chartData.skills.values,
            backgroundColor: chartData.skills.values.map((v) =>
              v >= 75 ? '#0D9488' : v > 0 ? '#2DD4BF' : '#E2E8F0'
            ),
            borderRadius: 6
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          y: { beginAtZero: true, max: 100, ticks: { font: commonFont } },
          x: { ticks: { font: commonFont } }
        }
      }
    });

    // 2. Roadmap Doughnut Chart
    const ctxRoadmap = document.getElementById('chartRoadmap');
    if (charts.roadmap) charts.roadmap.destroy();
    charts.roadmap = new window.Chart(ctxRoadmap, {
      type: 'doughnut',
      data: {
        labels: chartData.roadmap.labels,
        datasets: [
          {
            data: chartData.roadmap.values,
            backgroundColor: ['#0D9488', '#D97706', '#CBD5E1'],
            borderWidth: 2,
            borderColor: '#FFFFFF'
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '64%',
        plugins: {
          legend: { position: 'bottom', labels: { font: commonFont } }
        }
      }
    });

    // 3. Opportunity Match Bar Chart
    const ctxOpps = document.getElementById('chartOpportunities');
    if (charts.opportunities) charts.opportunities.destroy();
    charts.opportunities = new window.Chart(ctxOpps, {
      type: 'bar',
      data: {
        labels: chartData.opportunities.labels,
        datasets: [
          {
            label: 'Match Score (%)',
            data: chartData.opportunities.values,
            backgroundColor: '#0B1F3A',
            borderRadius: 6
          }
        ]
      },
      options: {
        indexAxis: 'y',
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: { beginAtZero: true, max: 100, ticks: { font: commonFont } },
          y: { ticks: { font: commonFont } }
        }
      }
    });
  }

  function renderProfileSections(data) {
    const p = data.profile;
    const authChipName = document.getElementById('sidebarUserName');
    const authChipRole = document.getElementById('sidebarUserRole');
    const logoutBtn = document.getElementById('btnDashLogout');
    const signInLink = document.getElementById('btnDashSignInLink');

    if (data.authenticated && p) {
      authChipName.textContent = p.full_name;
      authChipRole.textContent = `${p.branch} · ${p.academic_year}`;
      logoutBtn.hidden = false;
      signInLink.hidden = true;
    } else {
      authChipName.textContent = 'Guest Mode';
      authChipRole.textContent = 'Sign in to persist profile';
      logoutBtn.hidden = true;
      signInLink.hidden = false;
    }

    const summaryEl = document.getElementById('overviewProfileSummary');
    if (p) {
      summaryEl.innerHTML = `
        <div class="summary-kv"><span>Name</span><strong>${escapeHtml(p.full_name)}</strong></div>
        <div class="summary-kv"><span>Branch &amp; Year</span><strong>${escapeHtml(p.branch)} · ${escapeHtml(p.academic_year)}</strong></div>
        <div class="summary-kv"><span>Career Goal</span><strong>${escapeHtml(data.skill_gap.career_goal.title)}</strong></div>
        <div class="summary-kv"><span>Language &amp; CGPA</span><strong>${escapeHtml(p.preferred_language)} · ${p.cgpa != null ? escapeHtml(p.cgpa) : 'N/A'}</strong></div>
      `;
      document.getElementById('dpName').value = p.full_name || '';
      document.getElementById('dpBranch').value = p.branch || 'Computer Science';
      document.getElementById('dpYear').value = p.academic_year || '3rd Year';
      document.getElementById('dpCgpa').value = p.cgpa != null ? p.cgpa : '';
      document.getElementById('dpLang').value = p.preferred_language || 'English';
      document.getElementById('dpGoal').value = p.career_goal_slug || data.skill_gap.career_goal.slug;
      document.getElementById('dpInterests').value = (p.career_interests || []).join(', ');
      document.getElementById('dpSkills').value = (p.technical_skills || []).join(', ');
      document.getElementById('dpGoalsText').value = p.career_goals_text || '';
      document.getElementById('dashProfileModeBadge').textContent = 'Signed In · SQLite';
    } else {
      summaryEl.innerHTML = `
        <div class="summary-kv" style="grid-column:1/-1;">
          <span>Guest Preview</span>
          <strong>Sign in via the Landing Page (demo: ananya.verma@campus.edu / FuturePath@2026) to manage your saved profile &amp; progress.</strong>
        </div>
      `;
      document.getElementById('dashProfileModeBadge').textContent = 'Guest Preview — Sign in to save';
    }
  }

  function renderSkillGapPanel(sg) {
    document.getElementById('dashSkillEngineBadge').textContent = `TF-IDF Cosine: ${sg.tfidf_similarity}%`;
    document.getElementById('dashSkillGapContent').innerHTML = `
      <div class="dash-kpi-grid" style="margin-bottom:18px;">
        <div class="dash-kpi-card"><span>Skill Development</span><strong>${sg.skill_development_percentage}%</strong><small>${escapeHtml(sg.tier)}</small></div>
        <div class="dash-kpi-card"><span>Core Coverage</span><strong>${sg.core_coverage_percentage}%</strong><small>${sg.matched_skills.length} matched</small></div>
        <div class="dash-kpi-card"><span>Missing Skills</span><strong>${sg.missing_skills.length}</strong><small>Prioritized below</small></div>
        <div class="dash-kpi-card"><span>Boosted by Progress</span><strong>${sg.progress_boosted_skills.length}</strong><small>From roadmap tasks</small></div>
      </div>
      <div class="dash-grid-2">
        <div class="gap-box">
          <h5>Matched Skills</h5>
          <div class="chip-row">${sg.matched_skills.length ? sg.matched_skills.map((m) => `<span class="skill-chip matched">✓ ${escapeHtml(m.skill)} (${escapeHtml(m.proficiency)})</span>`).join('') : '<span class="skill-chip missing">None yet</span>'}</div>
        </div>
        <div class="gap-box">
          <h5>Missing Skills</h5>
          <div class="chip-row">${sg.missing_skills.length ? sg.missing_skills.map((s) => `<span class="skill-chip missing">+ ${escapeHtml(s)}</span>`).join('') : '<span class="skill-chip matched">All covered!</span>'}</div>
        </div>
      </div>
      <div class="recommendation-box" style="margin-top:16px;">
        <h5>Suggested Prerequisite Learning Order</h5>
        <ol class="learning-order-list">
          ${sg.suggested_learning_order.length ? sg.suggested_learning_order.map((item) => `<li><strong>${escapeHtml(item.skill)}</strong> — ${escapeHtml(item.reason)}</li>`).join('') : '<li><strong>Ready for capstone &amp; interviews!</strong></li>'}
        </ol>
        <p>${escapeHtml(sg.career_goal.recommendation)}</p>
      </div>
    `;
  }

  function renderOpportunitiesPanel(opps) {
    const filtered = opps.filter((o) => activeOppCat === 'all' || o.category === activeOppCat);
    const grid = document.getElementById('dashOppGrid');
    grid.innerHTML = filtered
      .map((o) => {
        const cls = o.eligibility_status === 'Eligible' ? 'eligible' : o.eligibility_status === 'Partially Eligible' ? 'partial' : 'check';
        return `
        <article class="opp-card">
          <div class="opp-card-top">
            <div class="opp-badges-group">
              <span class="badge badge-teal">${escapeHtml(o.category)}</span>
              <span class="elig-badge ${cls}">${escapeHtml(o.eligibility_status)}</span>
            </div>
            <span class="notice-date-pill">${escapeHtml(o.deadlineLabel)}</span>
          </div>
          <h4>${escapeHtml(o.title)}</h4>
          <div class="opp-org">${escapeHtml(o.org)}</div>
          <div class="opp-match-bar">
            <div class="opp-match-bar-head">
              <span>TF-IDF ${o.score_breakdown.tfidf_similarity}%</span>
              <span>${o.matching_score}% Match</span>
            </div>
            <div class="mini-track"><div class="mini-fill" style="width:${o.matching_score}%"></div></div>
          </div>
          <div class="opp-intel-notes">
            <div><strong>Reason:</strong> ${escapeHtml(o.reasons[0] || '')}</div>
            <div class="${o.missing_requirements.length ? 'opp-missing-line' : ''}">
              <strong>Missing:</strong> ${escapeHtml(o.missing_requirements.slice(0, 2).join(', ') || 'None')}
            </div>
          </div>
        </article>`;
      })
      .join('');
  }

  function renderRoadmapPanel(rm) {
    document.getElementById('dashRoadmapTitle').textContent = `${rm.career_goal_title} Roadmap`;
    document.getElementById('dashRoadmapBadge').textContent = `${rm.completed_count} / ${rm.total_count}`;
    const list = document.getElementById('dashRoadmapList');
    list.innerHTML = rm.tasks
      .map((t) => {
        const pCls = t.is_completed ? 'done' : t.priority.includes('High Priority') ? 'high' : 'normal';
        return `
        <label class="roadmap-task ${t.is_completed ? 'is-done' : ''}">
          <input type="checkbox" data-dash-task="${escapeHtml(t.task_code)}" ${t.is_completed ? 'checked' : ''} />
          <span>
            <span class="task-title">${escapeHtml(t.title)}</span>
            <span class="task-meta">${escapeHtml(t.phase)} · ${escapeHtml(t.skill)} · ${escapeHtml(t.hours)}
              <span class="task-priority-pill ${pCls}">${escapeHtml(t.priority)}</span>
            </span>
          </span>
        </label>`;
      })
      .join('');

    list.querySelectorAll('[data-dash-task]').forEach((cb) => {
      cb.addEventListener('change', async () => {
        if (!lastSummary.authenticated) {
          cb.checked = !cb.checked;
          showToast('Please sign in first to save roadmap progress to SQLite.');
          return;
        }
        setLoading(true);
        try {
          await API.saveProgress(cb.dataset.dashTask, cb.checked);
          showToast('Progress saved — recalculating charts & matches!');
          await loadDashboard();
        } catch (err) {
          showError(err.message);
        } finally {
          setLoading(false);
        }
      });
    });
  }

  function renderDeadlinesAndArchive(deadlines) {
    const dEl = document.getElementById('overviewDeadlines');
    dEl.innerHTML = deadlines.length
      ? deadlines
          .slice(0, 4)
          .map(
            (n) => `
          <div class="dash-list-item">
            <div>
              <strong>${escapeHtml(n.title)}</strong>
              <small>${escapeHtml(n.category)} · ${n.page_count} page(s) · ${escapeHtml(n.deadline)}</small>
            </div>
            <button type="button" class="text-link-btn" data-open-notice="${n.id}">Inspect →</button>
          </div>`
          )
          .join('')
      : '<p class="dash-muted-sub">No verified notices uploaded yet.</p>';

    dEl.querySelectorAll('[data-open-notice]').forEach((b) => {
      b.addEventListener('click', () => {
        switchView('notices');
        loadNoticeDetail(Number(b.dataset.openNotice));
      });
    });

    const archEl = document.getElementById('dashNoticeArchive');
    archEl.innerHTML = deadlines
      .map(
        (n) => `
        <button type="button" class="archive-item ${selectedNoticeId === n.id ? 'is-selected' : ''}" data-select-notice="${n.id}">
          <strong>${escapeHtml(n.title)}</strong>
          <span>${escapeHtml(n.category)} · ${n.page_count} page(s) · ${n.is_sample ? 'SAMPLE' : 'Verified Upload'}</span>
        </button>`
      )
      .join('');

    archEl.querySelectorAll('[data-select-notice]').forEach((b) => {
      b.addEventListener('click', () => loadNoticeDetail(Number(b.dataset.selectNotice)));
    });
  }

  function renderActivities(activities) {
    document.getElementById('overviewActivities').innerHTML = activities
      .map(
        (a) => `
        <div class="dash-list-item">
          <div>
            <strong>${escapeHtml(a.description)}</strong>
            <small>${escapeHtml(a.type)} · ${escapeHtml(a.created_at)}</small>
          </div>
        </div>`
      )
      .join('');
  }

  async function loadNoticeDetail(noticeId) {
    selectedNoticeId = noticeId;
    document.querySelectorAll('[data-select-notice]').forEach((b) => {
      b.classList.toggle('is-selected', Number(b.dataset.selectNotice) === noticeId);
    });
    setLoading(true);
    showError('');
    try {
      const res = await fetch(`/api/notices/${noticeId}`, { credentials: 'same-origin' });
      const data = await res.json();
      if (!res.ok) throw new Error(data.message || 'Could not load notice.');
      const n = data.notice;

      document.getElementById('selectedNoticeTitle').textContent = n.title;
      document.getElementById('selectedNoticePages').textContent = `${n.page_count} page(s)`;

      const renderRefs = (refs, emptyMsg) =>
        refs && refs.length
          ? `<ul class="notice-ref-list">${refs
              .map(
                (r) => `<li>${escapeHtml(r.text)} <span class="page-ref-badge">Page ${r.page}</span></li>`
              )
              .join('')}</ul>`
          : `<p class="dash-muted-sub">${escapeHtml(emptyMsg)}</p>`;

      document.getElementById('selectedNoticeBody').innerHTML = `
        <div class="notice-detail-section">
          <h4>Deadlines</h4>
          ${renderRefs(n.deadline_refs, n.deadline || 'Not specified in notice')}
        </div>
        <div class="notice-detail-section">
          <h4>Eligibility</h4>
          ${renderRefs(n.eligibility_refs, n.eligibility || 'Not explicitly specified')}
        </div>
        <div class="notice-detail-section">
          <h4>Required Documents</h4>
          ${renderRefs(n.required_documents, 'No specific documents listed in notice text.')}
        </div>
        <div class="notice-detail-section">
          <h4>Instructions &amp; Action Items</h4>
          ${renderRefs(n.instructions, 'No explicit action steps extracted.')}
        </div>
      `;
      document.getElementById('noticeQaBox').hidden = false;
      document.getElementById('noticeQaResult').hidden = true;
    } catch (err) {
      showError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function loadDashboard() {
    setLoading(true);
    showError('');
    try {
      const qs = currentGoal ? `?career_goal_slug=${encodeURIComponent(currentGoal)}` : '';
      const res = await fetch(`/api/dashboard/summary${qs}`, { credentials: 'same-origin' });
      const data = await res.json();
      if (!res.ok) throw new Error(data.message || 'Unable to load dashboard summary.');
      lastSummary = data;
      currentGoal = data.skill_gap.career_goal.slug;
      document.getElementById('dashGoalSelect').value = currentGoal;
      document.getElementById('dashEngineStatus').textContent = data.engine;

      document.getElementById('kpiSkillPct').textContent = `${data.skill_gap.skill_development_percentage}%`;
      document.getElementById('kpiSkillTier').textContent = data.skill_gap.tier;
      document.getElementById('kpiTfidf').textContent = `${data.skill_gap.tfidf_similarity}%`;
      document.getElementById('kpiGoalName').textContent = data.skill_gap.career_goal.title;
      document.getElementById('kpiRoadmapDone').textContent = `${data.roadmap.completed_count}/${data.roadmap.total_count}`;
      document.getElementById('kpiNoticeCount').textContent = String(data.deadlines.length);

      renderWelcome(data);
      renderProfileSections(data);
      renderSkillGapPanel(data.skill_gap);
      renderOpportunitiesPanel(data.opportunities);
      renderRoadmapPanel(data.roadmap);
      renderDeadlinesAndArchive(data.deadlines);
      renderActivities(data.activities);
      renderCharts(data.charts);
    } catch (err) {
      showError(err.message || 'Could not reach the Flask server. Run: python app.py');
    } finally {
      setLoading(false);
    }
  }

  function appendChatBubble(sender, text, sources = []) {
    const box = document.getElementById('dashChatMessages');
    const div = document.createElement('div');
    div.className = `chat-bubble ${sender === 'user' ? 'user' : 'bot'}`;
    if (sender === 'bot') {
      const srcHtml = sources.length
        ? `<div class="chat-sources-row">${sources.map((s) => `<span class="chat-source-pill">${escapeHtml(s)}</span>`).join('')}</div>`
        : '';
      div.innerHTML = `<span class="chat-sender">FuturePath AI</span>${escapeHtml(text)}${srcHtml}`;
    } else {
      div.textContent = text;
    }
    box.appendChild(div);
    box.scrollTop = box.scrollHeight;
  }

  async function sendAssistantQuestion(question) {
    appendChatBubble('user', question);
    try {
      const res = await fetch('/api/assistant/chat', {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          question,
          language: currentLang,
          career_goal_slug: currentGoal
        })
      });
      const data = await res.json();
      appendChatBubble('bot', data.answer || 'No response received.', data.sources || []);
    } catch {
      appendChatBubble('bot', 'Unable to reach FuturePath AI endpoint.');
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    // Sidebar nav
    document.querySelectorAll('[data-dash-view]').forEach((btn) => {
      btn.addEventListener('click', () => switchView(btn.dataset.dashView));
    });
    document.querySelectorAll('[data-dash-jump]').forEach((btn) => {
      btn.addEventListener('click', () => switchView(btn.dataset.dashJump));
    });

    // Mobile sidebar toggle
    document.getElementById('dashHamburger').addEventListener('click', () => {
      document.getElementById('dashSidebar').classList.add('is-open');
      document.getElementById('dashBackdrop').hidden = false;
    });
    document.getElementById('dashBackdrop').addEventListener('click', () => {
      document.getElementById('dashSidebar').classList.remove('is-open');
      document.getElementById('dashBackdrop').hidden = true;
    });

    // Language toggle
    document.querySelectorAll('[data-lang]').forEach((btn) => {
      btn.addEventListener('click', () => applyLanguage(btn.dataset.lang));
    });

    // Active goal selector
    document.getElementById('dashGoalSelect').addEventListener('change', (e) => {
      currentGoal = e.target.value;
      loadDashboard();
    });

    // Opportunity category filters
    document.querySelectorAll('[data-dash-cat]').forEach((pill) => {
      pill.addEventListener('click', () => {
        activeOppCat = pill.dataset.dashCat;
        document.querySelectorAll('[data-dash-cat]').forEach((p) => p.classList.toggle('is-active', p === pill));
        if (lastSummary) renderOpportunitiesPanel(lastSummary.opportunities);
      });
    });

    // Logout
    document.getElementById('btnDashLogout').addEventListener('click', async () => {
      try {
        await API.logout();
      } catch {}
      showToast('Signed out cleanly.');
      loadDashboard();
    });

    // PDF Upload
    const fileInput = document.getElementById('pdfFileInput');
    fileInput.addEventListener('change', () => {
      const f = fileInput.files && fileInput.files[0];
      document.getElementById('pdfFileName').textContent = f ? f.name : I18N[currentLang].choosePdf;
    });

    document.getElementById('pdfUploadForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const file = fileInput.files && fileInput.files[0];
      if (!file) {
        showError('Please select a PDF file before uploading.');
        return;
      }
      const btn = document.getElementById('btnUploadPdf');
      btn.disabled = true;
      setLoading(true);
      showError('');
      try {
        const fd = new FormData();
        fd.append('file', file);
        const res = await fetch('/api/notices/upload', {
          method: 'POST',
          credentials: 'same-origin',
          body: fd
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.message || 'PDF extraction failed.');
        showToast(data.message || 'PDF extracted successfully!');
        fileInput.value = '';
        document.getElementById('pdfFileName').textContent = I18N[currentLang].choosePdf;
        await loadDashboard();
        await loadNoticeDetail(data.notice.id);
      } catch (err) {
        showError(err.message);
      } finally {
        btn.disabled = false;
        setLoading(false);
      }
    });

    // Notice Q&A
    document.getElementById('noticeQaForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      if (!selectedNoticeId) return;
      const input = document.getElementById('noticeQaInput');
      const resultEl = document.getElementById('noticeQaResult');
      const question = input.value.trim();
      if (!question) return;
      setLoading(true);
      try {
        const res = await fetch(`/api/notices/${selectedNoticeId}/ask`, {
          method: 'POST',
          credentials: 'same-origin',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ question, language: currentLang })
        });
        const data = await res.json();
        resultEl.hidden = false;
        resultEl.classList.toggle('unsupported', !data.supported);
        resultEl.textContent = data.answer;
      } catch (err) {
        showError(err.message);
      } finally {
        setLoading(false);
      }
    });

    // FuturePath AI Chat
    appendChatBubble(
      'bot',
      'Hello! I am FuturePath AI (English & Telugu). Ask me about your profile, skill gaps, roadmap progress, matched opportunities, or uploaded notice PDFs.'
    );
    document.getElementById('dashChatForm').addEventListener('submit', (e) => {
      e.preventDefault();
      const input = document.getElementById('dashChatInput');
      const q = input.value.trim();
      if (!q) return;
      input.value = '';
      sendAssistantQuestion(q);
    });
    document.querySelectorAll('[data-dash-prompt]').forEach((btn) => {
      btn.addEventListener('click', () => sendAssistantQuestion(btn.dataset.dashPrompt));
    });

    // Profile Update Form
    document.getElementById('dashProfileForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const msgEl = document.getElementById('dashProfileMsg');
      msgEl.textContent = '';
      if (!lastSummary || !lastSummary.authenticated) {
        msgEl.textContent = 'Please sign in via the Landing Page before saving profile updates to SQLite.';
        return;
      }
      const cgpaRaw = document.getElementById('dpCgpa').value.trim();
      const payload = {
        full_name: document.getElementById('dpName').value.trim(),
        branch: document.getElementById('dpBranch').value,
        academic_year: document.getElementById('dpYear').value,
        cgpa: cgpaRaw === '' ? null : Number(cgpaRaw),
        preferred_language: document.getElementById('dpLang').value,
        career_goal_slug: document.getElementById('dpGoal').value,
        career_interests: document.getElementById('dpInterests').value.split(',').map((s) => s.trim()).filter(Boolean),
        technical_skills: document.getElementById('dpSkills').value.split(',').map((s) => s.trim()).filter(Boolean),
        career_goals_text: document.getElementById('dpGoalsText').value.trim()
      };
      setLoading(true);
      try {
        await API.updateProfile(payload, false);
        currentGoal = payload.career_goal_slug;
        showToast('Profile updated in SQLite & charts refreshed!');
        await loadDashboard();
      } catch (err) {
        msgEl.textContent = err.message || 'Could not update profile.';
      } finally {
        setLoading(false);
      }
    });

    loadDashboard();
  });
})();
