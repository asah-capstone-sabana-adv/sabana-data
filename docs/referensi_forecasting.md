# Referensi Metode Peramalan

Rujukan untuk keputusan metode di `notebooks/03_forecasting_peramalan_mingguan.ipynb`. DOI dicek ke Crossref pada 2 Desember 2026.

| Keputusan di notebook | Rujukan |
|---|---|
| Holdout ex-ante: fitur yang baru diketahui setelah pekan berjalan diisi nilai yang tersedia saat meramal | Hyndman dan Athanasopoulos, bab 7 |
| Pembagian data berdasarkan waktu dan evaluasi rolling-origin | Tashman (2000) |
| MASE, galat relatif terhadap seasonal naive | Hyndman dan Koehler (2006) |
| Uji beda akurasi dua ramalan | Diebold dan Mariano (1995) |
| Koreksi sampel kecil uji Diebold-Mariano | Harvey, Leybourne, dan Newbold (1997) |
| Regresi Huber yang tahan terhadap pekan ekstrem | Huber (1964) |

## Daftar pustaka

1. Hyndman, R. J., dan Athanasopoulos, G. *Forecasting: Principles and Practice* (edisi ke-3). OTexts. Bab 7, "Time series regression models", bagian ex-ante versus ex-post forecasts. https://otexts.com/fpp3/forecasting-regression.html
2. Tashman, L. J. (2000). Out-of-sample tests of forecasting accuracy: an analysis and review. *International Journal of Forecasting*, 16(4), 437-450. https://doi.org/10.1016/S0169-2070(00)00065-0
3. Hyndman, R. J., dan Koehler, A. B. (2006). Another look at measures of forecast accuracy. *International Journal of Forecasting*, 22(4), 679-688. https://doi.org/10.1016/j.ijforecast.2006.03.001
4. Diebold, F. X., dan Mariano, R. S. (1995). Comparing predictive accuracy. *Journal of Business & Economic Statistics*, 13(3), 253-263. https://doi.org/10.1080/07350015.1995.10524599
5. Harvey, D., Leybourne, S., dan Newbold, P. (1997). Testing the equality of prediction mean squared errors. *International Journal of Forecasting*, 13(2), 281-291. https://doi.org/10.1016/S0169-2070(96)00719-4
6. Huber, P. J. (1964). Robust estimation of a location parameter. *The Annals of Mathematical Statistics*, 35(1), 73-101. https://doi.org/10.1214/aoms/1177703732

Implementasi koreksi Harvey, Leybourne, dan Newbold mengikuti rumus pada makalah aslinya dan sama dengan `statsmodels.tsa.stattools.diebold_mariano_test(..., harvey_adj=True)`.
