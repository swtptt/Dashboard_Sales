# Dashboard Analisis Sales

Dashboard interaktif berbasis Python dan Streamlit untuk melihat tren penjualan,
profit, kategori, wilayah, dan produk. Tema terang menggunakan latar putih
dengan aksen kuning dan oranye.

Dashboard juga menampilkan peringkat penjualan per Product Line, peringkat
negara untuk penjualan Classic Cars, serta jumlah unit terjual per negara yang
dibagi berdasarkan Product Line dan rentang tanggal terpilih. Pada grafik ini,
warna segmen bergradasi dari biru ke hijau mengikuti jumlah unit. Dashboard
juga merangkum negara dengan total sales tertinggi serta menampilkan satu
diagram cincin Product Line: sales pada cincin luar dan quantity pada cincin
dalam.
Grafik tren menampilkan satu garis per negara; Australia berwarna oranye dan
Austria ungu. Untuk analisis tersebut, CSV perlu memiliki kolom tanggal, sales,
Product Line, country, dan quantity (quantity diperlukan untuk peringkat jumlah
terjual). Rincian produk menampilkan Product Line dan nama produk jika tersedia.

## Menjalankan aplikasi

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Unggah file CSV untuk menggunakan dashboard. Kolom dikenali otomatis dari nama
header umum, seperti `ORDERDATE`, `SALES`, `COUNTRY`, `PRODUCTLINE`, dan
`QUANTITYORDERED`. Dashboard dapat mengunduh kembali transaksi yang sudah
difilter sebagai CSV.
