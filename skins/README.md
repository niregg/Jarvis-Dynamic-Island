# Cyber Island Desktop Skins (`skins/`)

Tambah skin desktop sendiri tanpa Rainmeter:

1. Buat folder baru di dalam `skins/` (misalnya `skins/my-widget/`).
2. Buat file `skin.json`:
   ```json
   {
     "id": "my-widget",
     "name": "My Widget",
     "description": "Deskripsi singkat widget.",
     "entry": "index.html",
     "width": 260,
     "height": 120,
     "default_x": 60,
     "default_y": 80,
     "default_active": true,
     "default_scale": 1.0
   }
   ```
3. Buat `index.html` transparan (`background: transparent;`).
   - Untuk mendukung drag presisi: kirim `ipcRenderer.send('skin-drag-start', skinId)` saat `pointerdown` (dengan `setPointerCapture`) dan `ipcRenderer.send('skin-drag-end', skinId)` saat `pointerup`/`pointercancel`.
   - Untuk menerima update skala/warna/format dari Island: dengarkan `ipcRenderer.on('skin-config', (_e, cfg) => ...)`.
   - Backend REST lokal tersedia di `http://127.0.0.1:8765/api/state` atau `/api/hardware/...`.
4. Buka **Cyber Island → Sys → Desktop Skins** lalu klik **Scan**.
