# Panduan Kontribusi (untuk Anggota Kelompok)

Panduan ini buat anggota kelompok yang mau tercatat sebagai **contributor** di repo ini. Intinya: terima undangan, lalu buat minimal **satu commit** ke branch `main` pakai akun GitHub kamu sendiri.

## 1. Terima undangan

1. Kirim **username GitHub** kamu ke pemilik repo ([@RizkyCipta301105](https://github.com/RizkyCipta301105)).
2. Tunggu undangan masuk, lalu buka email dari GitHub atau [github.com/notifications](https://github.com/notifications).
3. Klik **Accept invitation**.

Setelah ini kamu bisa mengubah isi repo, tapi **belum** muncul di daftar Contributors sampai kamu punya commit.

## 2. Tambahkan namamu (cara paling gampang, lewat browser)

1. Buka [README.md](README.md) di repo, klik ikon **✏️ Edit this file** di kanan atas.
2. Scroll ke bagian **Tim**, lalu tambahkan satu baris di bawah komentar `<!-- Anggota lain ... -->`:
   ```markdown
   - Nama Lengkap Kamu ([@username-github-kamu](https://github.com/username-github-kamu))
   ```
3. Klik **Commit changes...**.
4. Isi pesan commit, misalnya `Tambah nama Budi ke daftar tim`.
5. Pilih **Commit directly to the `main` branch**, lalu klik **Commit changes**.

Selesai. Commit dari website GitHub otomatis tercatat atas nama akunmu.

## 3. Cara lewat laptop (kalau mau ikut ngoding)

```bash
# Sekali saja: identitas git HARUS pakai email yang terdaftar di akun GitHub kamu
git config --global user.name "Nama Lengkap Kamu"
git config --global user.email "email-github-kamu@example.com"

# Ambil repo
git clone https://github.com/RizkyCipta301105/flood-early-warning-rpi.git
cd flood-early-warning-rpi

# Sebelum mulai kerja, selalu ambil versi terbaru
git pull

# ... edit file ...

git add .
git commit -m "Jelaskan perubahanmu dengan singkat"
git push
```

Catatan:

- Email di `user.email` harus **sama** dengan salah satu email di GitHub → **Settings → Emails**. Kalau beda, commit-nya tidak dihitung ke akunmu. Kalau email GitHub kamu disembunyikan (private), pakai alamat `...@users.noreply.github.com` yang tertera di halaman itu.
- Saat `git push` diminta password, GitHub **tidak menerima password akun**. Login pakai [GitHub Desktop](https://desktop.github.com/), GitHub CLI (`gh auth login`), atau buat *Personal Access Token* di **Settings → Developer settings → Personal access tokens**.

## 4. Cek apakah sudah tercatat

- Lihat commit kamu di tab **Commits** repo: nama akunmu harus muncul dengan foto profil.
- Daftar **Contributors** di halaman depan repo (dan **Insights → Contributors**) kadang baru diperbarui beberapa menit sampai beberapa jam kemudian.

## 5. Aturan main

1. **Jangan pernah commit `config.py`.** File itu berisi token bot Telegram dan sudah masuk `.gitignore`. Kalau butuh contoh, pakai `config.example.py`.
2. Jangan commit `flood_data.db`, file log, atau file backup (`.zip`, `.tar.gz`, `.bak`).
3. Jalankan `git pull` sebelum mulai mengedit, supaya tidak bentrok dengan perubahan anggota lain.
4. Satu commit untuk satu perubahan, dengan pesan yang jelas, misalnya `Perbaiki tampilan grafik 24 jam`.
5. Kalau token bot terlanjur ter-push, segera kabari pemilik repo supaya token diganti lewat `/revoke` di @BotFather.
