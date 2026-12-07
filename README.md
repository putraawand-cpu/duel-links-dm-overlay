# Memento — Duel Links Overlay v1.9.1

Overlay combo guide Yu-Gi-Oh! Duel Links (Steam) untuk deck **Memento**.
Jendela kecil yang selalu di atas game, jadi tidak perlu Alt-Tab saat main.

Bahasa UI: Indonesia.

**Baru di v1.9 — Panduan Diganggu per Langkah:** tiap langkah combo yang
punya titik rawan gangguan kini menampilkan panel **"Kalau diganggu di
sini"** — kartu gangguan lawan (Veiler, Droll, Bystial, Nibiru, Ghost
Ogre/Belle, D.D. Crow, Book of Moon, Droplet, ...), apa yang terjadi,
dan respons legalnya langkah demi langkah beserta end board hasil
respons. Semua respons sudah dibuktikan dulu di simulator
(`sim_disruptions.py`, laporan `SIMULASI-GANGGUAN-v1.9.txt`): **69
respons LOLOS, 0 ilegal, 8 draf dibuang** karena tidak legal / tidak
bisa dibuktikan. Panel hanya muncul di langkah yang punya data gangguan
(69 respons di 46 langkah choke point di 7 combo) — langkah lain tetap
bersih seperti v1.8.

**Baru di v1.9.1 — Panel "Bisa Jalan" dari tanganmu:** begitu kamu
menandai kartu di tangan lewat pemilih gambar, overlay langsung
menunjukkan combo mana yang **BISA JALAN** (diurutkan dari endboard
paling maksimal — dihitung dari state akhir simulator: monster di
field + Field Spell + set Spell/Trap), mana yang **KURANG 1 KARTU**
(disebut kartunya), dan mana yang **TIDAK BISA** (terlipat). Baris
teratas diberi badge **★ PALING MAKSIMAL** dan combo itu langsung
terbuka otomatis. Syarat tiap combo (`butuh` di `combos_memento.json`)
diturunkan dari starting hand simulator — bukan tebakan dari teks
`starter` (Top 2 lama yang cocok-cocokkan teks sudah dihapus). Dua
koreksi jujur dari verifikasi sim: OTK butuh 3 kartu (Droplet +
Angwitch + Dark Blade, karena Droplet butuh buang 1 kartu sebagai
biaya), dan Dugares butuh 4 kartu — jadi tangan {Angwitch, Droplet}
itu OTK-nya KURANG 1 (Dark Blade), bukan BISA.

**Baru di v1.8 — pemilih kartu bergambar + GY live + Skill:** Baca Tangan
(screenshot, F9) **dihapus** — dinilai tidak berguna. Gantinya: panel
pemilih kartu bergambar kecil (thumbnail ~48px) buat menandai kartu yang
masih di tangan dan yang sudah di GY; GY juga otomatis mengikuti langkah
combo yang sedang diikuti (state per langkah dari `combo_states.json`,
hasil simulator) plus kartu yang dibuang pakai Skill Precious Cards of
the Dark (maks 2x/Duel); panduan Recovery menghitung live dari GY
gabungan itu. Timer PvP Duel Links itu pool bersama (mulai ±180 detik,
+20 detik di awal tiap turn, bukan reset penuh), dan Memento sudah
dikenal melawan jam — menandai kartu pakai gambar jauh lebih cepat
daripada ketik/cari.

## Isi paket

| File | Fungsi |
|---|---|
| `main.py` | Program overlay (PySide6) |
| `card_templates/` | 29 gambar kartu (DLM imgserv, 420px, WebP → PNG) — dipakai strip langkah + pemilih gambar |
| `combos_memento.json` | Semua data combo — 9 combo Memento (edit di sini). Sejak v1.9.1 tiap combo punya `butuh` (kartu wajib di tangan, dari starting hand simulator) + `skor_endboard` (piece endboard dari state akhir sim) |
| `test_bisa_jalan.py` | Unit test panel "Bisa Jalan" + verifikasi `butuh` dengan simulator |
| `combo_states.json` | State hand/field/GY per langkah tiap combo (hasil `simulator.py`) — sumber GY otomatis |
| `simulator.py` | Simulator line combo (bukti legalitas tiap langkah) |
| `sim_disruptions.py` | Simulator respons gangguan (subclass simulator, HOPT ketat resmi) |
| `disruptions.json` | Data gangguan per langkah — 69 respons terverifikasi di 46 langkah, 7 combo |
| `SIMULASI-GANGGUAN-v1.9.txt` | Laporan hasil simulasi gangguan v1.9 (69 LOLOS, 0 ilegal, 8 dibuang) |
| `SIMULASI-v1.7.txt` | Laporan hasil simulasi v1.7 (8/8 LOLOS, 0 ilegal) |
| `test_recovery.py` | Unit test hitungan Recovery live |
| `test_bisa_jalan.py` | Unit test panel "Bisa Jalan" + verifikasi `butuh` dengan simulator |
| `decklist_memento.txt` | **Deck Mizar — Meta Weekly #451 (1st Place)** Main 30 + Extra 9 |
| `requirements.txt` | PySide6 saja |
| `run_overlay.bat` | Jalankan overlay di Windows (double-click) |
| `README.md` | File ini |
| `CHECKLIST.md` | Checklist pemasangan + build .exe |
| `overlay_settings.json` | Dibuat otomatis saat pertama jalan (posisi, opacity, combo + langkah terakhir, Skill terpakai) |

