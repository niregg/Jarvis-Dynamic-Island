# Cyber Island — Master Roadmap (6 Fase)

Arsitektur pengembangan bertahap untuk membawa **Cyber Island** menjadi Dynamic Island desktop kelas flagship di Windows.

---

## Fase 1 — Fondasi Sistem, Keandalan & Pengaturan Inti
- [x] **Backend Watchdog & Self-Heal Monitor**: Pantau kesehatan backend Python + auto-restart jika macet, indikator RAM/CPU milik Cyber Island sendiri, serta tombol ekspor log diagnostik.
- [x] **Settings Panel Terpadu + Multi-Monitor**: Panel pengaturan langsung di UI (pilih monitor tujuan, shortcut global, profil auto-hide, sensitivitas Mini Lirik, backup).
- [x] **Multi-Language UI Switcher (`ID / EN / JP`)**: Pergantian bahasa seluruh antarmuka dan balasan pet secara instan.
- [x] **Fullscreen Auto-Hide (Game & Film)**: Deteksi otomatis jendela fullscreen agar notch sembunyi, muncul lagi saat kursor menyentuh tepi atas `0.4` detik.
- [x] **Zero-Click Pill Gestures**: Scroll wheel di atas pill untuk Volume (`Shift+Scroll` Brightness, klik tengah Play/Pause) + swipe horizontal untuk Prev/Next lagu atau Virtual Desktop.
- [x] **Ambient Idle Pill**: Tampilan jam minimalis, cuaca lokal, atau indikator progres download aktif saat idle.

---

## Fase 2 — OS-Level Dynamic Island Peeks, Hardware & Keamanan
- [x] **Live Windows Notification Intercept (`WinRT UserNotificationListener`)**: Notifikasi masuk tampil sebagai *auto-peek* di notch dengan ikon & cuplikan pesan.
- [x] **Hardware Event Peeks Otomatis**: Charger colok/cabut, persentase baterai & peringatan `< 20%`, Bluetooth connect/disconnect, USB/SD Card Auto-Peek + tombol 1-klik **Buka** & **Safe Eject**, serta OSD Volume/Brightness/CapsLock.
- [x] **Indikator Privasi Mic & Kamera**: Titik indikator oranye/hijau real-time saat aplikasi memakai mikrofon/webcam.
- [x] **Kontrol Hardware & Proses**: 1-klik Audio Output Switcher, Brightness & Night Light Slider, Power Plan Switcher (`Quiet / Balanced / Performance`), Top Culprit Thermal/RAM Killer, Startup & Background Bloat Manager, Downloads Folder Watcher (*peek* file selesai unduh), dan Disk `C:`/`D:` Storage Guardian.
- [x] **Security, Privacy & Presentation Shield**: Clipboard Secret Auto-Sanitizer, 1-klik Presentation / Share-Screen Mode, dan Encrypted Local 2FA (TOTP) Strip berbasis DPAPI Windows.

---

## Fase 3 — Audio Presisi, Karaoke & Living Companion 2.0
- [x] **Real-Time FFT Spectrum (WASAPI Loopback)**: Spektrum Bass/Mid/Treble nyata untuk 16-bar equalizer pet & mini visualizer.
- [x] **Multi-Session Media Switcher**: Pilih sesi aktif (mis. Spotify vs Chrome) dalam 1 klik di tab `Music`.
- [x] **Kalibrasi Offset Lirik (`-0.5s` / `+0.5s`) & Toggle Manual (`Music` ↔ `Video`)**.
- [x] **Romaji / Terjemahan Lirik Otomatis**: Baris bantu di bawah lirik aktif untuk lagu Jepang/Korea (`pykakasi`).
- [x] **Quick Audio Profile & Mic Noise Gate**: Preset suara cepat (*Vocal Clear*, *Bass Boost*, *Late Night*) + reduksi bising mikrofon.
- [x] **Living Companion 2.0**: Transisi fisika (*spring* headphone/mic, reaksi baterai rendah & notifikasi), Typing & Activity Mirroring, serta opsi Desktop Roaming Mode.

---

