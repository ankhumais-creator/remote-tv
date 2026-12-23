# Remote TV

Remote untuk Android TV dan Google TV yang dibuka lewat browser HP, tablet, atau iPad.
PC Windows menjalankan server kecil, HP membuka halamannya, lalu PC meneruskan tombol ke TV
lewat protokol remote resmi Android TV. Di TV tidak perlu memasang apa pun.

Baru dites di satu TV: TCL dengan Android TV. TV Android merek lain seharusnya bisa, tapi belum dicoba.

## Yang dibutuhkan

- PC Windows dengan [Python 3.10 atau lebih baru](https://www.python.org/downloads/). Saat memasang, centang **Add python.exe to PATH**.
- PC, TV, dan HP tersambung ke WiFi atau router yang sama.

## Cara pakai

1. Klik dua kali `jalankan.bat`. Pertama kali akan mengunduh pustaka yang dibutuhkan, jadi perlu internet.
2. Jendelanya menampilkan alamat, misalnya `http://192.168.1.10:8765`. Buka alamat itu di browser HP.
3. Pertama kali, tekan **Minta PIN di TV**, lalu ketik 6 karakter yang muncul di layar TV.
4. Supaya terasa seperti aplikasi, tambahkan halamannya ke layar utama HP.

Jendela `jalankan.bat` harus tetap terbuka selama remote dipakai.

### Menyala sendiri saat PC masuk

Setelah `jalankan.bat` pernah dijalankan sekali, buka PowerShell di folder ini:

- Pasang: `powershell -ExecutionPolicy Bypass -File autostart.ps1`
- Hapus: `powershell -ExecutionPolicy Bypass -File autostart.ps1 -Hapus`

Jangan menjalankan `jalankan.bat` saat ini aktif, karena keduanya memakai port yang sama.

### HP tidak bisa membuka halamannya

Biasanya karena Windows Firewall. Saat pertama dijalankan Windows menampilkan kotak izin untuk
`python.exe`: pilih **Izinkan**. Untuk jaringan rumah, ubah juga profil jaringan ke **Pribadi (Private)** di
Pengaturan, Jaringan & internet.

## Pengaturan

Semua pengaturan ada di `data/config.json`, yang dibuat sendiri setelah TV ditemukan.

- `host`, `mac`, `name`: diisi otomatis. Kalau alamat IP TV berubah, server mencarinya lagi lewat MAC.
- `port`: port halaman web, bawaannya 8765.
- `apps`: tombol aplikasi. `link` berisi alamat web atau nama paket Android:

```json
"apps": [
  {"id": "youtube", "name": "YouTube", "link": "https://www.youtube.com"},
  {"id": "contoh", "name": "Contoh", "link": "nama.paket.aplikasi"}
]
```

## Keamanan

- Siapa pun di jaringan yang sama bisa membuka halaman ini dan menekan tombol TV. Tidak ada kata sandi, jadi jangan dipakai di WiFi umum.
- Kunci pairing tersimpan di `data/cert.pem` dan `data/key.pem`. Jangan membagikan folder `data`.

## Statistik

Saat halaman remote dibuka, server mengirim hitungan tanpa identitas ke api.kodokapp.com: pertama kali dipakai, dipakai pada hari itu dan bulan itu, dan masih dipakai setelah 7 hari, beserta jenis komputer (misalnya windows) dan versi Remote TV. Tidak ada nama, alamat IP, atau data TV yang dikirim. Penandanya disimpan di `data/statistik.json`.

Sekali sehari server juga membaca `https://kodokapp.com/downloads/versi.json` untuk memberi tahu kalau ada versi baru.

## Lisensi

GPL-3.0, lihat [LICENSE](LICENSE). Memakai [androidtvremote2](https://github.com/tronikos/androidtvremote2) dan [aiohttp](https://github.com/aio-libs/aiohttp), keduanya Apache-2.0.

Unduhan dan proyek lain: https://kodokapp.com. Pertanyaan: support@kodokapp.com
