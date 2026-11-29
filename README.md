# Cyber Island (Jarvis Dynamic Island)

> **Flagship Windows Dynamic Island & Jarvis AI Co-Pilot**
> Antarmuka Dynamic Island interaktif untuk Windows yang memadukan kontrol sistem real-time, widget produktivitas, visualizer audio, pet companion interaktif, dan integrasi cerdas asisten AI (Ollama).

---

## Fitur Utama

- **Dynamic Island UI/UX:**
  - Animasi fluid berbasis spring physics (4 mode ukuran: Compact, Medium, Expanded, Island).
  - Tampilan visual multi-state (Loading, Empty, Error, Populated) dengan surface glassmorphism dan border luminance.
- **Audio & Media Island:**
  - Integrasi Windows GSMTC (Spotify, YouTube, media player lainnya).
  - Real-time 16-band Audio FFT Visualizer menggunakan WASAPI Loopback.
- **Jarvis Local AI Assistant:**
  - Terintegrasi dengan model lokal melalui Ollama (`qwen2.5:3b`, `llama3.2`, dll.).
  - Clipboard AI Smart Actions (Summarize, Polish, Code Review, Translate).
  - Vision RAG & Semantic Memory Store.
- **Cyber Pet Companion:**
  - Maskot interaktif di atas island dengan state emosi (Happy, Sleepy, Focused, Curious).
  - Mode roaming bebas mengitari layar monitor.
- **Productivity & System Intelligence:**
  - Quick Todo, Focus Timer, System Metrics (CPU/RAM/Battery Sparklines).
  - Dropzone File Processor & Extensible Automation Plugin System.
  - Multi-language support (Bahasa Indonesia & English).

---

## Arsitektur Sistem

- **Frontend:** Electron + Vanilla HTML5/CSS3/ES6 Modular Architecture.
- **Backend:** Python FastAPI (Asynchronous Uvicorn Service) di `http://127.0.0.1:8765`.
- **Communication:** High-frequency bi-directional WebSocket (`/ws/system`) & REST endpoints.

---

## Panduan Instalasi & Menjalankan

### Prasyarat
- Windows 10/11 (64-bit).
- Python 3.10+.
- Node.js 18+.
- (Opsional untuk AI) [Ollama](https://ollama.com/) terpasang dengan model `qwen2.5:3b`.

### 1. Setup Backend
```powershell
cd cyber-island/backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Setup Frontend
```powershell
cd ../frontend
npm install
```

### 3. Menjalankan Aplikasi
Gunakan skrip startup otomatis dari root proyek:
```powershell
cd cyber-island
.\start.ps1
```
Atau jalankan secara terpisah:
- **Terminal 1 (Backend):**
  ```powershell
  cd backend
  .\.venv\Scripts\python.exe server.py
  ```
- **Terminal 2 (Frontend):**
  ```powershell
  cd frontend
  npm start
  ```

---

## Lisensi
Proyek ini dilisensikan di bawah lisensi MIT.
