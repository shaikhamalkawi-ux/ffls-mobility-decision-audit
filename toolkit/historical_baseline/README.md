# Historical R09 reconstruction adapter
The source modules here are copied from the frozen R07 archive. The three metadata JSON files retain only cohort names, date/split summary and selected partitions used by the R09 scripts. They do not contain individual source records. The 13 private prepared inputs are **not** included. The manifest identifies their required paths, byte lengths and SHA-256 digests; hashes identify the frozen prepared CSVs, not provider originals.

To reproduce actual R09 experiments (only with authorized access):
1. Obtain the prepared CSV files from the project owner or regenerate from official provider sources under their terms. Later provider revisions and preprocessing choices may produce different bytes. For exact equality, use authorized frozen versions.
2. Place them under this directory at the manifest paths. From repository root run `python toolkit/historical_baseline/check_inputs.py`. All 13 must match for exact-input reproduction.
3. Install the historical requirements: `python -m pip install -r toolkit/historical_baseline/requirements.txt`.
4. Run the R09 scripts as specified in [R09/README.md](../../R09/README.md), using `--baseline toolkit/historical_baseline`. Do not confuse this with the fully public synthetic test suite.

Provider references: [NESO data portal](https://www.neso.energy/data-portal), [RTE éCO2mix](https://odre.opendatasoft.com/explore/dataset/eco2mix-national-cons-def/), [UCI Bike Sharing](https://archive.ics.uci.edu/dataset/275/bike+sharing+dataset), [Divvy system data](https://divvybikes.com/system-data), [Bluebikes system data](https://bluebikes.com/system-data), [Citi Bike system data](https://citibikenyc.com/system-data), [Indego data](https://www.rideindego.com/about/data/). See [R07 methods and provenance](../../R07/README.md) and [R09 protocol](../../R09/PROTOCOL.md). Respect all original data-use terms; request authorized copies through the repository owner.

The public toolkit examples do not need these inputs and test only the analytical projection, not the historical statistical fits.
