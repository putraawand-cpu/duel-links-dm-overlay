# CHECKLIST — Memento Duel Links Overlay v1.9.1

Paket: `DuelLinks-Memento-Overlay-v1.9.1.zip` (patch, 6 file — hanya
file yang berubah + PERBAIKAN-v1.9.1.txt)
Isi: main.py, combos_memento.json, test_bisa_jalan.py (baru),
README.md, CHECKLIST.md, PERBAIKAN-v1.9.1.txt
(Paket penuh v1.9 tetap dipakai sebagai dasar — timpa dengan patch ini.)

Yang baru vs v1.9: panel **"Bisa Jalan"** menggantikan Top 2 lama —
begitu 1 kartu ditandai, overlay langsung menunjukkan combo yang BISA
JALAN (urut endboard paling maksimal, teratas badge ★ PALING MAKSIMAL
+ auto-terbuka), KURANG 1 KARTU (disebut kartunya), dan TIDAK BISA
(terlipat). Syarat tiap combo (`butuh` di combos_memento.json)
diturunkan dari starting hand simulator dan diverifikasi sim
(`test_bisa_jalan.py`): tiap `butuh` persis LOLOS, tiap `butuh` minus
1 kartu gagal. Koreksi jujur: OTK butuh 3 kartu (Droplet + Angwitch +
Dark Blade — Droplet butuh biaya buang), Dugares butuh 4 kartu. Panel
gangguan v1.9, GY otomatis, Skill, dan Recovery tidak berubah. Combo
141 langkah utuh, sim lama tetap 8/8 LOLOS.

## 1. Persiapan (sekali saja, di PC Windows)