## Cara pakai (Steam, mode Windowed)

1. Buka **Yu-Gi-Oh! Duel Links** di Steam.
2. Di dalam game: **Settings > Windowed** (bukan Fullscreen).
   Mode windowed adalah yang didukung v1 — lihat "Keterbatasan" di bawah.
3. Install sekali saja (di PC Windows):
   - Install Python 3.10+ dari python.org (centang "Add python to PATH").
   - Di folder ini, jalankan: `pip install -r requirements.txt`
4. Jalankan overlay: double-click **`run_overlay.bat`**
   (atau `python main.py` dari terminal).
5. Drag overlay ke pojok kanan layar, di samping jendela Duel Links.
   Atur ukurannya dengan menarik tepi jendela (minimum 320x480).
6. Main seperti biasa. Saat butuh combo, klik overlay, pilih combo,
   lalu ikuti langkahnya dengan tombol **Sebelumnya / Berikutnya**.

## Baru di v1.9 — Panduan Diganggu per Langkah

Di duel sungguhan combo jarang jalan mulus: lawan negate starter,
banish kartu penting dari GY pakai Bystial, atau Nibiru board-mu di
tengah line. Sejak v1.9, overlay memberi tahu di tiap langkah rawan
apa yang bisa terjadi dan apa yang harus dilakukan — tanpa perlu buka
panduan Recovery yang terpisah.

**Panel "Kalau diganggu di sini":** muncul di area detail langkah,
tepat di bawah penjelasan langkah, HANYA di langkah yang punya data
gangguan (46 langkah di 7 combo, 69 respons). Panel bisa dilipat (tombol header
"Kalau diganggu di sini (N)") supaya detail tidak makin sempit.
Isinya per gangguan:

- **Tombol kecil per kartu gangguan** — kalau satu langkah punya >1
  gangguan, tap tombolnya untuk ganti respons (mis. langkah 1 Angwitch:
  Effect Veiler, Ghost Ogre, Book of Moon).
- **Apa yang terjadi** — efek gangguan itu terhadap langkahmu.
- **Respons langkah demi langkah** — judul respons + langkah ringkas
  (dengan strip thumbnail kartu kecil) + **end board** hasil respons
  + catatan kalau ada.
- **Kartu gangguan yang dicakup:** Effect Veiler, Infinite
  Impermanence, Droll & Lock Bird, Bystial Magnamhut / Druiswurm /
  Saronir / Baldrake, Nibiru the Primal Being, Ghost Ogre & Snow
  Rabbit, Ghost Belle & Haunted Mansion, Ghost Mourner & Moonlit
  Chill, D.D. Crow, Forbidden Droplet, Book of Moon, Cosmic Cyclone.
  (Ash Blossom, Called by the Grave, dan Solemn Judgment TIDAK ADA
  di Duel Links — sengaja tidak dimasukkan.)

**Semua respons terverifikasi simulator, bukan tebakan.** Tiap respons
dijalankan ulang kartu per kartu dari state persis saat gangguan
terjadi (tangan, field, GY, banished) oleh `sim_disruptions.py` —
subclass simulator v1.7 yang lebih ketat mengikuti teks resmi:
HOPT Ghattic dan Akihiron (masing-masing efek 1x/turn), Droll
memblokir add dari Deck, Bystial hanya bisa banish monster LIGHT/DARK,
Nibiru tribute (bukan hancur), dan Flip Summon tidak bisa di turn yang
sama monster itu di-summon/set. Hasil: **69 respons LOLOS, 0 ilegal**;
**8 draf dibuang** karena tidak legal atau tidak bisa dibuktikan
(daftar lengkap + alasan di `SIMULASI-GANGGUAN-v1.9.txt`). Sim line
lama tetap **8 LOLOS / 0 ILEGAL / 1 VAGUE**.

**8 draf yang dibuang (dari 77 draf awal):** idx 5 Angwitch langkah 2
Ghost Ogre — premis salah, efek Tatsu pakai "and" jadi kiriman tetap
jalan; idx 10 Angwitch langkah 4 Ghost Ogre — Mace satu-satunya monster
di field, dihancurkan Ogre jadi search Fusion gagal; idx 16 Angwitch
langkah 9 Bystial Baldrake — Twin terbanish sebelum add + HOPT search
Angwitch sudah terpakai, S:P mustahil; idx 63 Dugares langkah 1 Effect
Veiler — HOPT search Angwitch terpakai, Angwitch #2 tidak bisa search
Tatsu #2; idx 71 Robin langkah 2 Effect Veiler — Normal Summon sudah
dipakai Goblin, NS Mace ilegal; idx 72 Robin langkah 3 Bystial
Magnamhut — NS Angwitch ilegal + HOPT Goblin terblokir + kiriman Tatsu
menaruh Goblin di GY; idx 73 Robin langkah 5 Effect Veiler — respons
mengasumsikan state yang tidak ada (Shleepy di field, Akihiron di GY);
idx 75 Robin langkah 10 Bystial Baldrake — NS Angwitch ilegal, Horned
tidak bisa dicari, S:P gagal.

**Yang penting diingat:**

- Respons di panel ini adalah **rute darurat**, bukan line utama —
  end board-nya sering lebih kecil dari end board combo penuh (mis.
  King saja tanpa Combined Creation). Itu normal: tujuannya selamatkan
  duel, bukan paksakan board penuh sampai timer habis.
