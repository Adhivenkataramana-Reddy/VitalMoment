# VitalMoment-UI — Project Handoff Notes

> **Purpose:** Complete technical snapshot of `d:\VitalMoment-UI` so another AI model or developer can resume work immediately without re-exploring the codebase.

---

## 1. Project Overview

**VitalMoment** is an academic Phase II AI & Computer Vision emergency care prototype designed to provide adaptive, real-time first-aid guidance for external injuries (such as cuts and external bleeding).

Unlike static first-aid checklists, the intended end-to-end architecture observes the scene via webcam, detects visible wounds (**YOLOv8**), tracks hand landmarks (**MediaPipe**), builds a semantic state, verifies whether the user's hand is correctly positioned over the wound, and advances the **First-Aid Protocol Engine** only when the physical action is confirmed.

This repository (`VitalMoment-UI`) is the **frontend web application** built with React, Vite, and Tailwind CSS.

---

## 2. Tech Stack & Dependencies (`package.json`)

- **Framework:** `react` (`^18.3.1`), `react-dom` (`^18.3.1`)
- **Routing:** `react-router-dom` (`^6.28.0`)
- **Icons:** `lucide-react` (`^0.460.0`)
- **HTTP Client:** `axios` (`^1.7.7`)
- **Build Tool:** `vite` (`^6.0.0`, `@vitejs/plugin-react` `^4.3.4`, `"type": "module"`)
- **Styling:** `tailwindcss` (`^3.4.15`), `postcss` (`^8.4.49`), `autoprefixer` (`^10.4.20`)
- **Font:** `Inter` loaded via Google Fonts in `index.html`

Scripts in `package.json`:
- `npm run dev` → `vite` (port `5173`, `open: false` in `vite.config.js`)
- `npm run build` → `vite build` (outputs to `dist/`)
- `npm run preview` → `vite preview`

---

## 3. Repository File Structure

```text
d:\VitalMoment-UI\
├── .env.example                 # Documents VITE_API_URL=http://localhost:8000/api
├── index.html                   # Root HTML, Inter font, /favicon.svg, #root mount
├── package.json
├── package-lock.json
├── postcss.config.js
├── tailwind.config.js           # Custom color palette & Inter sans font
├── vite.config.js               # Port 5173, React plugin
├── public\
│   └── favicon.svg              # Blue rounded-square heart SVG favicon
└── src\
    ├── main.jsx                 # ReactDOM.createRoot -> <App />
    ├── App.jsx                  # BrowserRouter & all public/dashboard/404 routes
    ├── index.css                # Tailwind directives + component utility classes
    ├── services\
    │   └── api.js               # Axios instance + vm_token Bearer & 401 interceptors
    ├── layouts\
    │   └── DashboardLayout.jsx  # Sidebar + DashboardHeader + <Outlet />, synced collapse & page title
    ├── components\
    │   ├── Button.jsx           # Reusable button (primary, secondary, outline, teal, ghost, danger; sm/md/lg)
    │   ├── DashboardHeader.jsx  # Sticky top bar (mobile menu trigger, title, notifications bell, profile link)
    │   ├── FeatureCard.jsx      # Equal-height card (h-full flex flex-col) with accent icon & optional step badge
    │   ├── Footer.jsx           # Marketing footer with Quick Links & Medical Disclaimer
    │   ├── Navbar.jsx           # Fixed top landing navbar with smooth-scroll section links & mobile menu
    │   └── Sidebar.jsx          # Collapsible/responsive dashboard sidebar + Logout handler
    └── pages\
        ├── Home.jsx             # Landing page (Hero, #how-it-works 5-step pipeline, Tech stack, #about, CTA)
        ├── Login.jsx            # Sign-in UI with client validation (currently simulated timeout -> /dashboard)
        ├── Register.jsx         # Sign-up UI with password checks & terms validation (currently simulated)
        ├── Dashboard.jsx        # /dashboard overview (banner, status cards, pipeline cards, protocols, safety notice)
        ├── Assistance.jsx       # /assistance live camera (getUserMedia) + Simulation Mode + protocol stepper
        ├── HowItWorks.jsx       # /how-it-works inside-dashboard guide (pipeline, 7-stage architecture, stack)
        ├── Profile.jsx          # /profile user & emergency medical details (persisted in localStorage)
        ├── Settings.jsx         # /settings camera/confidence/guidance prefs (persisted in localStorage)
        └── NotFound.jsx         # * 404 fallback page
```

---

## 4. Routing Map (`src/App.jsx`)

| Path | Component | Layout | Notes |
| --- | --- | --- | --- |
| `/` | `Home` | Standalone (`Navbar` + `Footer`) | Has `#how-it-works` and `#about` sections (`scroll-mt-16`) |
| `/login` | `Login` | Standalone | Navigates to `/dashboard` on submit |
| `/register` | `Register` | Standalone | Navigates to `/dashboard` on submit |
| `/dashboard` | `Dashboard` | `DashboardLayout` | Header title: `"Overview"` |
| `/assistance` | `Assistance` | `DashboardLayout` | Header title: `"Start Assistance"`; reads `?protocol=external-bleeding` or `minor-cut` |
| `/how-it-works` | `HowItWorks` | `DashboardLayout` | Header title: `"How It Works"` |
| `/profile` | `Profile` | `DashboardLayout` | Header title: `"Profile"` |
| `/settings` | `Settings` | `DashboardLayout` | Header title: `"Settings"` |
| `*` | `NotFound` | Standalone | Links back to `/` and `/dashboard` |

