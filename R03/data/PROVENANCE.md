Source: UCI Bike Sharing (Hadi Fanaee-T, 2013), DOI 10.24432/C5W894.
Official archive: https://archive.ics.uci.edu/static/public/275/bike+sharing+dataset.zip
Retrieved 2026-12-25 (UAE date). Archive SHA-256: b70182d0d0508e9abbb79306ce5c0cec34869000f8220175ac83d11dbe845401.
day.csv SHA-256: a6bcf826782d3c0fbfdcbeead17cd0884185a0dafe8ff10cd48a874ee7ba18be.
731 daily observations; 2011-01-01 to 2012-12-31. Dataset license CC BY 4.0.
Original source records are unchanged. Weekly aggregate artifacts are computed by code/audit.py.

## R02 independent source
City of Chicago official Divvy historical trip data, eight quarterly archives spanning 2018–2019: https://divvybikes.com/system-data. Provider index https://divvy-tripdata.s3.amazonaws.com/index.html. Terms https://divvybikes.com/data-license-agreement. The manifest lists exact artifact hashes, bytes, class counts and URLs. Derived daily counts are for the non-commercial FFLS study; raw trip records are not redistributed. The code checks within-archive unique IDs, date coverage and class vocabulary. Total source rows 7,421,086.

## R03 independent source
Official Hubway monthly archives (2016–2017), Bluebikes: https://bluebikes.com/system-data; archive index https://s3.amazonaws.com/hubway-data/index.html; terms https://bluebikes.com/data-license-agreement. All 24 archives and hashes are recorded in boston_manifest.json. Total 2,549,977 observed trips; 731 distinct local dates. Source lacks trip IDs. Only date and membership class are aggregated. No individual trip records are republished. Derived observations are analytical research evidence; original source terms apply.