- Kalau gangguan yang kamu alami **tidak ada** di panel langkah itu,
  artinya responsnya belum terverifikasi — pakai panduan Recovery
  (combo ke-9) sebagai pegangan umum, jangan paksa line yang belum
  terbukti.
- Beberapa respons mengandalkan kartu yang masih harus ada di Deck/GY
  saat itu (mis. Bone Party ke-2, Fusion ke-2) — kalau kartunya sudah
  terpakai di duelmu, respons itu tidak jalan; sesuaikan dengan
  keadaanmu.
- **Nibiru:** responsnya memanfaatkan Token Lv11 lawan — hancurkan
  Token itu dengan efek GY Fusion supaya Mementomictlan trigger dan
  SS monster Level <11 dari tangan/GY. Token yang hancur tidak masuk
  GY (langsung hilang).
- **Ghost Ogre vs efek "destroy X, and if you do, Y":** kalau Ogre
  menghancurkan monster yang mengaktifkan efek tapi masih ada monster
  Memento lain di field, efek tetap bisa hancurkan yang lain dan
  lanjut — panel sudah memperhitungkan ini per langkah.
- Combo, strip kartu, pemilih gambar, GY otomatis, Skill, dan
  Recovery **tidak berubah** dari v1.8.
- Rollback ke v1.8 kalau tidak suka.

## Baru di v1.8 — Baca Tangan dihapus, pemilih kartu bergambar + GY live

**Baca Tangan dihapus total** (tombol F9, dialog Kalibrasi, `hand_reader.py`,
`hand_config.json`, `test_hand_reader.py`, cache `descriptors.pkl`, dan
dependency opencv/mss/numpy/Pillow). Alasannya: dinilai tidak berguna —
hasil baca screenshot tidak cukup bisa diandalkan di duel sungguhan.
Overlay kembali ke input manual, tapi dibuat secepat mungkin:

**Pemilih kartu bergambar (Quick-Pick):** di tab Combo, di atas daftar
combo, ada panel 29 kartu deck Mizar sebagai tombol bergambar kecil
(thumbnail ~48px lebar + nama pendek di bawahnya, tooltip nama lengkap).
Tap 1x = tandai kartu itu; tap lagi = lepas. Setelah 1 kartu ditandai,
panel **"Bisa Jalan"** langsung menunjukkan combo mana yang bisa jalan
dari tanganmu — diurutkan dari endboard paling maksimal, baris teratas
berbadge **★ PALING MAKSIMAL** dan combo itu langsung terbuka otomatis
(Langkah 1 tampil besar). Di bawahnya ada seksi **"Kurang 1 Kartu"**
(combo yang tinggal kurang 1 syarat, disebut kartunya) dan **"Tidak
bisa"** (terlipat, klik untuk membuka — disebut kartu-kartu yang
kurang). Tap baris mana pun untuk membuka combo itu.
Ikuti langkah dengan tombol **Sebelumnya / Berikutnya**. Tiap langkah
menampilkan strip kartu (thumbnail + badge aksi, sejak v1.5), jadi kamu
langsung lihat kartu apa yang harus di-summon / dibuang / dihancurkan
tanpa baca paragraf panjang. Judul + penjelasan langkah tetap ada di
bawah strip sebagai caption pendukung. Di bawahnya ada chip bernomor —
tap nomor untuk lompat ke langkah itu.

**Dua state — Tangan / GY:** di atas panel pemilih ada sakelar
"Tandai: Tangan / GY". Tap kartu menandai sesuai mode aktif. Tangan =
highlight oranye, GY = highlight ungu. Satu kartu tidak bisa di dua
tempat sekaligus (pindah mode = pindah state). Baris status menampilkan
kedua hitungan, mis. `Tangan: Angwitch • Droplet (2) | GY: Goblin •
Mace • Ghattic (3 nama)`.

**GY otomatis dari langkah combo:** saat kamu mengikuti sebuah combo
langkah demi langkah, GY dihitung dari state permainan setelah langkah
itu (data di `combo_states.json`, diekspor dari `simulator.py` — sim
yang sama yang membuktikan line v1.7 legal). Label state di area detail
menampilkan tangan + GY saat ini di tiap langkah. Kalau file
`combo_states.json` tidak ada, overlay fallback ke tanda manual saja
(tidak crash). Tanda manual tetap ada buat kartu yang masuk GY di luar
line combo (mis. efek lawan / disruption).

**Skill — Buang pakai Skill:** baris Skill di panel pemilih. Pilih 1
kartu dari tangan saat ini di dropdown, klik **"Buang pakai Skill"** —
kartu itu pindah ke GY dan ikut hitungan recovery. Counter menampilkan
"Skill: X/2" (Precious Cards of the Dark: 1x/turn, maks 2x/Duel;
pergantian turn tidak dilacak otomatis). Tombol **"Duel baru"** reset
counter + hapus kartu yang dibuang via Skill (tanda manual tidak ikut
dihapus).

**Recovery menghitung live:** saat combo **Kalau Combo Diganggu —
Recovery** dipilih, detail-nya menampilkan hitungan dari GY gabungan
(auto + Skill + manual): jumlah nama Memento beda di GY (target 5 buat
SS Combined Creation, 3+ buat SS Horned Dragon dari tangan) + daftar
play yang **BISA / CEK SYARAT / BELUM BISA** beserta syaratnya
(Combined Creation, Horned Dragon, efek GY Fusion, End Phase Set
Mementomictlan, Ghattic, Shleepy, Bone Party, Akihiron). Play yang
syaratnya bergantung riwayat duel (mis. Ghattic revive hanya kalau
terkirim oleh efek MONSTER Memento) ditandai CEK SYARAT — overlay
tidak tahu riwayatnya, jadi cek sendiri sebelum main. Saat di Recovery,
menandai kartu tidak auto-pindah ke combo lain (supaya kamu bisa terus
menandai sambil membaca hitungannya).

