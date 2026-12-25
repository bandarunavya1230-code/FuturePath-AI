/* ==========================================================================
   FuturePath AI — Realistic Academic Platform Dataset
   All client-side demo data powers the live console, lab, and onboarding.
   ========================================================================== */

window.FUTUREPATH_DATA = {
  roles: {
    fullstack: {
      id: 'fullstack',
      title: 'Full-Stack Developer',
      subtitle: 'Build scalable web products from responsive UIs to APIs and databases.',
      coreSkills: [
        'HTML & CSS',
        'JavaScript',
        'React / Next.js',
        'Node.js & APIs',
        'SQL & Databases',
        'Git & CI/CD',
        'Testing & Security'
      ],
      defaultSelected: ['HTML & CSS', 'JavaScript', 'React / Next.js', 'SQL & Databases', 'Git & CI/CD'],
      portfolioScore: 68,
      recommendation: 'Ship one deployed full-stack app with authentication, automated unit tests, and REST API documentation to stand out in campus placements.',
      roadmap: [
        {
          phase: 'Phase 1 · Foundations',
          duration: 'Weeks 1–2',
          tasks: [
            { id: 'fs-1', title: 'Build a semantic, accessible responsive layout using CSS Grid & Flexbox', skill: 'HTML & CSS', hours: '4h' },
            { id: 'fs-2', title: 'Master async JavaScript, closures, fetch API, and error handling patterns', skill: 'JavaScript', hours: '6h' }
          ]
        },
        {
          phase: 'Phase 2 · Frontend & State',
          duration: 'Weeks 3–4',
          tasks: [
            { id: 'fs-3', title: 'Create a modular React dashboard with reusable hooks and routing', skill: 'React / Next.js', hours: '8h' },
            { id: 'fs-4', title: 'Integrate live API filters, pagination, and optimistic UI states', skill: 'React / Next.js', hours: '5h' }
          ]
        },
        {
          phase: 'Phase 3 · Backend & Data',
          duration: 'Weeks 5–6',
          tasks: [
            { id: 'fs-5', title: 'Design normalized SQL schemas and build a REST API with Node.js & Express', skill: 'Node.js & APIs', hours: '9h' },
            { id: 'fs-6', title: 'Implement JWT authentication, validation, and rate limiting', skill: 'Testing & Security', hours: '6h' }
          ]
        },
        {
          phase: 'Phase 4 · Launch & Placements',
          duration: 'Weeks 7–8',
          tasks: [
            { id: 'fs-7', title: 'Add automated integration tests and deploy with a GitHub Actions CI pipeline', skill: 'Git & CI/CD', hours: '5h' },
            { id: 'fs-8', title: 'Publish case study README and rehearse 5 system design interview prompts', skill: 'Portfolio', hours: '4h' }
          ]
        }
      ]
    },

    data: {
      id: 'data',
      title: 'Data Analyst',
      subtitle: 'Transform raw institutional and business datasets into crisp decisions.',
      coreSkills: [
        'SQL & Databases',
        'Python',
        'Excel & Modeling',
        'Data Visualization',
        'Statistics',
        'Data Cleaning',
        'Storytelling'
      ],
      defaultSelected: ['SQL & Databases', 'Excel & Modeling', 'Data Visualization', 'Data Cleaning'],
      portfolioScore: 62,
      recommendation: 'Publish an end-to-end exploratory analysis notebook paired with an interactive executive dashboard answering a real business question.',
      roadmap: [
        {
          phase: 'Phase 1 · Query & Spreadsheet Mastery',
          duration: 'Weeks 1–2',
          tasks: [
            { id: 'da-1', title: 'Practice SQL joins, CTEs, and window functions on 20 real case queries', skill: 'SQL & Databases', hours: '6h' },
            { id: 'da-2', title: 'Build a KPI tracker in Excel using pivot tables and dynamic lookups', skill: 'Excel & Modeling', hours: '4h' }
          ]
        },
        {
          phase: 'Phase 2 · Python Analysis',
          duration: 'Weeks 3–4',
          tasks: [
            { id: 'da-3', title: 'Clean and transform messy multi-table CSVs using pandas and NumPy', skill: 'Data Cleaning', hours: '7h' },
            { id: 'da-4', title: 'Apply hypothesis testing, correlation, and confidence intervals', skill: 'Statistics', hours: '6h' }
          ]
        },
        {
          phase: 'Phase 3 · Visual Storytelling',
          duration: 'Weeks 5–6',
          tasks: [
            { id: 'da-5', title: 'Design a clean Power BI or Tableau dashboard with clear drill-downs', skill: 'Data Visualization', hours: '8h' },
            { id: 'da-6', title: 'Write a 1-page executive insight memo summarizing recommendations', skill: 'Storytelling', hours: '3h' }
          ]
        }
      ]
    },

    ml: {
      id: 'ml',
      title: 'AI / ML Engineer',
      subtitle: 'Design, evaluate, and ship reliable machine learning and LLM systems.',
      coreSkills: [
        'Python',
        'Statistics',
        'Machine Learning',
        'Deep Learning',
        'Data Cleaning',
        'SQL & Databases',
        'MLOps & APIs'
      ],
      defaultSelected: ['Python', 'Statistics', 'Data Cleaning', 'SQL & Databases'],
      portfolioScore: 59,
      recommendation: 'Go beyond notebook accuracy: wrap one trained model behind a fast API with evaluation metrics, latency benchmarks, and drift notes.',
      roadmap: [
        {
          phase: 'Phase 1 · Math & Python Foundations',
          duration: 'Weeks 1–2',
          tasks: [
            { id: 'ml-1', title: 'Refresh linear algebra, probability distributions, and gradient descent', skill: 'Statistics', hours: '6h' },
            { id: 'ml-2', title: 'Build a clean feature-engineering pipeline in scikit-learn', skill: 'Data Cleaning', hours: '5h' }
          ]
        },
        {
          phase: 'Phase 2 · Core Modeling',
          duration: 'Weeks 3–5',
          tasks: [
            { id: 'ml-3', title: 'Train and cross-validate tree ensembles with proper precision/recall metrics', skill: 'Machine Learning', hours: '8h' },
            { id: 'ml-4', title: 'Fine-tune a compact transformer or CNN model in PyTorch', skill: 'Deep Learning', hours: '10h' }
          ]
        },
        {
          phase: 'Phase 3 · Production AI',
          duration: 'Weeks 6–8',
          tasks: [
            { id: 'ml-5', title: 'Serve model predictions with FastAPI, input validation, and structured logging', skill: 'MLOps & APIs', hours: '7h' },
            { id: 'ml-6', title: 'Document model cards, bias checks, and reproducible training scripts', skill: 'Portfolio', hours: '4h' }
          ]
        }
      ]
    },

    datascientist: {
      id: 'datascientist',
      title: 'Data Scientist',
      subtitle: 'Combine statistical inference, experimentation, and machine learning to solve complex questions.',
      coreSkills: [
        'Python',
        'SQL & Databases',
        'Statistics',
        'Data Cleaning',
        'Feature Engineering',
        'Machine Learning',
        'A/B Testing',
        'Data Visualization'
      ],
      defaultSelected: ['Python', 'SQL & Databases', 'Statistics', 'Data Cleaning'],
      portfolioScore: 64,
      recommendation: 'Publish one end-to-end case study covering exploratory analysis, feature engineering, A/B testing assumptions, and clear business storytelling.',
      roadmap: [
        {
          phase: 'Phase 1 · Foundations',
          duration: 'Weeks 1–2',
          tasks: [
            { id: 'ds-1', title: 'Master Python data wrangling with pandas, vectorization, and notebooks', skill: 'Python', hours: '6h' },
            { id: 'ds-2', title: 'Practice SQL window functions, CTEs, and cohort queries on sample tables', skill: 'SQL & Databases', hours: '6h' }
          ]
        },
        {
          phase: 'Phase 2 · Statistics & Prep',
          duration: 'Weeks 3–4',
          tasks: [
            { id: 'ds-3', title: 'Apply confidence intervals, p-values, and regression diagnostics', skill: 'Statistics', hours: '7h' },
            { id: 'ds-4', title: 'Handle missing values, outliers, and skewed distributions cleanly', skill: 'Data Cleaning', hours: '5h' }
          ]
        },
        {
          phase: 'Phase 3 · Feature & Modeling',
          duration: 'Weeks 5–6',
          tasks: [
            { id: 'ds-5', title: 'Design reusable feature encoding, scaling, and TF-IDF pipelines', skill: 'Feature Engineering', hours: '6h' },
            { id: 'ds-6', title: 'Build and interpret supervised classification & regression models', skill: 'Machine Learning', hours: '8h' }
          ]
        },
        {
          phase: 'Phase 4 · Experimentation & Impact',
          duration: 'Weeks 7–8',
          tasks: [
            { id: 'ds-7', title: 'Design an A/B experiment calculating sample size, power, and lift', skill: 'A/B Testing', hours: '5h' },
            { id: 'ds-8', title: 'Create an executive visual report communicating model insights', skill: 'Data Visualization', hours: '4h' }
          ]
        }
      ]
    },

    software: {
      id: 'software',
      title: 'Software Engineer',
      subtitle: 'Engineer reliable, maintainable backend services and high-performance software systems.',
      coreSkills: [
        'Java / C++',
        'Python',
        'Data Structures & DSA',
        'SQL & Databases',
        'Git & CI/CD',
        'System Design',
        'Testing & Security',
        'Cloud Basics'
      ],
      defaultSelected: ['Java / C++', 'Python', 'SQL & Databases', 'Git & CI/CD'],
      portfolioScore: 66,
      recommendation: 'Pair consistent DSA problem-solving with one clean backend service demonstrating unit testing, Git workflows, and basic system design.',
      roadmap: [
        {
          phase: 'Phase 1 · Core Programming',
          duration: 'Weeks 1–2',
          tasks: [
            { id: 'se-1', title: 'Master OOP, memory basics, and clean code structure in Java or C++', skill: 'Java / C++', hours: '7h' },
            { id: 'se-2', title: 'Build CLI utilities and automated scripts using modular Python', skill: 'Python', hours: '5h' }
          ]
        },
        {
          phase: 'Phase 2 · Algorithms & Data',
          duration: 'Weeks 3–4',
          tasks: [
            { id: 'se-3', title: 'Solve 30 graded problems covering trees, graphs, heaps, and DP', skill: 'Data Structures & DSA', hours: '10h' },
            { id: 'se-4', title: 'Design relational schemas with transactions, indexes, and constraints', skill: 'SQL & Databases', hours: '6h' }
          ]
        },
        {
          phase: 'Phase 3 · Engineering Craft',
          duration: 'Weeks 5–6',
          tasks: [
            { id: 'se-5', title: 'Practice branching, code reviews, and automated CI test pipelines', skill: 'Git & CI/CD', hours: '4h' },
            { id: 'se-6', title: 'Add unit tests, input sanitization, and auth hardening to a REST API', skill: 'Testing & Security', hours: '6h' }
          ]
        },
        {
          phase: 'Phase 4 · Scale & Architecture',
          duration: 'Weeks 7–8',
          tasks: [
            { id: 'se-7', title: 'Diagram load balancing, caching, queues, and API rate limits', skill: 'System Design', hours: '7h' },
            { id: 'se-8', title: 'Containerize and deploy a sample service with health monitoring', skill: 'Cloud Basics', hours: '5h' }
          ]
        }
      ]
    },

    product: {
      id: 'product',
      title: 'Product Designer',
      subtitle: 'Craft intuitive, research-backed digital experiences across devices.',
      coreSkills: [
        'User Research',
        'Wireframing',
        'Figma & Prototyping',
        'Design Systems',
        'Accessibility',
        'HTML & CSS',
        'Storytelling'
      ],
      defaultSelected: ['Wireframing', 'Figma & Prototyping', 'Accessibility', 'Storytelling'],
      portfolioScore: 71,
      recommendation: 'Strengthen your case studies with real usability test metrics (task time, drop-off rate) and component tokens built in Figma.',
      roadmap: [
        {
          phase: 'Phase 1 · Discovery & Research',
          duration: 'Weeks 1–2',
          tasks: [
            { id: 'pd-1', title: 'Conduct 5 structured student interviews and synthesize an affinity map', skill: 'User Research', hours: '5h' },
            { id: 'pd-2', title: 'Sketch low-fidelity user flows solving one measurable friction point', skill: 'Wireframing', hours: '4h' }
          ]
        },
        {
          phase: 'Phase 2 · Systems & Craft',
          duration: 'Weeks 3–5',
          tasks: [
            { id: 'pd-3', title: 'Create a reusable Figma token system (type scale, color roles, auto-layout)', skill: 'Design Systems', hours: '8h' },
            { id: 'pd-4', title: 'Audit prototypes for WCAG AA contrast, keyboard navigation, and focus states', skill: 'Accessibility', hours: '4h' }
          ]
        },
        {
          phase: 'Phase 3 · Case Study Launch',
          duration: 'Weeks 6–7',
          tasks: [
            { id: 'pd-5', title: 'Prototype interactive micro-states and test with 3 fresh peer users', skill: 'Figma & Prototyping', hours: '6h' },
            { id: 'pd-6', title: 'Publish a concise portfolio case study highlighting problem → impact', skill: 'Storytelling', hours: '5h' }
          ]
        }
      ]
    }
  },

  opportunities: [
    {
      id: 'opp-1',
      title: 'Software Engineering Summer Intern',
      org: 'NovaGrid Technologies',
      category: 'Internship',
      location: 'Bengaluru · Hybrid',
      deadline: '2027-01-22',
      deadlineLabel: '22 Jan 2027',
      stipend: '₹45,000 / month',
      eligibility: 'Pre-final & Final Year B.Tech / MCA · CGPA ≥ 7.0',
      skills: ['JavaScript', 'React / Next.js', 'Node.js & APIs', 'SQL & Databases'],
      summary: 'Join the cloud observability team to ship accessible dashboards, REST endpoints, and automated regression checks for enterprise campuses.'
    },
    {
      id: 'opp-2',
      title: 'National Merit-cum-Means STEM Scholarship',
      org: 'Academic Futures Foundation',
      category: 'Scholarship',
      location: 'Remote / Pan-India',
      deadline: '2027-01-14',
      deadlineLabel: '14 Jan 2027',
      stipend: '₹1,20,000 / year',
      eligibility: 'Undergraduate Years 2–4 · CGPA ≥ 7.5',
      skills: ['Statistics', 'Python', 'HTML & CSS'],
      summary: 'Annual tuition and research equipment grant supporting promising engineering, data, and applied science undergraduates.'
    },
    {
      id: 'opp-3',
      title: 'CampusAI National Innovation Hackathon',
      org: 'EduTech Collective & Cloud Labs',
      category: 'Hackathon',
      location: 'Hyderabad + Online Track',
      deadline: '2027-01-28',
      deadlineLabel: '28 Jan 2027',
      stipend: '₹5,00,000 Prize Pool',
      eligibility: 'Open to teams of 2–4 students from any branch',
      skills: ['Python', 'Machine Learning', 'React / Next.js', 'Figma & Prototyping'],
      summary: '48-hour builder sprint focused on accessibility tools, smart scheduling, notice summarization, and inclusive campus analytics.'
    },
    {
      id: 'opp-4',
      title: 'Applied Analytics Undergraduate Fellow',
      org: 'Center for Urban Data Science',
      category: 'Research',
      location: 'Mumbai · On-Campus',
      deadline: '2027-02-05',
      deadlineLabel: '05 Feb 2027',
      stipend: '₹28,000 / month + Publication',
      eligibility: '3rd/4th Year STEM or Economics students',
      skills: ['SQL & Databases', 'Python', 'Data Visualization', 'Statistics'],
      summary: 'Collaborate with faculty on transit optimization, energy forecasting, and public dashboard storytelling over a 12-week fellowship.'
    },
    {
      id: 'opp-5',
      title: 'Product Design Intern — Learning Systems',
      org: 'Meridian EdLabs',
      category: 'Internship',
      location: 'Remote',
      deadline: '2027-01-30',
      deadlineLabel: '30 Jan 2027',
      stipend: '₹35,000 / month',
      eligibility: 'Design, HCI, or CS students with 2+ case studies',
      skills: ['User Research', 'Wireframing', 'Figma & Prototyping', 'Accessibility'],
      summary: 'Partner with engineers and educators to streamline course planners, student onboarding flows, and mobile accessibility standards.'
    },
    {
      id: 'opp-6',
      title: 'Women in Computing Leadership Grant',
      org: 'Horizon Scholars Network',
      category: 'Scholarship',
      location: 'Global / Virtual Summit',
      deadline: '2027-02-12',
      deadlineLabel: '12 Feb 2027',
      stipend: '₹80,000 + Mentorship',
      eligibility: 'Students demonstrating leadership in campus tech communities',
      skills: ['Git & CI/CD', 'Storytelling', 'Deep Learning', 'MLOps & APIs'],
      summary: 'Combines conference sponsorship, 1-on-1 industry mentorship, and project funding for emerging technical leaders.'
    }
  ],

  sampleNotices: {
    placement: `CIRCULAR NO: PTC/2027/014
Issued by: Training & Placement Cell
Date: 23 December 2026

Subject: Pre-Placement Registration Open — Meridian Cloud Technologies (Software & Data Roles)

All eligible final-year and pre-final-year B.Tech (CSE, ECE, IT) and MCA students with a minimum CGPA of 7.5 and no active backlogs are invited to submit their applications for the upcoming campus recruitment drive.

Application Deadline: 15 January 2027, 5:00 PM IST.
Mandatory Action Items:
1. Upload updated 1-page ATS resume (PDF format) on the Campus Placement Portal.
2. Verify academic transcripts and semester grade sheets.
3. Complete the online coding readiness diagnostic before 13 January 2027.
4. Attend the mandatory pre-placement briefing at Auditorium Hall B.`,

    scholarship: `OFFICE OF THE DEAN — STUDENT AFFAIRS
Reference: DSA/SCH/2026-27/089

Subject: Merit-cum-Means Scholarship Renewal & New Applications

Students enrolled in Undergraduate Years 2 to 4 across Science, Engineering, and Design departments with CGPA >= 7.8 are eligible to apply for the Academic Excellence & Need Grant worth Rs. 75,000 per year.

Submission Deadline: 12 January 2027.
Required Documents:
- Latest official semester marksheet signed by HOD.
- Current tuition fee receipt and bank passbook copy.
- Family annual income verification certificate.
Submit sealed copies at Administrative Block A, Window 3, or upload via the Student Portal.`,

    hackathon: `DEPARTMENT OF INNOVATION & ENTREPRENEURSHIP
Notice ID: IED/EVT/402

Subject: Winter Smart Campus Hackathon 2027 — Team Registration Open

Calling all undergraduate and postgraduate students from any discipline! Form teams of 2 to 4 builders to solve real campus challenges in sustainability, notice automation, accessibility, and student wellness.

Registration Closes: 28 January 2027.
Event Highlights:
- Submit a 1-page problem pitch slide deck during registration.
- Confirm team mentor slot inside the Innovation Lab portal.
- Prizes worth Rs. 2,50,000 plus direct incubation mentorship for top 3 teams.`
  },

  journeySteps: [
    {
      kicker: 'STEP 01 OF 03 · PERSONALIZATION',
      title: 'Start with who you are—not a generic template.',
      desc: 'FuturePath AI combines your major, year of study, current skills, and dream role into a single living profile that adapts as you complete courses, projects, and certifications.',
      tags: ['Major & Semester', 'Skill Self-Assessment', 'Target Roles', 'Saved Locally'],
      metricNum: '90s',
      metricLabel: 'Average setup time for a personalized academic dashboard'
    },
    {
      kicker: 'STEP 02 OF 03 · SMART DISCOVERY',
      title: 'Surface the right opportunities before deadlines pass.',
      desc: 'Stop scrolling through outdated bulletin boards and endless emails. Every internship, scholarship, hackathon, and campus circular is scored against your eligibility and skill match.',
      tags: ['Eligibility Check', 'Match Percentage', 'Deadline Alerts', 'One-Click Bookmarks'],
      metricNum: '3,800+',
      metricLabel: 'Active internships, scholarships, hackathons & research roles tracked'
    },
    {
      kicker: 'STEP 03 OF 03 · GUIDED MOMENTUM',
      title: 'Turn insight into weekly, trackable progress.',
      desc: 'Convert priority skill gaps straight into structured milestones. Check off tasks, download study plans, ask the Campus Assistant for help, and watch your readiness score climb.',
      tags: ['Phase Milestones', 'Gap Syncing', 'Calendar Exports', 'Readiness Tracking'],
      metricNum: '+18%',
      metricLabel: 'Average student readiness jump within a single focused semester'
    }
  ],

  infoModals: {
    guide: {
      tag: 'Campus Guide',
      title: 'Getting the Most Out of FuturePath AI',
      html: `
        <p>Use this quick rhythm each week to stay ahead of deadlines without burnout:</p>
        <ul>
          <li><strong>Monday (5 mins):</strong> Paste new department notices into <em>Notice Intelligence</em> and export key deadlines to your calendar.</li>
          <li><strong>Wednesday (15 mins):</strong> Check off one milestone inside your <em>Learning Roadmap</em> and re-run the <em>Skill Gap Analyzer</em>.</li>
          <li><strong>Friday (10 mins):</strong> Review newly ranked roles inside <em>Opportunity Matcher</em> and bookmark top targets.</li>
        </ul>
      `
    },
    privacy: {
      tag: 'Privacy Notice',
      title: 'Student-First Data Protection',
      html: `
        <p>This interactive web application stores your demo profile, selected skills, bookmarked opportunities, and roadmap progress strictly inside your browser's <code>localStorage</code>.</p>
        <ul>
          <li>No passwords or personal profiles are transmitted to external servers.</li>
          <li>You can clear all saved state anytime by signing out or resetting inside your browser settings.</li>
          <li>FuturePath AI is designed around transparent, student-controlled academic records.</li>
        </ul>
      `
    },
    terms: {
      tag: 'Terms of Service',
      title: 'Academic Platform Usage',
      html: `
        <p>FuturePath AI is built to support student career readiness, learning discovery, and campus notice comprehension.</p>
        <ul>
          <li>Opportunity listings, stipends, and sample circulars displayed in the live workspace represent realistic demonstration data.</li>
          <li>Always verify final submission requirements directly with your university department or official recruiter portal.</li>
        </ul>
      `
    },
    contact: {
      tag: 'Contact Team',
      title: 'Partner With FuturePath AI',
      html: `
        <p>Bringing FuturePath AI to your campus placement cell, academic department, or student club?</p>
        <ul>
          <li><strong>Email:</strong> hello@futurepath.ai</li>
          <li><strong>Campus Partnerships:</strong> campuses@futurepath.ai</li>
          <li><strong>Office Hours:</strong> Mon–Fri, 9:00 AM – 6:00 PM IST</li>
        </ul>
        <p style="margin-top:12px;color:#475569;font-size:0.9rem;">Demo note: Join the weekly campus digest form in the Call-to-Action section above for instant confirmation.</p>
      `
    }
  }
};
