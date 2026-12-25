# Remote TV

[Bahasa Indonesia](#bahasa-indonesia)

A remote for Android TV and Google TV that opens in the browser on your phone, tablet, or iPad.
A Windows PC sits in between: your phone opens the page, and the PC passes each button to the TV
over the official Android TV remote protocol. Nothing to install on the TV. In English and Indonesian.

Only tested on one TV so far: a TCL running Android TV. Other brands should work, but nobody has tried them yet.

## What you need

- A Windows PC with [Python 3.10 or newer](https://www.python.org/downloads/). Check **Add python.exe to PATH** when you install it.
- The PC, TV, and phone on the same Wi-Fi or router.

## How to use it

1. Double-click `jalankan.bat`. The first run needs internet to download its libraries.
2. You’ll see an address like `http://192.168.1.10:8765`. Open it in your phone’s browser.
3. The first time, tap **Request PIN on TV**, then type the 6 characters shown on the TV.
4. Add the page to your home screen if you want it to feel like an app.

Keep the `jalankan.bat` window open while you use the remote.

### Start it when you sign in to the PC

Run `jalankan.bat` once first, then open PowerShell in this folder:

- Turn on: `powershell -ExecutionPolicy Bypass -File autostart.ps1`
- Turn off: `powershell -ExecutionPolicy Bypass -File autostart.ps1 -Hapus`

With this on, you don’t need `jalankan.bat` anymore. Both use the same port, so they’d clash.

### The page won’t open on your phone

It’s usually Windows Firewall. On the first run, Windows asks about `python.exe`: choose **Allow**.
At home, also set the network profile to **Private** in Settings, Network & internet.

## Settings

Everything is in `data/config.json`, which is created once the TV is found.

- `host`, `mac`, `name`: filled in for you. If the TV’s IP address changes, the server finds it again by MAC.
- `port`: the web page’s port, 8765 by default.
- `apps`: the app buttons. `link` is a web address or an Android package name:

```json
"apps": [
  {"id": "youtube", "name": "YouTube", "link": "https://www.youtube.com"},
  {"id": "example", "name": "Example", "link": "app.package.name"}
]
```

## Security

- Anyone on the same network can open the page and press buttons on your TV. There’s no password, so don’t use it on public Wi-Fi.
- The pairing keys are `data/cert.pem` and `data/key.pem`. Don’t share the `data` folder.

## Stats

When the remote page is opened, the server sends an anonymous count to api.kodokapp.com: first use, used that day and that month, and still used after 7 days. It includes the type of computer (like windows) and the Remote TV version. Names, IP addresses, and TV data aren’t included. The marker is kept in `data/statistik.json`.

Once a day the server also reads `https://kodokapp.com/downloads/versi.json` so it can tell you about new versions.

## License

GPL-3.0, see [LICENSE](LICENSE). Uses [androidtvremote2](https://github.com/tronikos/androidtvremote2) and [aiohttp](https://github.com/aio-libs/aiohttp), both Apache-2.0.

Downloads and other projects: https://kodokapp.com/en. Questions: support@kodokapp.com

## Bahasa Indonesia

Remote buat Android TV dan Google TV, dibuka lewat browser HP, tablet, atau iPad.
PC Windows jadi perantaranya: HP buka halamannya, PC nerusin tombolnya ke TV
lewat protokol remote resmi Android TV. Di TV nggak perlu pasang apa-apa.

Baru dites di satu TV: TCL dengan Android TV. Merek lain harusnya bisa, tapi belum dicoba.

### Yang dibutuhkan

- PC Windows dengan [Python 3.10 atau lebih baru](https://www.python.org/downloads/). Waktu masang, centang **Add python.exe to PATH**.
- PC, TV, dan HP nyambung ke Wi-Fi atau router yang sama.

### Cara pakai

1. Klik dua kali `jalankan.bat`. Pertama kali butuh internet buat unduh pustakanya.
2. Nanti muncul alamat, misalnya `http://192.168.1.10:8765`. Buka alamat itu di browser HP.
3. Pertama kali, pencet **Minta PIN di TV**, lalu ketik 6 karakter yang muncul di layar TV.
4. Biar serasa aplikasi, tambahkan halamannya ke layar utama HP.

Selama remote dipakai, jendela `jalankan.bat` jangan ditutup.

#### Biar nyala sendiri waktu PC masuk

Buka `jalankan.bat` sekali dulu, lalu buka PowerShell di folder ini:

- Pasang: `powershell -ExecutionPolicy Bypass -File autostart.ps1`
- Hapus: `powershell -ExecutionPolicy Bypass -File autostart.ps1 -Hapus`

Kalau ini aktif, `jalankan.bat` nggak usah dibuka lagi. Port-nya sama, jadi bentrok.

#### HP nggak bisa buka halamannya

Biasanya gara-gara Windows Firewall. Pertama kali jalan, Windows nanya izin buat
`python.exe`: pilih **Izinkan**. Di jaringan rumah, ubah juga profil jaringan ke **Pribadi (Private)** di
Pengaturan, Jaringan & internet.

### Pengaturan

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

### Keamanan

- Siapa aja di jaringan yang sama bisa buka halamannya dan pencet tombol TV. Nggak pakai kata sandi, jadi jangan dipakai di Wi-Fi umum.
- Kunci pairing ada di `data/cert.pem` dan `data/key.pem`. Folder `data` jangan dibagikan.

### Statistik

Waktu halaman remote dibuka, server mengirim hitungan tanpa identitas ke api.kodokapp.com: pertama kali dipakai, dipakai hari itu dan bulan itu, dan masih dipakai setelah 7 hari. Ikut juga jenis komputer (misalnya windows) dan versi Remote TV. Nama, alamat IP, dan data TV nggak ikut dikirim. Penandanya disimpan di `data/statistik.json`.

Sekali sehari server juga baca `https://kodokapp.com/downloads/versi.json`, buat ngasih tahu kalau ada versi baru.

### Lisensi

GPL-3.0, lihat [LICENSE](LICENSE). Pakai [androidtvremote2](https://github.com/tronikos/androidtvremote2) dan [aiohttp](https://github.com/aio-libs/aiohttp), dua-duanya Apache-2.0.

Unduhan dan proyek lain ada di https://kodokapp.com. Mau nanya? Email aja support@kodokapp.com