**Tambah gambar kartu baru:**
1. Taruh gambar kartu (PNG, sebaiknya gambar kartu utuh) di
   `card_templates/` — nama file mengikuti nama kartu, mis.
   `Mementotlan_Angwitch.png` (spasi/dash jadi `_`, `:`/`&`/`'` dibuang).
2. Restart overlay. Gambar baru langsung dipakai strip langkah dan
   pemilih (tidak ada file config lagi — overlay scan isi folder).
3. Sumber gambar yang dipakai: DLM imgserv, pola
   `https://imgserv.duellinksmeta.com/v2/dlm/card/<Nama Kartu>?width=420`
   (hasilnya WebP — konversi ke PNG dulu, mis. lewat Paint / PIL).

## Kontrol overlay

- **Header** (bisa di-drag untuk memindah jendela):
  - **Pin** — always-on-top on/off.
  - **Opacity** — putar opacity 100 / 90 / 80 / 70 / 60%.
    Slider opacity juga ada di bawah header.
  - **Tembus** — tembus klik: klik menembus overlay ke game.
    Untuk mematikan lagi: **klik kanan ikon tray** > hapus centang
    "Tembus Klik" (tombol di overlay tidak bisa diklik saat mode ini aktif).
  - **_** — minimize. **Hide** — sembunyikan ke tray.
- **F8** — tampil / sembunyikan overlay (saat overlay sedang fokus).
- **Esc** — sembunyikan ke tray.
- **Panel "Bisa Jalan"** — begitu 1 kartu ditandai, panel menampilkan
  combo yang BISA JALAN (urut endboard maksimal, teratas badge
  ★ PALING MAKSIMAL + auto-terbuka), KURANG 1 KARTU (disebut kartunya),
  dan TIDAK BISA (terlipat). Tap baris untuk membuka combo itu.
- **Skill** — dropdown tangan + tombol "Buang pakai Skill" (counter
  "Skill: X/2", tombol "Duel baru" buat reset).
- **Label state** di area detail — tangan + GY saat ini mengikuti
  langkah combo yang sedang dibuka (otomatis dari `combo_states.json`).
  Di combo Recovery, label ini diganti hitungan live BISA / CEK SYARAT /
  BELUM BISA.
- **Ikon tray** (pojok kanan bawah Windows): klik kanan untuk menu
  Tampilkan / Sembunyikan / Tembus Klik / Keluar. Double-click ikon
  untuk tampil/sembunyi.
- **Search** — ketik nama kartu starter atau tag, mis. `Angwitch`,
  `OTK`, `Going First`.
- **Tab Combo** — daftar combo, strip kartu langkah aktif (thumbnail
  + badge aksi), End Board, Catatan/Tips, dan chip bernomor untuk
  lompat antar langkah.
- **Tab Decklist** — deck asli user + tombol **Salin Decklist**.
- **Tab Kartu** — peran tiap kartu Memento (starter / extender /
  boss / disruption).

Posisi jendela, opacity, status pin, dan combo terakhir otomatis
tersimpan ke `overlay_settings.json` dan dipulihkan saat dibuka lagi.

## Isi combo (v1.9) — 9 combo, 141 langkah

1. **Angwitch 1 Kartu — Going First** (Pemula, alur utama)
2. **Dark Blade 1 Kartu — Going First** (Menengah)
3. **Goblin 1 Kartu — Going First** (Menengah)
4. **Tatsunootoshigo Extender / 2-Kartu — Going First** (Menengah)
5. **OTK Going Second — Combined Creation + Akihiron Direct Attack** (Sulit)
6. **Giliran Lawan — Disruption** (Menengah)
7. **Goblin + Mace → Ensemblue Robin** (Menengah, baru v1.3; koreksi v1.4.3: butuh enabler Angwitch/Dark Blade/Bone Party, bukan SS gratis dari tangan)
8. **Dugares → Ensemblue Robin — Going First** (Sulit, baru v1.4, 17 langkah, line DERIVED dari teks kartu — uji di game sebelum diandalkan)
9. **Kalau Combo Diganggu — Recovery** (Menengah, baru v1.4.2, 8 langkah, panduan cabang kalau combo kena negate/Bystial/board breaker)

Sumber combo: Duel Links Meta "Introduction to Memento"
(Tipstyshow_ / Wanderlust) + efek kartu resmi. Di tiap combo tertulis
sumbernya. Decklist adalah **deck Mizar, juara 1 Meta Weekly #451**,
bukan sample — kalau ada kartu yang berubah di game, edit `decklist_memento.txt`.

## Cara edit / tambah combo

1. Buka `combos_memento.json` di text editor.
2. Duplikat satu blok combo, ganti `id` (huruf kecil, tanpa spasi),
   `nama`, `tag`, `difficulty`, `starter`, `steps`, `end_board`, `notes`.
