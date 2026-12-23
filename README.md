# Remote TV

Remote buat Android TV dan Google TV, dibuka lewat browser HP, tablet, atau iPad.
PC Windows jadi perantaranya: HP buka halamannya, PC nerusin tombolnya ke TV
lewat protokol remote resmi Android TV. Di TV nggak perlu pasang apa-apa.

Baru dites di satu TV: TCL dengan Android TV. Merek lain harusnya bisa, tapi belum dicoba.

## Yang dibutuhkan

- PC Windows dengan [Python 3.10 atau lebih baru](https://www.python.org/downloads/). Waktu masang, centang **Add python.exe to PATH**.
- PC, TV, dan HP nyambung ke Wi-Fi atau router yang sama.

## Cara pakai

1. Klik dua kali `jalankan.bat`. Pertama kali butuh internet buat unduh pustakanya.
2. Nanti muncul alamat, misalnya `http://192.168.1.10:8765`. Buka alamat itu di browser HP.
3. Pertama kali, pencet **Minta PIN di TV**, lalu ketik 6 karakter yang muncul di layar TV.
4. Biar serasa aplikasi, tambahkan halamannya ke layar utama HP.

Selama remote dipakai, jendela `jalankan.bat` jangan ditutup.

### Biar nyala sendiri waktu PC masuk

Buka `jalankan.bat` sekali dulu, lalu buka PowerShell di folder ini:

- Pasang: `powershell -ExecutionPolicy Bypass -File autostart.ps1`
- Hapus: `powershell -ExecutionPolicy Bypass -File autostart.ps1 -Hapus`

Kalau ini aktif, `jalankan.bat` nggak usah dibuka lagi. Port-nya sama, jadi bentrok.

### HP nggak bisa buka halamannya

Biasanya gara-gara Windows Firewall. Pertama kali jalan, Windows nanya izin buat
`python.exe`: pilih **Izinkan**. Di jaringan rumah, ubah juga profil jaringan ke **Pribadi (Private)** di
Pengaturan, Jaringan & internet.

## Pengaturan

Semuanya ada di `data/config.json`, dibuat sendiri begitu TV ketemu.

- `host`, `mac`, `name`: keisi otomatis. Kalau alamat IP TV berubah, server nyari lagi lewat MAC.
- `port`: port halaman web, bawaannya 8765.
- `apps`: tombol aplikasi. `link` isinya alamat web atau nama paket Android:

```json
"apps": [
  {"id": "youtube", "name": "YouTube", "link": "https://www.youtube.com"},
  {"id": "contoh", "name": "Contoh", "link": "nama.paket.aplikasi"}
]
```

## Keamanan

- Siapa aja di jaringan yang sama bisa buka halamannya dan pencet tombol TV. Nggak pakai kata sandi, jadi jangan dipakai di Wi-Fi umum.
- Kunci pairing ada di `data/cert.pem` dan `data/key.pem`. Folder `data` jangan dibagikan.

## Statistik

Waktu halaman remote dibuka, server mengirim hitungan tanpa identitas ke api.kodokapp.com: pertama kali dipakai, dipakai hari itu dan bulan itu, dan masih dipakai setelah 7 hari. Ikut juga jenis komputer (misalnya windows) dan versi Remote TV. Nama, alamat IP, dan data TV nggak ikut dikirim. Penandanya disimpan di `data/statistik.json`.

Sekali sehari server juga baca `https://kodokapp.com/downloads/versi.json`, buat ngasih tahu kalau ada versi baru.

## Lisensi

GPL-3.0, lihat [LICENSE](LICENSE). Pakai [androidtvremote2](https://github.com/tronikos/androidtvremote2) dan [aiohttp](https://github.com/aio-libs/aiohttp), dua-duanya Apache-2.0.

Unduhan dan proyek lain ada di https://kodokapp.com. Mau nanya? Email aja support@kodokapp.com