---

## 5. Design System & Styling

### Tailwind Theme (`tailwind.config.js`)
- `navy` (`DEFAULT: #142D4E`, scales `50`–`900`)
- `brand.blue` (`#2563EB`), `brand.teal` (`#14B8A6`)
- `surface` (`DEFAULT: #F5F8FC`, `white: #FFFFFF`)
- `content.primary` (`#172B4D`), `content.secondary` (`#64748B`)
- `success` (`#16A34A`), `warning` (`#F59E0B`), `danger` (`#DC2626`)
- `fontFamily.sans`: `['Inter', 'system-ui', '-apple-system', 'sans-serif']`

### Reusable CSS Classes (`src/index.css` `@layer components`)
- `.btn-primary`, `.btn-secondary`, `.btn-outline`, `.btn-teal`
- `.card` (`bg-white rounded-xl shadow-sm border border-gray-100 p-6`)
- `.input-field`
- `.section-title`, `.section-subtitle`

---

## 6. API, Auth & Local State Details

- **API Client (`src/services/api.js`):**
  - `baseURL`: `import.meta.env.VITE_API_URL || 'http://localhost:8000/api'`
  - Request interceptor reads `sessionStorage.getItem('vm_token')` and sets `Authorization: Bearer <token>`.
  - Response interceptor removes `vm_token` on HTTP `401`.
- **Auth State (Currently Mocked):**
  - `Login.jsx` and `Register.jsx` perform client-side validation and use a `600ms` `setTimeout` before navigating to `/dashboard`. They do **not** call `api.js` or set `vm_token` yet.
  - `Sidebar.jsx` `handleLogout` clears `sessionStorage.removeItem('vm_token')` and navigates to `/`.
  - Dashboard routes are **not** currently guarded by an auth wrapper.
- **Browser Storage Keys:**
  - `sessionStorage`: `'vm_token'` (JWT/auth token placeholder)
  - `localStorage`: `'vm_profile'` (`Profile.jsx` — `name`, `email`, `emergencyContactName`, `emergencyContactPhone`, `bloodType`, `medicalNotes`)
  - `localStorage`: `'vm_settings'` (`Settings.jsx` — `cameraResolution`, `confidenceThreshold`, `voiceGuidance`, `autoAdvance`)

---

## 7. Current Capabilities vs. Mocked/Pending Backend Integration

### Already Implemented & Working
- Complete React Router setup and all public + dashboard pages.
- Responsive `DashboardLayout` with synchronized desktop sidebar collapse (`lg:pl-20` / `lg:pl-64`) and dynamic route-based header titles.
- `Assistance.jsx` supports real browser webcam access via `navigator.mediaDevices.getUserMedia` (with clean track cleanup on stop/unmount), a **Simulation Mode** toggle when no camera is available, two multi-step protocols (`external-bleeding` with 5 steps, `minor-cut` with 4 steps), and manual step verification/reset.
- `How It Works` sections on both `Home.jsx` and `HowItWorks.jsx` have equal-height `FeatureCard`s, centered `ChevronRight` connectors, non-overlapping top-right step badges, and `xl:grid-cols-5` inside `HowItWorks.jsx` to avoid sidebar cramping on `1024px–1279px` screens.
- Production build (`vite build`) verified passing (`dist/` generated cleanly).

### Not Yet Implemented (Next Steps for Continuation)
1. **Backend Auth & Route Guards:**
   - Wire `Login.jsx` and `Register.jsx` to backend `/auth/login` and `/auth/register` endpoints via `src/services/api.js`, store token in `vm_token`, and protect dashboard routes if authentication is required.
2. **Real Computer Vision Integration in `Assistance.jsx`:**
   - Stream webcam frames (e.g., via WebSocket or periodic POST to Python/FastAPI backend running OpenCV + YOLOv8 + MediaPipe) and render live bounding boxes/hand landmarks on a `<canvas>` overlay.
   - Read `'vm_settings'` from `localStorage` inside `Assistance.jsx` to apply `cameraResolution`, `confidenceThreshold`, `autoAdvance`, and `voiceGuidance` (e.g., browser `window.speechSynthesis`).
3. **Header & Profile Integration:**
   - Connect `DashboardHeader.jsx` user display name (`"User"`) to the logged-in user / `vm_profile`, and wire the notifications bell button to real alerts or a dropdown.
4. **Testing & Linting:**
   - Add ESLint config and unit/component tests (e.g., Vitest + React Testing Library); none are configured yet.

---

## 8. Local Environment Notes (Windows)

- On this machine, `npm` was not available on the default `PATH` because `C:\nvm4w\nodejs` was absent, while Node.js **v20.20.0** is installed at `C:\Users\adhit\AppData\Local\nvm\v20.20.0`.
- If `npm run dev` / `npm run build` fails with `'npm' is not recognized`, either prepend `C:\Users\adhit\AppData\Local\nvm\v20.20.0` to `PATH` or run Vite directly:
  ```powershell
  C:\Users\adhit\AppData\Local\nvm\v20.20.0\node.exe node_modules\vite\bin\vite.js
  ```
- Also note: `chrome_devtools` MCP browser tools were not connected in this environment, so live visual rendering in Chrome has not been automated—verify UI changes manually in a browser at `http://localhost:5173/`.