3. Tiap langkah punya `judul` (singkat) + `penjelasan` (1-2 kalimat)
   + `kartu` (baru v1.5 — daftar kartu di langkah itu, masing-masing
   `{"nama": "<nama kartu persis>", "aksi": "<aksi>"}`; aksi yang
   dipakai: buang, summon, hancurkan, cari, kirim, aktifkan, set,
   revive, banish, draw; 1-3 kartu per langkah).
   Minimal 5 langkah per combo.
4. Simpan, lalu restart overlay. Kalau JSON-nya rusak, overlay
   menampilkan pesan error dan tidak jalan — cek dengan:
   `python -m json.tool combos_memento.json`

Decklist diedit di `decklist_memento.txt` (format teks bebas).

**Edit / tambah respons gangguan:** edit `disruptions.json` (struktur
per entri: `combo_id`, `step_index` 0-based, `disruption: {card,
effect}`, `response: {title, steps: [{judul, kartu, penjelasan}],
end_board, note}`), lalu buktikan dulu dengan menjalankan
`python sim_disruptions.py` — entri yang tidak lolos sim TIDAK BOLEH
masuk paket (sim menulis ulang `disruptions.json` hanya berisi entri
yang lolos + laporan `SIMULASI-GANGGUAN-v1.9.txt`).

## Build .exe (opsional, sekali saja)

Supaya bisa jalan tanpa install Python di PC lain:

```
pip install pyinstaller
pyinstaller --onefile --windowed --name MementoOverlay main.py
```

Hasilnya ada di `dist\MementoOverlay.exe`. File `combos_memento.json`,
`combo_states.json`, `decklist_memento.txt`, dan folder `card_templates/`
harus tetap satu folder dengan .exe (program membacanya dari folder
yang sama; tanpa `combo_states.json` GY otomatis tidak jalan, tapi
overlay tetap jalan dengan tanda manual).

## Keterbatasan (jujur, v1.9.1)

- **Bukan inject, tidak membaca state game.** Overlay tidak tahu kartu
  apa yang ada di tanganmu — kamu menandai sendiri lewat pemilih
  gambar, lalu panel "Bisa Jalan" menunjukkan combo yang bisa jalan
  dari tangan yang ditandai itu. Ini disengaja supaya aman dan tidak
  menyentuh file game sama sekali.
- **Baca Tangan dihapus di v1.8.** Overlay tidak lagi membaca
  screenshot — tangan dan GY ditandai manual lewat pemilih gambar,
  dan GY otomatis hanya mengikuti line combo yang sedang diikuti.
  Kalau duelmu menyimpang dari line (mis. lawan buang kartu dari
  tanganmu, atau kamu pakai efek di luar line), tandai sendiri di
  pemilih (mode GY) supaya hitungan Recovery tetap benar.
- **GY otomatis mengikuti line, bukan game sungguhan.** State per
  langkah berasal dari simulator (`combo_states.json`) — kalau kamu
  main line yang sama persis, GY-nya akurat; kalau tidak, pakai tanda
  manual + Skill discard sebagai koreksi.
- **Hotkey F8 / Esc hanya bekerja saat overlay sedang fokus.**
  Overlay tidak memakai global keyboard hook (menghindari false
  positive antivirus dan kompleksitas). Kalau overlay tidak fokus,
  tampilkan lewat ikon tray.
- **Mode Windowed yang didukung.** Di Fullscreen eksklusif, game bisa
  menutupi overlay. Mainlah dalam mode Windowed / Borderless.
- **Tembus Klik butuh tray untuk dimatikan** (lihat Kontrol di atas).
- Combo ditulis dari guide DLM + efek kartu resmi, tapi urutan persis
  bisa bergeser dengan tangan dan gangguan lawan — tiap combo sudah
  diberi catatan soal itu. Kalau ada langkah yang terasa salah dari
  pengalamanmu main Memento, kabari dan koreksi di JSON.
- **Respons gangguan terverifikasi sim, belum tentu teruji di game.**
  Semua 69 respons lolos simulator yang memodelkan teks kartu resmi,
  tapi simulator tidak memodelkan segalanya (mis. chain lawan
  berlapis, kartu yang sudah terpakai di duelmu, atau ruling
  situasional). Kalau ada respons yang tidak jalan di game sungguhan,
  catat combo + langkah + kartu gangguannya dan laporkan — respons itu
  akan dikoreksi atau dibuang di versi berikut, seperti 8 draf yang
  sudah dibuang di v1.9.

## Butuh bantuan?

Kalau overlay tidak muncul: pastikan Python + PySide6 terinstall
(`pip install -r requirements.txt`), lalu jalankan dari terminal
`python main.py` supaya pesan error-nya kelihatan.

## Baru di v1.2 — (fitur Baca Tangan; dihapus di v1.8)

- v1.2 memperkenalkan Baca Tangan dari screenshot (template
  matching + kalibrasi area tangan dari screenshot asli user 1024x768). Fitur ini
  **dihapus total di v1.8** — detail teknisnya tidak lagi relevan.
- **Fakta kartu yang ditemukan saat itu dan tetap berlaku:** kartu ke-4
  di tangan screenshot asli user memang Combined Creation. Ternyata dia
  **monster efek Main Deck** (EARTH Level 11), bukan kartu Extra Deck —
  jadi memang bisa ke-draw di opening hand. Di tangan itu dia soft
  garnet (mati sampai GY ada 5 nama Memento beda), dan tangan itu juga
  **tidak ada starter monster**, jadi overlay menampilkan pesan jujur
  "tidak ada combo yang starter-nya cocok" + saran set/pass, bukan diam.

