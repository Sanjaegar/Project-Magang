Jakarta Smart City - Data Tools
Sebuah aplikasi web yang menyediakan berbagai alat canggih untuk pembersihan data dan analisis CRM, dibangun untuk mendukung operasional Jakarta Smart City.

📜 Deskripsi
Proyek ini adalah aplikasi berbasis web yang dikembangkan menggunakan framework Flask (Python). Tujuannya adalah untuk menyediakan antarmuka yang ramah pengguna bagi para analis data untuk melakukan tugas-tugas kompleks seperti deteksi anomali data, pembersihan data, penyesuaian delimiter, hingga analisis data CRM.

Aplikasi ini dirancang untuk dapat dikembangkan lebih lanjut dengan fitur-fitur analisis lainnya di masa depan.

✨ Fitur Utama
Saat ini, aplikasi memiliki dua modul utama:

1. Online Advance Cleansing

Data Detector: Mengunggah file (CSV, Excel) dan secara otomatis mendeteksi berbagai jenis masalah data seperti nilai yang hilang, duplikat, data terkontaminasi (angka dalam teks atau sebaliknya), simbol yang tidak diinginkan, dan format yang tidak standar.

Data Cleansing: Memberikan opsi untuk membersihkan masalah yang telah terdeteksi secara otomatis.

Delimiter Tools: Alat bantu untuk memperbaiki file CSV yang memiliki pemisah (delimiter) yang tidak konsisten.

2. Analysis Tools

CRM Analysis: Modul khusus untuk melakukan analisis pada data Customer Relationship Management (CRM).

Social Media Analysis: (Segera Hadir) Fitur yang sedang dalam pengembangan.

💻 Teknologi yang Digunakan
Backend: Python 3

Framework: Flask

Frontend: HTML & Tailwind CSS

Library (kemungkinan): Pandas (untuk pemrosesan data)

🚀 Instalasi dan Penggunaan Lokal
Ikuti langkah-langkah di bawah ini untuk menjalankan aplikasi di komputer Anda.

Prasyarat: Pastikan Anda sudah menginstal Python 3 di sistem Anda.

Clone repository ini:

git clone [URL_REPOSITORY_ANDA]
cd [NAMA_FOLDER_PROYEK]

Buat dan aktifkan virtual environment:

# Untuk Windows
python -m venv venv
.\venv\Scripts\activate

# Untuk macOS/Linux
python3 -m venv venv
source venv/bin/activate

Install semua dependensi yang dibutuhkan:
Buat file bernama requirements.txt dan isi dengan library berikut, lalu jalankan perintah instalasi.

Isi file requirements.txt:

Flask
pandas
openpyxl 

Perintah untuk install:

pip install -r requirements.txt

Jalankan aplikasi:

python app.py

Aplikasi akan secara otomatis membuka browser Anda dan mengarah ke http://127.0.0.1:5000/. Jika tidak, buka alamat tersebut secara manual.

📝 Cara Berkontribusi
Jika Anda ingin berkontribusi pada proyek ini, silakan ikuti alur standar GitHub:

Fork repository ini.

Buat branch baru (git checkout -b fitur/NamaFiturBaru).

Lakukan perubahan dan commit (git commit -m 'Menambahkan fitur X').

Push ke branch Anda (git push origin fitur/NamaFiturBaru).

Buka Pull Request.

📄 Lisensi
Proyek ini tidak memiliki lisensi khusus. © 2025 Jakarta Smart City.