- [ ] Backup dulu folder Duel Links / file penting bila ada (kebiasaan aman).
- [ ] Install Python 3.10+ dari python.org — centang "Add python to PATH".
- [ ] Cek Python: buka Command Prompt, ketik `python --version`.
- [ ] Extract ZIP ini ke satu folder, mis. `C:\Games\MementoOverlay\`
      (semua file harus tetap satu folder, termasuk `card_templates/`).

## 2. Install dependency (sekali saja)

- [ ] Di folder hasil extract, jalankan:
      `pip install -r requirements.txt`
      (baru di v1.1: opencv-python, mss, numpy, Pillow)
- [ ] Cek: `python -c "import PySide6, cv2, mss; print('ok')"`
      harus menampilkan `ok` tanpa error.
- [ ] (Opsional) Uji baca tangan tanpa game:
      `python test_hand_reader.py` — harus `TOTAL: LOLOS`
      (gambar sintetis: 5/5 + 5/5 + 4/4 + 4/4 + 4/4 kartu baru v1.4,
      waktu ±1 detik per baca).

## 3. Jalankan overlay

- [ ] Double-click `run_overlay.bat`
      (alternatif: `python main.py` dari Command Prompt).
- [ ] Overlay muncul: jendela 420x720, judul "Memento - Duel Links Overlay".
- [ ] Panel **"Pilih Kartu (gambar)"** ada di atas daftar combo:
      tombol bergambar kartu kecil (48px) + nama di bawahnya.

## 4. Atur Duel Links (Steam)

- [ ] Buka Yu-Gi-Oh! Duel Links di Steam.
- [ ] Settings > **Windowed** (bukan Fullscreen eksklusif).
- [ ] Atur ukuran jendela game supaya ada ruang di kanan untuk overlay.
- [ ] Drag overlay ke pojok kanan, resize bila perlu (minimum 320x480).

## 5. Tes cepat (5 menit, tanpa duel)

- [ ] Search `Angwitch` — daftar combo tersaring ke combo Angwitch.
- [ ] Klik combo "Angwitch 1 Kartu" — detail + langkah 1 tampil BESAR.
- [ ] Klik **Berikutnya** 2x — progress jadi "Langkah 3/20".
- [ ] Langkah aktif menampilkan **strip gambar kartu + badge aksi**:
      mis. langkah 1 Angwitch = Angwitch (SUMMON hijau) +
      Tatsunootoshigo (CARI biru) — kebaca sekilas tanpa baca paragraf.
- [ ] Klik **chip nomor 5** di bawah detail — lompat ke langkah 5,
      chip aktif highlight oranye.
- [ ] Area detail combo terasa lebih lega (Quick-Pick + daftar combo
      lebih pendek dari sebelumnya).
- [ ] Klik **Reset ke Langkah 1** — kembali ke langkah 1.
- [ ] Klik **"Pilih Kartu (gambar)"** — panel tombol bergambar kartu
      muncul. Tap **gambar Angwitch** — panel **"Bisa Jalan"** langsung
      menampilkan Angwitch 1 Kartu dengan badge **★ PALING MAKSIMAL**
      di baris teratas, dan combo itu terbuka otomatis. Tap gambarnya
      lagi (lepas) — panel kembali ke petunjuk "Tandai kartumu".
- [ ] Sakelar **"Tandai: Tangan / GY"** — pilih GY, tap gambar
      Ghattic → masuk GY (highlight ungu). Pilih Tangan lagi, tap
      Ghattic → pindah ke tangan (highlight oranye).
- [ ] Tab **Decklist** — decklist tampil, tombol **Salin Decklist** bekerja.
- [ ] Tab **Kartu** — glosarium kartu tampil.
- [ ] Slider opacity digeser — jendela jadi lebih transparan.
- [ ] Tekan **F8** (saat overlay fokus) — overlay sembunyi/muncul.
- [ ] Tekan **Esc** — overlay sembunyi ke tray; klik kanan ikon tray >
      Tampilkan — overlay muncul lagi.
- [ ] Tutup overlay lewat tray > **Keluar**. Buka lagi — posisi jendela
      dan combo terakhir pulih dari `overlay_settings.json`.

## 6. Tes di duel sungguhan (pemilih gambar + GY)

- [ ] Main 1 duel Casual dengan overlay di samping.
- [ ] Di giliranmu, tandai kartu tanganmu lewat pemilih gambar
      (tap gambar kartunya).
- [ ] Periksa panel **Bisa Jalan**: combo yang BISA JALAN tampil
      diurutkan dari endboard paling maksimal; yang KURANG 1 KARTU
      menyebut kartunya; yang TIDAK BISA terlipat. Masuk akal dengan
      tanganmu?
- [ ] Ikuti combo Angwitch — di langkah 2, GY menampilkan
      Tatsu + Goblin + Mace + Shleepy (otomatis, tanpa ditandai).
- [ ] Coba **"Buang pakai Skill"** 1x — kartu pindah ke GY, counter
      jadi "Skill: 1/2". Tekan **"Duel baru"** — counter kembali 0/2.
- [ ] Buka combo Recovery — hitungan nama di GY + daftar play
      (BISA / BELUM BISA / CEK SYARAT) tampil sesuai tangan + GY-mu.
- [ ] Ikuti 1 combo dari overlay sampai selesai. Perhatikan timer:
      Memento melawan jam (pool ±180 detik + 20 detik/turn).

## 7. (Opsional) Build .exe

- [ ] `pip install pyinstaller`
- [ ] `pyinstaller --onefile --windowed --name MementoOverlay main.py`
- [ ] Hasil di `dist\MementoOverlay.exe` — pindahkan ke folder overlay
      (satu folder dengan `combos_memento.json`, `decklist_memento.txt`,
      `combo_states.json`, dan folder `card_templates/`).
- [ ] Tes .exe: double-click, ulangi Tes cepat langkah 5.

## 8. Kalau ada yang salah

- [ ] Overlay tidak muncul / langsung tutup: jalankan `python main.py`
      dari Command Prompt dan baca pesan error-nya.
- [ ] Error soal `combos_memento.json` / `combo_states.json`: cek dengan
      `python -m json.tool combos_memento.json`
- [ ] Overlay ketutup game: pastikan game mode **Windowed**, bukan
      Fullscreen eksklusif.
- [ ] Tembus Klik nyangkut aktif: klik kanan ikon tray, hapus centang
      "Tembus Klik".
- [ ] F8 tidak bereaksi: klik dulu overlay supaya fokus, atau pakai tray.

## Rollback

Kalau v1.9.1 bermasalah, kembali ke v1.9:
`DuelLinks-Memento-Overlay-v1.9.zip` (md5 9960e76ba9b31e650e37aeb74ce3bc1f).
Hapus folder v1.9.1 dan extract ulang — tidak ada file game atau
sistem yang diubah program ini.

## Tambahan v1.2 (kalibrasi 1024x768)
- [ ] Tekan F9 di screenshot duel yang sama → harus terbaca 4/4:
      Bone Party, Fusion, Forbidden Droplet, Combined Creation (0,2-0,7 detik)
- [x] Konfirmasi kartu ke-4: user mengonfirmasi 2026-12-02, memang
      Combined Creation — ternyata dia monster efek Main Deck, bukan
      Extra Deck. Sudah diperbaiki di v1.3.
- [ ] Coba F9 di turn berikutnya / tangan 5-6 kartu (fan-out lebih lebar)
      → laporkan kalau ada yang tidak terbaca / salah baca.

## Tambahan v1.3 (deck asli user — cara update dari v1.2)
- [ ] Timpa file yang berubah: `decklist_memento.txt`,
      `combos_memento.json`, `hand_config.json`, `main.py`,
      `hand_reader.py`, `test_hand_reader.py`, `README.md`,
      `CHECKLIST.md` — plus 2 file baru di `card_templates/`:
      `Droll_Lock_Bird.png`, `Mementotlan_Cranium_Burst.png`,
      dan `card_templates/descriptors.pkl` yang baru.
      (Paling gampang: extract ulang ZIP v1.3 ke folder baru.)
- [ ] Tab **Decklist** — sekarang menampilkan deck asli user
      ("DECK ASLI USER — 2026-12-02"), Main 30 + Extra 9.
- [ ] Tab **Combo** — ada 7 combo, termasuk yang baru:
      "Goblin + Mace → Ensemblue Robin" (6 langkah).
- [ ] Tab **Kartu** — glosarium baru: Droll & Lock Bird dan
      Lyrilusc - Ensemblue Robin ada; Fracture Dance hilang;
      Horned Dragon & Combined Creation tertulis sebagai Main Deck.
- [ ] (Opsional) Uji 2 template baru tanpa game:
      `python test_hand_reader.py` — kasus "baru-v13" harus 4/4:
      Droll & Lock Bird, Mementotlan Cranium Burst, Angwitch, Fusion.
- [ ] Tekan F9 di duel sungguhan — tangan yang berisi Droll / Cranium
      Burst harus ikut terbaca; laporkan kalau ada yang salah baca.

## Tambahan v1.4 (deck Mizar — cara update dari v1.3)
- [ ] Timpa file yang berubah: `decklist_memento.txt`,
      `combos_memento.json`, `hand_config.json`, `main.py`,
      `hand_reader.py`, `test_hand_reader.py`, `README.md`,
      `CHECKLIST.md` — plus 3 file baru di `card_templates/`:
      `Cosmic_Cyclone.png`, `Chain_Close.png`, `Santa_Claws.png`,
      dan `card_templates/descriptors.pkl` yang baru.
      (Paling gampang: extract ulang ZIP v1.4 ke folder baru.)
- [ ] Tab **Decklist** — sekarang menampilkan deck Mizar
      ("DECK MIZAR — Meta Weekly #451"), Main 30 + Extra 9.
- [ ] Tab **Combo** — ada 8 combo, termasuk yang baru:
      "Dugares → Ensemblue Robin" (Sulit, 17 langkah).
      Perhatikan label di notes-nya: line ini DERIVED dari teks kartu,
      belum ada video YouTube yang menunjukkan persis line ini —
      uji di game sebelum diandalkan.
- [ ] Tab **Kartu** — glosarium baru: Dugares, Santa Claws,
      Cosmic Cyclone, Chain Close ada; Droll & Lock Bird,
      Lightning Storm, Underworld Goddess hilang.
- [ ] (Opsional) Uji 3 template baru tanpa game:
      `python test_hand_reader.py` — kasus "baru-v14" harus 4/4:
      Cosmic Cyclone, Chain Close, Santa Claws, Angwitch.
- [ ] Tekan F9 di duel sungguhan — tangan yang berisi Cosmic Cyclone /
      Chain Close / Santa Claws harus terbaca; laporkan kalau ada
      yang tidak terbaca / salah baca.
- [ ] Coba line Dugares → Robin di duel (starter Angwitch + Dark Blade
      + Fusion + Bone Party) — laporkan kalau ada langkah yang tidak
      jalan seperti tertulis, supaya line-nya dikoreksi.

## Tambahan v1.4.2 (panduan recovery — cara update dari v1.4)
- [ ] Timpa file yang berubah saja: `combos_memento.json`, `README.md`,
      `CHECKLIST.md`.
      (Paling gampang: extract ulang ZIP v1.4.2 ke folder baru.)
- [ ] Tab **Combo** — ada 9 combo, termasuk yang baru:
      "Kalau Combo Diganggu — Recovery" (Menengah, 8 langkah).
- [ ] Cek search `Recovery` — daftar tersaring ke combo itu.
- [ ] Klik combo recovery — 8 langkah tampil (Angwitch di-negate,
      Tatsunootoshigo gagal, Bystial banish GY, Fusion di-negate,
      toolbox, board breaker, end board minimal).
- [ ] Deck, template, kalibrasi tangan, dan palet Senja tidak berubah —
      tidak perlu tes ulang F9 / Baca Tangan.

## Tambahan v1.4.3 (koreksi efek kartu — cara update dari v1.4.2)
- [ ] Timpa file yang berubah saja: `combos_memento.json`, `main.py`,
      `README.md`, `CHECKLIST.md`.
      (Paling gampang: extract ulang ZIP v1.4.3 ke folder baru.)
- [ ] Tab **Combo** — ada 9 combo; cek combo Robin langkah 2 (sekarang
      "Dapatkan monster Level 1 ke-2 lewat efek lain") dan combo
      recovery langkah 4 (daftar Bystial sekarang termasuk Angwitch
      dan Ghattic) + langkah 6 (toolbox tanpa klaim Fusion Summon
      Horned Dragon).
- [ ] Tab **Kartu** — glosarium Horned Dragon, Chain Close, Akihiron,
      dan Dugares sudah diperbaiki.
- [ ] Deck, template, kalibrasi tangan, dan palet Senja tidak berubah —
      tidak perlu tes ulang F9 / Baca Tangan.

## Tambahan v1.5 (langkah combo divisualkan dengan kartu — cara update dari v1.4.3)
- [ ] Timpa file yang berubah saja: `combos_memento.json`, `main.py`,
      `README.md`, `CHECKLIST.md`.
      (Paling gampang: extract ulang ZIP v1.5 ke folder baru.)
- [ ] Tab **Combo** — pilih combo apa saja: tiap langkah menampilkan
      strip gambar kartu + badge aksi berwarna (BUANG merah, SUMMON
      hijau, HANCURKAN oranye, CARI biru, KIRIM kuning, AKTIFKAN ungu,
      SET abu-abu, REVIVE teal, BANISH pink, DRAW biru muda).
- [ ] Chip bernomor di bawah detail bisa diklik untuk lompat langkah;
      chip langkah aktif highlight oranye.
- [ ] Combo Dugares → Robin langkah 13/15: Dugares dan Robin tampil
      sebagai chip teks (nama + badge), karena belum ada file gambar
      template-nya — overlay tidak crash, tetap kebaca.
- [ ] Deck, template, kalibrasi tangan, dan palet Senja tidak berubah —
      tidak perlu tes ulang F9 / Baca Tangan.

## Tambahan v1.6 (mode auto Baca Tangan — cara update dari v1.5)
- [ ] Timpa file yang berubah saja: `hand_reader.py`,
      `hand_config.json`, `main.py`, `test_hand_reader.py`,
      `README.md`, `CHECKLIST.md`.
      (Paling gampang: extract ulang ZIP v1.6 ke folder baru.)
- [ ] Tekan F9 di duel sungguhan — tangan terbaca 4/4 seperti biasa,
      status tanpa label "(area lebar)" (retry tidak terpakai).
- [ ] Geser / kecilkan jendela game sedikit (atau tunggu tangan 5-6
      kartu yang melebar), tekan F9 — kalau kotak kalibrasi hanya
      menemukan < 2 kartu, status menampilkan "(area lebar)" dan
      kartu tetap terbaca.
- [ ] Buka Kalibrasi — checkbox "Mode auto" ada dan default centang.
      Matikan + Simpan, tekan F9 — perilaku kembali ke v1.5.
- [ ] Deck, combo, template, strip kartu v1.5, dan palet Senja tidak
      berubah.

## Tambahan v1.7 (line combo ditulis ulang & terverifikasi simulasi — cara update dari v1.6)
- [ ] Timpa file yang berubah saja: `combos_memento.json`,
      `decklist_memento.txt`, `simulator.py` (baru),
      `SIMULASI-v1.7.txt` (baru), `README.md`, `CHECKLIST.md`.
      (Paling gampang: extract ulang ZIP v1.7 ke folder baru.)
- [ ] Tab **Combo** — pilih "Angwitch 1 Kartu": 20 langkah + 20 chip
      bernomor; langkah 2 = Tatsu hancurkan dirinya sendiri, kirim
      Goblin+Mace+Shleepy; langkah 10 = Twin hancurkan dirinya sendiri.
- [ ] Pilih "Dark Blade 1 Kartu" (22 langkah) dan "Goblin 1 Kartu"
      (19 langkah) — endboard: King + S:P + Combined Creation +
      Mementomictlan + set Bone Party/Fusion/Trap (Goblin tanpa King).
- [ ] Tab **Decklist** — baris atas menampilkan
      "Skill: Precious Cards of the Dark".
- [ ] Jalankan `python simulator.py` — ringkasan: 8 LOLOS, 0 ILEGAL,
      1 VAGUE (Recovery, by design). Baca `SIMULASI-v1.7.txt` untuk
      detail tiap langkah.
- [ ] Main 1 duel: pakai Skill Precious Cards of the Dark di awal
      Main Phase (draw 2, going second draw 3) buat cari starter,
      lalu ikuti line Angwitch sampai selesai — endboard harus sama
      dengan yang tertulis. Kalau ada langkah yang tidak bisa
      dilakukan di game, catat nomor langkahnya.
- [ ] Strip kartu v1.5 dan palet Senja tidak berubah.

## Tambahan v1.8 (baca tangan dihapus, pemilih kartu bergambar + GY otomatis — cara update dari v1.7)
- [ ] Timpa file yang berubah saja: `main.py`, `requirements.txt`,
      `combos_memento.json` (hanya notes Recovery), `README.md`,
      `CHECKLIST.md`; file baru: `combo_states.json`,
      `test_recovery.py`; file yang DIHAPUS: `hand_reader.py`,
      `hand_config.json`, `test_hand_reader.py`,
      `card_templates/descriptors.pkl`.
      (Paling gampang: extract ulang ZIP v1.8 ke folder baru.)
- [ ] Tab **Combo** — panel pemilih menampilkan 29 tombol bergambar
      kartu kecil (48px). Tap gambar Angwitch → Top 2 saran muncul.
- [ ] Sakelar "Tandai: Tangan / GY" — tandai Ghattic sebagai GY
      (highlight ungu), tandai lagi sebagai tangan (oranye).
- [ ] Pilih combo Angwitch, lompat ke langkah 2 — GY menampilkan
      Tatsu + Goblin + Mace + Shleepy (otomatis dari combo_states).
- [ ] Dropdown tangan + **"Buang pakai Skill"** — buang 1 kartu,
      counter jadi "Skill: 1/2"; **"Duel baru"** reset ke 0/2.
- [ ] Buka combo Recovery — hitungan nama di GY (mis. 5/5 buat
      Combined Creation) + daftar play BISA / BELUM BISA / CEK SYARAT
      tampil sesuai tangan + GY.
- [ ] Jalankan `python simulator.py` — ringkasan tetap 8 LOLOS,
      0 ILEGAL, 1 VAGUE (Recovery, by design).
- [ ] Jalankan `python test_recovery.py` — TOTAL LOLOS (10 kasus).
- [ ] requirements.txt kini hanya PySide6 — tidak perlu install
      opencv/mss/numpy/Pillow lagi.


## Tambahan v1.9 (panel gangguan per langkah — cara update dari v1.8)
- [ ] Timpa file yang berubah saja: `main.py`, `README.md`,
      `CHECKLIST.md`; file baru: `disruptions.json`,
      `sim_disruptions.py`, `SIMULASI-GANGGUAN-v1.9.txt`.
      (Paling gampang: extract ulang ZIP v1.9 ke folder baru.)
- [ ] Tab **Combo** — pilih "Angwitch 1 Kartu", langkah 1: panel
      **"Kalau diganggu di sini (4)"** muncul di bawah penjelasan
      langkah (tombol Effect Veiler / Ghost Ogre / Droll / Book of
      Moon). Klik tombol **Ghost Ogre** — responsnya tampil (judul
      + langkah + end board). Klik tombol **Effect Veiler** lagi —
      respons ganti ke Veiler.
- [ ] Di langkah yang sama, klik header panel — panel terlipat
      (hanya header yang kelihatan). Klik lagi — terbuka.
- [ ] Pilih "Angwitch 1 Kartu", lompat ke langkah 5 (chip nomor 5):
      panel TIDAK muncul (langkah ini tidak punya data gangguan).
      Lompat ke langkah 2 — panel muncul lagi.
- [ ] Cek choke point lain: combo Dark Blade langkah 2 (Veiler /
      Ghost Ogre / Bystial), combo Goblin langkah 1 (Veiler /
      Ghost Ogre / Bystial), combo OTK langkah 1 (Veiler /
      Bystial), combo Dugares langkah 12 (Bystial Baldrake),
      combo Robin langkah 12 (Effect Veiler) — panel muncul di
      semuanya, respons tampil lengkap dengan end board.
- [ ] Navigasi tetap jalan: chip bernomor, Sebelumnya/Berikutnya,
      dan Reset ke Langkah 1 bekerja seperti biasa; panel ikut
      ganti mengikuti langkah aktif.
- [ ] Pemilih gambar, GY otomatis, Skill (Buang pakai Skill,
      counter 0/2), dan Recovery tetap jalan seperti v1.8.
- [ ] Jalankan `python simulator.py` — ringkasan tetap 8 LOLOS,
      0 ILEGAL, 1 VAGUE (Recovery, by design).
- [ ] Jalankan `python sim_disruptions.py` — ringkasan: 69 LOLOS,
      0 ILEGAL, 8 DIBUANG. Baca `SIMULASI-GANGGUAN-v1.9.txt`
      untuk detail per entri + alasan tiap draf yang dibuang.
- [ ] Jalankan `python test_recovery.py` — TOTAL LOLOS (10 kasus).
- [ ] Main 1 duel: kalau combo kena ganggu di langkah yang ada
      panelnya, ikuti responsnya — laporkan kalau ada respons yang
      tidak jalan di game (catat combo + langkah + kartu
      gangguannya), supaya dikoreksi di versi berikut.
- [ ] Deck, template, strip kartu v1.5, dan palet Senja tidak berubah.

## Tambahan v1.9.1 (panel "Bisa Jalan" — cara update dari v1.9)
- [ ] Timpa file yang berubah saja: `main.py`,
      `combos_memento.json`, `README.md`, `CHECKLIST.md`; file baru:
      `test_bisa_jalan.py`. (Patch ZIP berisi file-file ini +
      `PERBAIKAN-v1.9.1.txt`.)
- [ ] Buka overlay (belum ada kartu ditandai) — panel menampilkan
      petunjuk "Tandai kartumu di atas untuk melihat combo yang
      bisa jalan."
- [ ] Tap gambar Angwitch — panel BISA JALAN menampilkan Angwitch
      1 Kartu (badge ★ PALING MAKSIMAL, ringkasan endboard
      "King + S:P + CC + Mementomictlan + 3 set") dan combo itu
      terbuka otomatis.
- [ ] Tap gambar Droplet juga — OTK muncul di seksi KURANG 1 KARTU
      ("kurang: Mementotlan Dark Blade"). Tap gambar Dark Blade —
      OTK pindah ke BISA JALAN.
- [ ] Tandai Angwitch + Dark Blade + Fusion — Dugares muncul di
      KURANG 1 KARTU ("kurang: Mementotlan Bone Party"). Tap
      barisnya — combo Dugares terbuka.
- [ ] Klik toggle "Tidak bisa (n)" — daftar combo yang tidak bisa
      terbuka, lengkap dengan kartu-kartu yang kurang. Klik lagi —
      terlipat.
- [ ] Tandai Bone Party + Fusion saja — tidak ada combo BISA JALAN;
      status memberitahu tangan ini tidak bisa full combo.
- [ ] Jalankan `python test_bisa_jalan.py` — TOTAL LOLOS
      (verifikasi `butuh` dengan simulator + unit test evaluator).
- [ ] Panel gangguan v1.9 (Angwitch langkah 1), GY otomatis
      (langkah 2), dan Recovery tetap jalan seperti v1.9.