## Fase 4 — Jarvis AI Multimodal, Suara Natural & RAG Lokal
- [x] **Quick OCR (`WinRT OcrEngine`) & Screen Vision ("Lihat Layar Ini")**: Tangkap area/jendela aktif untuk ekstrak teks/error atau analisis visual lokal.
- [x] **Local Document RAG**: Indeks folder PDF, jurnal, dan catatan `.md`/`.txt` secara lokal (SQLite FTS5) agar Jarvis menjawab langsung dari dokumen lokal secara offline.
- [x] **Jarvis Multi-Persona Switcher**: Ganti profil 1-klik (*Santai*, *Code Reviewer*, *Editor Skripsi/Akademik*, *Translator*, *Brainstorm*).
- [x] **Proactive Morning Briefing & Evening Recap**: Ringkasan otomatis pagi (To-Do tertunda, cuaca, sisa disk `C:`) dan rekap malam.
- [x] **Natural Voice TTS Upgrade (Edge-TTS / pyttsx3 fallback)** + *hands-free follow-up listening*.
- [x] **Offline Voice Activation ("Hey Jarvis")**: Deteksi kata panggil lokal ringan dengan gelombang suara di pill.

---

## Fase 5 — Produktivitas, DropZone, Workspace & Cross-Device
- [x] **Omni-Search & Command Palette (`Alt+Space`)**: Kalkulator & konverter satuan/mata uang live, pencarian file cepat lintas `C:`/`D:`, snippet/emoji picker, dan *color eyedropper*.
- [x] **Universal Drag-and-Drop Smart Actions**: Tarik file ke notch memunculkan aksi kontekstual (Gambar: kompres/konversi/OCR; Audio/Video: FFmpeg/transkrip Whisper; PDF: ringkas/gabung/ekstrak; Teks/URL: QR Code instan).
- [x] **Spatial Window Orchestrator**: 1-klik **Workspace Layout Restore** (`SetWindowPos`) + **Pin-on-Top** & **Window Opacity Slider** di tab `Apps`.
- [x] **Cross-Device Bridge (Wi-Fi / LAN Lokal)**: Scan QR Code dari HP untuk kirim file ke `Shelf`, sinkronisasi clipboard dua arah lokal, dan *Mobile Remote Control*.
- [x] **Focus Analytics & Digital Wellbeing**: Statistik *screen-time* lokal per aplikasi, skor fokus harian, pengingat istirahat 20-20-20, dan *Calendar / Jadwal Countdown*.

---

## Fase 6 — Contextual App-Aware HUD, Otomasi & Plugin SDK
- [x] **Contextual App-Aware HUD**: Mode Meeting (mute mic global, transkrip & notulen), Mode Gaming (suhu RTX 3050, VRAM, mute Discord), Mode Coding (branch Git & Build/Test watcher), dan Mode Creative Studio (progres render Blender/DaVinci/Unity + GPU Render Watcher `> 80% -> < 5%`).
- [x] **Custom Workflow Macros & Event-Driven Automation ("If This Then Island")**: Aturan otomatis berdasarkan Wi-Fi, aplikasi diluncurkan, dan level baterai.
- [x] **Modular Plugin / Widget SDK**: Arsitektur `plugins/` berbasis manifest JSON sehingga widget tambahan bisa dipasang/dimatikan tanpa mengubah kode inti.

---

## Fase 7: Planned Proactive & Media Flagship Upgrades
- [ ] **Meeting & Call Autopilot**: Deteksi otomatis Zoom/Meet/Teams/Discord, toggle mute/unmute mikrofon & indikator kamera real-time, serta ringkasan meeting 1-klik berbasis Whisper.
- [ ] **Smart Download & Screenshot Catcher**: Auto-peek otomatis saat `Win+Shift+S` atau unduhan baru selesai di folder `Downloads` dengan aksi cepat OCR teks, Compress gambar, Kirim ke HP via LAN Bridge, dan Tanya Jarvis.
- [ ] **Medium Pill Hover Mini-Player**: Tier pill menengah interaktif saat kursor diarahkan ke handle bar, menampilkan cover art mini, visualizer audio, serta kontrol Prev/Play/Next tanpa membuka panel penuh.
- [ ] **Audio Device Quick-Switch + Indikator Baterai Bluetooth**: Pemilih output audio cepat (Speaker ↔ TWS/Headset) di header notch lengkap dengan status baterai perangkat Bluetooth yang terhubung.
