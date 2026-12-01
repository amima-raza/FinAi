# Public datasets used by FINAI

## 1. Online Labour Index (OLI): `oli_daily_2024-09-02.csv`
* **Type:** real data.
* **What it measures:** an index of new and filled projects on large online freelancing platforms (daily).
  It measures **demand for freelance work**, not anyone's earnings.
* **Authors / citation:** Kässi, Otto; Hadley, Charlie; Lehdonvirta, Vili. *Online Labour Index: Measuring the
  Online Gig Economy for Policy and Research.* figshare. Dataset. https://doi.org/10.6084/m9.figshare.3761562.v3042
* **Licence:** CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)
* **Original file:** `OLIdata_2024-09-02.txt` from https://ndownloader.figshare.com/files/48931036 (renamed, content unchanged).
* **Changes made by FINAI:** daily "Total / new" values are averaged per month; the incomplete month August 2024 is dropped.
* **Coverage:** 3 May 2016 to 19 August 2024. It is not current.

## 2. BLS Consumer Expenditure Survey 2025, Table 1904: `bls_cex_occupation_2025.xlsx`
* **Type:** real survey data from the U.S. Bureau of Labor Statistics (U.S. government publication).
* **What it measures:** average annual spending and income by occupation of the household reference person,
  including a **Self-employed workers** column.
* **Source:** https://www.bls.gov/cex/tables/calendar-year/mean-item-share-average-standard-error/reference-person-occupation-2025.xlsx
* **Limits:** U.S. households (not individuals, not Pakistan). "Self-employed" includes business owners and farmers,
  not only freelancers. Use it as a rough benchmark of spending **shares** only.
