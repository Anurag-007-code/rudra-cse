# LearnSphere – Project Structure

learnsphere/
├── index.html                  # Main HTML (all sections)
├── css/
│   ├── base.css                # Global variables, nav, hero, sections, animations
│   ├── dashboard.css           # Dashboard layout, sidebar, cards, lesson, activity
│   ├── auth.css                # Sign in / Sign up modal
│   ├── forgot-password.css     # Forgot password flow (OTP, reset steps)
│   └── onboarding.css          # Onboarding quiz screen
├── js/
│   ├── tabs.js                 # Hero tabs, curriculum tabs, scroll reveal, level data, modal/path logic
│   ├── dashboard.js            # Dashboard open/close, tab switching, lesson tabs, canvas chart
│   ├── auth.js                 # Auth form submit, open/close auth modal
│   └── onboarding.js           # Forgot password flow, OTP, onboarding quiz, result screen
└── assets/                     # Place images, icons, fonts here

## External Dependencies (loaded via CDN in index.html)
- Google Fonts: Cormorant Garamond + Manrope
  https://fonts.googleapis.com/css2?family=Cormorant+Garamond...

## Notes
- No build tool required — open index.html directly in a browser or VS Code Live Server
- All JS files must load in order (tabs.js → dashboard.js → auth.js → onboarding.js)
  because later files depend on `levels` data and `selectedLevel` from tabs.js
- The Cloudflare email-decode script has been removed (was auto-injected by hosting, not project code)
