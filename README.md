# Chromosome 2 — Where two became one

A standalone interactive study of the evidence for ancestral chromosome fusion in human chromosome 2. Compare actual reference DNA at a chromosome tip and across an internal junction, inspect the opposite repeat orientations, and reverse-complement an observed motif. [Open the interactive study](https://brandonfhuang.com/projects/play/chromosome-2/).

## Run

Open `index.html` in a browser, or serve this directory with `python3 -m http.server 8000`. No runtime packages, API keys, or network requests are required to read or interact with the evidence. External reference links are optional.

## Rebuild and verify

```sh
python3 tools/build.py
python3 tools/check.py index.html
```

The build uses Python's standard library; the checks also require Node.js. The checks verify the exact pinned Git blob, both sequence SHA-256 hashes, rendered bases and positions, plain-text sequence, downloadable JSON, deterministic HTML and JavaScript callback behavior in a DOM model. The included GitHub Actions workflow runs the same checks on pushes and pull requests.

## Reference provenance

- T2T-CHM13v2.0 (UCSC `hs1`), chromosome `NC_060926.1`, assembly `GCF_009914755.1`.
- [Pinned DNA snapshot](https://github.com/bomberJV/chromosome-2/blob/fbea047656cf2156b0e46dabf9a9d71b947b8b41/data/dna.json), Git blob `7513de1eceecfa14a54202832a2511375c2089bc`.
- Original retrieval date: 2026-11-24. The unchanged JSON is in `data/dna.json`.
- Tip: zero-based `[0,180)`; display `chr2:1–180`.
- Fusion window: zero-based `[114027538,114027778)`; display `chr2:114,027,539–114,027,778`.
- Repeat-array boundary: between one-based positions 114,027,658 and 114,027,659; not asserted to be the exact historical breakpoint.
- Papers: [IJdo et al. (1991)](https://pmc.ncbi.nlm.nih.gov/articles/PMC52649/), [Fan et al. (2002)](https://pmc.ncbi.nlm.nih.gov/articles/PMC187548/), [Yang et al.](https://doi.org/10.1016/j.xgen.2025.101079).

`python3 tools/fetch_reference.py candidate.json` optionally fetches a new candidate directly from UCSC for review. It compares the retrieved hashes with the pinned record and refuses to replace the reviewed file. Updating the approved snapshot requires explicitly reviewing it, updating the build's expected Git blob, and rerunning the checks. No live refresh was performed for this packaging step.

## Scope

This study uses reference sequence from T2T-CHM13v2.0. The chromosome comparison is schematic. The cited publications and reference data retain their respective terms. No license has been chosen for the original code.
