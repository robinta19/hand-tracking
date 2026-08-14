# 🔮 Hand Tracking Portal Lens AR (Web Application)

Aplikasi Web **Hand Tracking Dimensional Portal Lens & Ketapel (Slingshot)** berbasis Python menggunakan **MediaPipe**, **OpenCV**, **Flask**, dan antarmuka web modern bergaya **Cyberpunk Sci-Fi HUD**.

---

## 🌟 Fitur Utama

1. **Dynamic 4-Point Portal Framing (2 Tangan)**:
   - Hubungkan jempol & telunjuk tangan kiri dan kanan untuk membentuk jendela portal dimensi 4-sudut (seperti pada gambar referensi).
   - Efek shader aktif secara real-time hanya di dalam area bingkai tangan dengan batas neon bercahaya dan simpul partikel (*vertex glowing nodes*).

2. **10 Pilihan Shader Dimensional Lens**:
   - 🔥 **Thermal Vision** (Heat Map False-Color kontras tinggi seperti di referensi)
   - 🌐 **Matrix Rain** (Digital Green Phosphor & Scanlines)
   - 🧪 **Bio-Scan X-Ray** (Negative Bone Edge Glow)
   - 🌌 **Cosmic Warp** (Vortex Nebula & Galaksi Berputar)
   - ⚡ **Neon Wireframe** (Holo Edge Bloom Sobel/Canny)
   - 👾 **8-Bit Retro** (Pixel Art Mosaic Quantization)
   - 🌑 **Night Vision** (Phosphor NVG Grain + Vignette)
   - 🌈 **Vaporwave** (Synthwave Magenta/Cyan Duotone)
   - 🌋 **Solar Fire** (Combustion Flame Inferno)
   - 🎨 **Anime Ink** (Manga Comic Line Art)

3. **Ketapel / Slingshot Gesture & Physics Engine**:
   - **Tangan Kiri**: Gestur Peace (✌️) sebagai cagak ketapel.
   - **Tangan Kanan**: Gestur Cubit (👌) sebagai pemegang peluru.
   - Tarik ke belakang untuk mengisi daya (*power charging*), lalu lepaskan cubitan untuk **menembakkan peluru energi bercahaya yang meledak** di layar!

4. **Pinch Lens Portal (1 Tangan)**:
   - Cubit jempol & telunjuk 1 tangan untuk membuat lensa portal bulat portabel yang mengikuti jari.

5. **Web Audio Synthesizer**:
   - Suara dengung ambient portal dimensional, efek transisi lens, suara tarikan ketapel, dan dentuman laser saat peluru ditembakkan.

6. **Web Dashboard & Keyboard Shortcuts**:
   - Shortcut keyboard instan: Tekan angka `1` sampai `0` untuk langsung mengganti filter lens!
   - `S`: Ambil Foto (Snapshot) dengan efek flash kamera.
   - `M`: Flip Mirror Mode.
   - `H`: Toggle Teks HUD.
   - `F`: Fullscreen.

---

## 🚀 Cara Menjalankan

### Cara 1: Menggunakan File Batch (1-Klik)
Cukup klik ganda pada file `run.bat`.

### Cara 2: Lewat Terminal / Command Prompt
```bash
# Pastikan library terinstall
pip install -r requirements.txt

# Jalankan server web
python app.py
```

Buka browser Anda di:
👉 **[http://127.0.0.1:5000](http://127.0.0.1:5000)**

---

## 🖐️ Daftar Lengkap 8 Gestur Tangan AR

| No | Gestur | Simbol | Cara Penggunaan & Efek Visual |
|---|---|---|---|
| 1 | **Portal Frame (2 Tangan)** | 👐 | Buka jempol & telunjuk di kedua tangan untuk membuka jendela dimensi 4-sudut (Quad Portal). |
| 2 | **Ketapel (Slingshot)** | ✌️ + 👌 | Tangan Kiri: Peace (✌️), Tangan Kanan: Cubit (👌). Tarik mundur untuk isi tenaga, lepas untuk **menembak peluru energi meledak**! |
| 3 | **Finger Gun (Pew-Pew)** | 🔫 | 1 Tangan: Telunjuk lurus ke depan, Jempol tegak ke atas. Muncul crosshair bidikan dan **menembakkan rentetan laser otomatis**! |
| 4 | **Doctor Strange Mandala** | 🧙‍♂️ | Buka seluruh telapak tangan menghadap kamera untuk memunculkan **Perisai Sihir Geometris (Eldritch Shield)** berputar dengan rune emas menyala. |
| 5 | **Kamehameha / Plasma Blast** | 💥 | Dekatkan kedua pergelangan tangan saling mengatup untuk mengumpulkan **Bola Plasma Listrik Raksasa** bertegangan tinggi. |
| 6 | **Spider-Man Web Shooter** | 🤘 | Pose Rock-On / Spider-Man (Telunjuk & Kelingking tegak) untuk **menembakkan jaring laba-laba neon** dari pergelangan tangan! |
| 7 | **Finger Heart (Love Portal)** | 🫰 | Silangkan jempol dan telunjuk membentuk Finger Heart Korea untuk memancarkan **partikel hati neon pink melayang**! |
| 8 | **Pinch Lens (1 Tangan)** | 🤏 | Cubit jempol & telunjuk 1 tangan untuk membuat portal lingkaran mengambang yang mengikuti posisi jari. |