## Baru di v1.3 — deck asli user + 2 template baru

- **Decklist bukan sample lagi.** `decklist_memento.txt` sekarang plek deck
  user (2026-12-02): Main 30 (17 monster, 12 spell, 1 trap) + Extra 9
  (4 Fusion, 1 Xyz, 4 Link). Yang berubah vs sample v1: Droll & Lock Bird
  2x, Combined Creation 1x (Main Deck!), Horned Dragon 1x (Main Deck!),
  Droplet 3x, Bone Party 3x, Cranium Burst 1x; **tidak ada** Kumongous,
  Spiritualism, Book of Eclipse, Knightmare Unicorn.
- **Koreksi fakta penting:**
  - **Combined Creation** = monster efek Main Deck (EARTH Level 11,
    5000/5000), di-SS dari tangan/GY dengan shuffle 5 monster Memento
    nama beda dari GY ke Deck. Bukan Fusion/Extra Deck — itu sebabnya
    dia bisa ke-draw (lihat anomali v1.2 di atas). Combo OTK diperbaiki:
    langkahnya sekarang Special Summon dari tangan, bukan Fusion Summon.
  - **Horned Dragon** = monster efek Main Deck (DARK Level 8, 2850/2350),
    bukan Extra Deck. Kalau GY ada 3+ nama Memento beda, bisa di-SS dari
    tangan; saat di-Normal/SS, bisa Fusion Summon 1 Fusion Memento dari
    Extra Deck — jalan pintas ke Creation King / Twin Dragon.
- **Combo ke-7: Goblin + Mace → Ensemblue Robin** (Going First, Menengah,
  6 langkah). Goblin & Mace masing-masing 1x, jadi line ini 1-of. Robin
  (WIND Rank 1) bounce monster lawan saat mereka Special Summon.
- **2 template kartu baru** di `card_templates/`:
  Droll & Lock Bird dan Mementotlan Cranium Burst (26 template total).
  Droll juga dicatat sebagai hand trap going second di combo OTK.
- **Palet Senja tidak berubah.**
- Tes: launch offscreen PySide6 6.12.1 lolos
  (7 combo, combo Robin terpilih, 6 langkah).

## Baru di v1.4 — deck Mizar (Meta Weekly #451, 1st Place) + combo Dugares → Robin

