# Documentary Source and Covert Network Structure: The Epstein Files

Zola Redman Racklin, University of Chicago (MACSS), Social Network Analysis, Fall 2026

## Research question

To what extent does the type of documentary source shape the reconstructed structure of a covert network?

The project builds five co-occurrence networks from the Epstein documents indexed by EpsteinExposed, one per document type (correspondence, financial, court, testimony, law enforcement), and compares them as layers of a multiplex network.

## Repository contents

| Path | What it is |
|---|---|
| `scripts/pull_data.py` | Step 1: downloads the full EpsteinExposed export through the API |
| `scripts/prep_data.py` | Step 2: reclassifies documents, flags copies, merges duplicate people, builds node and edge lists |
| `scripts/prep_data.ipynb` | Notebook version of step 2 |
| `scripts/layer_map.csv` | Maps the platform's categories to the five document types |
| `scripts/person_merges.csv` | Duplicate person records that were merged |
| `R/EDA.Rmd` | Part 1: exploratory data analysis |
| `R/analysis.Rmd` | Part 2: structural (multiplex) analysis |
| `data/processed/` | Node, edge, person and link files used in R |
| `checks/` | Lists of reclassified documents and removed copies, for checking the cleaning steps |
| `requirements.txt` | Python packages |

## Data not included

The raw export (`data/raw/`) and `data/processed/documents.csv` are too large for GitHub. Both can be rebuilt with the scripts below. The export used here is the November 30, 2026 build; its checksum is recorded in `data/raw/export_version.json`.

## How to reproduce

1. Get an API key from EpsteinExposed and save it as an environment variable (never in the code):
   ```
   export EE_API_KEY="your-key-here"
   ```
2. Install the Python packages:
   ```
   pip install -r requirements.txt
   ```
3. Run the scripts in order from the project folder:
   ```
   python scripts/pull_data.py
   python scripts/prep_data.py
   ```
4. Open `SNA-Epstein.Rproj` in RStudio and knit `R/EDA.Rmd`, then `R/analysis.Rmd`.
   R packages: tidyverse, igraph, ggraph, here, gt, sna, multinet.

## Note on the data

Ties mean two people were named in the same document, not that they had a relationship. Names in the documents include victims and bystanders as well as members of the network.