- **Decklist diganti ke deck Mizar** (juara 1 Meta Weekly #451, DLM):
  https://www.duellinksmeta.com/top-decks/meta-weekly/451/memento/mizar/0xxPf
  Main 30 (15 monster, 11 spell, 4 trap) + Extra 9 (4 Fusion, 2 Xyz,
  3 Link). Yang berubah vs deck user v1.3: Tatsunootoshigo 3x → 2x,
  Shleepy 2x → 1x, Droplet 3x → 2x; **baru** Kumongous 1x, Santa Claws
  1x, Cosmic Cyclone 2x, Chain Close 3x, Number 60: Dugares the Timeless
  1x; **hilang** Droll & Lock Bird, Lightning Storm, Underworld Goddess.
- **Combo ke-8: Dugares → Ensemblue Robin** (Going First, Sulit, 17
  langkah). Starter: Angwitch + Dark Blade + Mementotlan Fusion + Bone
  Party. Rantai: 2 Dark Blade di-overlay jadi Dugares, efek ke-2 Dugares
  SS Goblin dari GY, lalu Mace + Goblin di-overlay jadi Robin. End board:
  Robin + Combined Creation 5000/5000 + Dugares (0 material) +
  Mementomictlan + set Fusion + set Cranium Burst.
  **PENTING: line ini turunan dari teks kartu (DERIVED) — tidak ada video
  YouTube yang menunjukkan persis line ini; uji di game sebelum
  diandalkan.** Label DERIVED tertulis jelas di notes combo itu.
- **3 template kartu baru** di `card_templates/`:
  Cosmic Cyclone, Chain Close, Santa Claws (29 template total).
  Kumongous sudah ada templatenya sejak v1. Dugares tidak perlu template
  (Extra Deck, tidak muncul di tangan).
- **Glosarium Kartu diperbarui:** tambah Dugares, Santa Claws, Cosmic
  Cyclone, Chain Close; hapus Droll & Lock Bird, Lightning Storm,
  Underworld Goddess. Cranium Burst bukan lagi satu-satunya trap
  (bareng Chain Close 3x).
- **Palet Senja tidak berubah.**
- Tes: launch offscreen PySide6 6.12.1 lolos (8 combo, combo Dugares
  17 langkah).

## Baru di v1.4.2 — panduan recovery (Kalau Combo Diganggu)

- **Combo ke-9: Kalau Combo Diganggu — Recovery** (Menengah, 8 langkah).
  Bukan combo linear, tapi panduan keputusan "kalau X, lakukan Y" buat
  saat combo kena ganggu di tengah jalan: Angwitch di-negate
  (Veiler/Imperm), Tatsunootoshigo gagal kirim, Bystial banish kartu
  penting dari GY (hanya LIGHT/DARK yang berisiko: Dark Blade, Goblin,
  Mace, Horned Dragon), Mementotlan Fusion di-negate (pakai efek GY-nya),
  toolbox recovery (Bone Party, Horned Dragon, Ghattic, Mementomictlan,
  Combined Creation), board breaker dulu kalau going second, dan end
  board minimal + pass kalau sumber daya sudah tipis — jangan paksakan
  board penuh sampai timer pool bersama habis.
- Deck, template, kalibrasi tangan, dan palet Senja **tidak berubah**.
- Rollback ke v1.4 kalau tidak suka.

## Baru di v1.4.3 — koreksi efek kartu (cross-check Konami DB)

- **7 perbaikan besar di `combos_memento.json` + glosarium Tab Kartu:**
  1. **Horned Dragon TIDAK punya efek Fusion Summon** — diklaim di 3 tempat (notes Angwitch, combo disruption, toolbox recovery). Efek aslinya: kalau dia di field dihancurkan oleh efek kartu, hancurkan 3 kartu face-up di field (termasuk 1 kartu "Memento" yang kamu kontrol). Jalan pintas Fusion yang benar adalah efek Fusion Summon milik Shleepy saat di-summon.
  2. **Combo Goblin+Mace → Robin butuh enabler** — Goblin & Mace TIDAK bisa di-SS gratis dari tangan. Line ditulis ulang: starter Goblin + Mace + enabler (efek ke-2 Angwitch, efek Dark Blade, atau Bone Party).
  3. **Ghattic ternyata DARK** — tidak aman dari Bystial. Daftar berisiko di panduan recovery diperbaiki: Angwitch, Dark Blade, Goblin, Mace, Ghattic, Horned Dragon; yang aman: Shleepy, Akihiron, Tatsunootoshigo, Combined Creation.
  4. **Goblin kirim dari Deck saja** (sampai 2 kartu "Memento" nama beda), cost hancurkan 1 monster Memento — bukan dari tangan.
  5. **Akihiron tidak punya efek banish dari GY** — efek direct attack-nya hanya aktif di turn dia di-Normal/Special Summon, jadi OTK harus summon Akihiron di turn itu juga.
  6. **Cranium Burst bukan "pop"** — Continuous Trap yang negate efek monster lawan (butuh Combined Creation di field).
  7. **Chain Close adalah Normal Trap** (menurut DLM — verifikasi ulang 2026-12-02; beberapa sumber lain menyebutnya Counter Trap) — aktif hanya saat ada kartu hancur, efeknya mengunci Spell/Trap lawan turn itu.
- Perbaikan kecil lainnya: Mace mencari 1 kartu "Memento" apa saja (bukan cuma Spell/Trap); efek Dark Blade netral body; syarat material GY Fusion (monster milikmu hancur oleh efek kartu, bukan battle); Creation King butuh 3 material; batas total Level kiriman Tatsunootoshigo; Ghattic revive hanya oleh efek monster "Memento"; Bone Party butuh nama berbeda + SS dalam Defense; Combined Creation shuffle dari tangan dan/atau GY; batas target Lv≤2 efek ke-2 Angwitch; penomoran efek Dugares di glosarium (efek SS Goblin itu efek ke-2, bukan ke-3).
- **Catatan jujur:** verifikasi awal memakai Konami Official Card Database (db.yugioh-card.com) + YGOPRODeck/Yugipedia karena halaman kartu DLM sempat 404 (pola URL yang dipakai salah). Verifikasi ulang 2026-12-02 di DLM langsung: halaman kartu DLM **BISA** dibuka (pola URL benar `/cards/<Nama Persis dengan spasi>`) — Horned Dragon dan Ghattic terkonfirmasi; Chain Close di DLM tampil sebagai Normal Trap, berbeda dengan Fandom/Namu yang menyebutnya Counter Trap. Line Dugares → Robin 17 langkah terkonfirmasi LEGAL semua (dicek langkah per langkah).
- Deck, template, kalibrasi tangan, dan palet Senja **tidak berubah**.
- Rollback ke v1.4.2 kalau tidak suka.

## Baru di v1.5 — langkah combo divisualkan dengan kartu

Area detail combo di bawah sebelumnya terlalu sempit dan penjelasannya
berupa paragraf panjang. Sekarang tiap langkah divisualkan:

- **Strip kartu langkah aktif:** tepat di bawah judul combo (di atas
  tombol Sebelumnya/Berikutnya sejak v1.5.1, supaya langsung kelihatan
  tanpa scroll), tiap langkah menampilkan thumbnail kartu-kartu yang
  terlibat (gambar asli dari `card_templates/`, ~96px lebar) dengan
  **badge aksi** kecil di bawah tiap kartu. Baca cepat: lihat kartunya,
  baca badge-nya — tidak perlu baca paragraf dulu.
- **Jendela default 420x720** (sejak v1.5.1, sebelumnya 380x640) —
  jendela lama dari settings otomatis digedein ke minimal 400x720
  saat startup, supaya strip kartu + tombol nav muat penuh di layar.
- **Warna badge aksi:** buang = merah, summon = hijau, hancurkan =
  oranye, cari = biru, kirim = kuning, aktifkan = ungu, set = abu-abu,
  revive = teal, banish = pink, draw = biru muda.
- **Dua kartu belum ada gambarnya** (Dugares the Timeless dan
  Ensemblue Robin — tidak ada template di `card_templates/`) tampil
  sebagai chip teks berisi nama kartu + badge aksi yang sama.
- **Chip bernomor** menggantikan daftar "Semua langkah (ringkas)"
  yang dulu berupa teks panjang: tap nomor 1–17 untuk lompat langsung
  ke langkah itu; chip langkah aktif ter-highlight oranye.
- **Area detail lebih lega:** panel Quick-Pick dipendekkan (maks 90px),
  daftar combo dibatasi ~4 baris + scroll, dan area detail mengambil
  sisa ruang jendela. Judul + penjelasan langkah tetap ada di bawah
  strip kartu sebagai caption pendukung (ukuran lebih kecil).
- **Data:** semua 75 langkah di 9 combo kini punya field `kartu` di
  `combos_memento.json` (total 160 entri kartu; 154 memakai gambar
  template, 6 memakai chip teks fallback). Isi combo lama (judul,
  penjelasan, end_board, notes) **tidak berubah sama sekali**.
- Search, tray, F8/Esc, settings, dan palet Senja **tidak berubah**.
- Rollback ke v1.4.3 kalau tidak suka.

## Baru di v1.6 — mode auto Baca Tangan (dihapus di v1.8)

- v1.6 menambah mode auto pada Baca Tangan: kalau kotak kalibrasi
  menemukan < 2 kartu, otomatis retry pakai strip bawah 30% selebar
  layar + saringan ghost, dan status menulis "(area lebar)". Fitur ini **dihapus total di v1.8** bersama seluruh
  Baca Tangan — detail teknisnya tidak lagi relevan.
- Deck, combo, template, strip kartu v1.5, dan palet Senja
  **tidak berubah**.
- Rollback ke v1.5 (+ patch v1.5.1) kalau tidak suka.

## Baru di v1.7 — line combo ditulis ulang & terverifikasi simulasi

Line combo lama ternyata tidak nyambung (ditemukan user, dibuktikan
simulator): langkah yang tidak legal — Tatsu hancurkan Angwitch Lv3
tapi kirim kartu total Lv4, Mace/Goblin diaktifkan dari GY padahal
efeknya hanya di field, Fusion muncul dari ketiadaan, sampai
Angwitch #2 yang ada di dua tempat sekaligus di line Dugares.
Semua 9 combo ditulis ulang dan dibuktikan dulu di simulasi:

- **Sumber line yang benar:** panduan DLM "Introduction to Memento"
  (Tipstyshow_/Wanderlust) — tab Basic Going First Combos — plus
  video IXIIE (https://www.youtube.com/watch?v=nJG-uX22jBQ) dan
  video Dueling Unlocked "5 Different Combos"
  (https://www.youtube.com/watch?v=51Lyb3mvYDw). Dari video ke-2
  yang kepakai hanya konsep "Only Tatsu" dan "Play Through Droll";
  Dweller/Dragoon/Gale tidak dipakai (kartunya tidak ada di deck).
- **Kunci line 1-kartu yang benar:** Tatsu hancurkan DIRINYA SENDIRI
  (batas 5), kirim Goblin+Mace+Shleepy (1+1+3=5) → Angwitch hidupkan
  lagi Mace dari GY → Mace di field hancurkan diri sendiri, cari
  Fusion → Fusion bikin Creation King → King isi GY → Shleepy +
  Ghattic jadi Twin Dragon → Twin hancurkan DIRINYA SENDIRI (bukan
  King — itu typo di panduan, sudah dikonfirmasi authornya) →
  Link S:P → shuffle 5 nama → Combined Creation.
- **Endboard baru:** King + S:P Little Knight + Combined Creation +
  Mementomictlan + set Bone Party + set Fusion + set Trap.
  (Goblin: S:P + Combined Creation + Mementomictlan + set Trap +
  set Fusion + set Bone Party — King hancur/banish di tengah line.)
- **141 langkah total** (dulu 75): Angwitch 20, Dark Blade 22,
  Goblin 19, Tatsu 16, OTK 20, Disruption 6, Robin 14, Dugares 16,
  Recovery 8 (panduan cabang, bukan line lurus).
- **Simulator baru (`simulator.py`, ikut di paket):** memainkan tiap
  line kartu per kartu — tangan, field (3 zona monster Duel Links),
  GY, Deck, banished, hitungan Level, HOPT — dan berhenti di langkah
  yang ilegal. Hasil: **8/8 line linear LOLOS, 0 ilegal** (Recovery
  VAGUE by design). Laporan lengkap: `SIMULASI-v1.7.txt`. Simulator
  sempat menemukan 4 bug di draf pertama (mis. efek Angwitch dipakai
  2x dalam satu turn, zona penuh saat Akihiron mau SS) — semuanya
  diperbaiki dengan restruktur legal, dicatat di laporan.
- **Skill Precious Cards of the Dark:** line 1-kartu berasumsi kamu
  sudah pakai Skill di awal Main Phase buat cari starter. Teks
  (terverifikasi, versi rebalance 9 Mar 2026): Deck 6+ monster DARK,
  1x/turn maks 2x/Duel, taruh 1 kartu ke bawah Deck ATAU kirim ke GY,
  draw 2 (going second turn pertama draw 3). Deck Mizar punya 7
  monster DARK, jadi syarat masuk. Dicatat di `notes` tiap combo
  1-kartu + baris Skill di atas `decklist_memento.txt` (tampil di
  Tab Decklist). Opsi "kirim ke GY" bisa buang kartu Memento ke GY
  buat syarat Combined Creation/Horned Dragon.
- **Dugares → Robin diperbaiki:** langkah 6 Twin Dragon kini add
  Tatsunootoshigo #2 (bukan Angwitch #2), supaya Angwitch #2 tetap
  di Deck untuk Bone Party langkah 10.
- Strip kartu v1.5 dan palet Senja **tidak berubah**.
- Rollback ke v1.6 kalau tidak suka.

