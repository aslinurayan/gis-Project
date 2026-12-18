# Hosting the app and archiving the code

## 1. Streamlit Community Cloud (recommended, free)

1. Make the GitHub repository public (the brief asks for a public repository)
   after running `python -m src.check_public_data`.
2. Make sure `models/` and `outputs/` from the real training run and the
   `data/processed/` files are committed. Otherwise the hosted app starts in
   DEMO MODE with synthetic data.
3. Go to share.streamlit.io, sign in with GitHub and choose **Create app**.
4. Repository: this repository; branch: `main`; main file path:
   `app/streamlit_app.py`; Python version: 3.11 or newer.
5. Deploy. `requirements.txt` is installed automatically. Copy the app link
   into the README and the report.

Notes: the free tier has about 1 GB of memory, which is enough for a
Parquet grid of under one million cells. If the app sleeps after a period of
no use, it wakes up when it is opened.

## 2. Hugging Face Spaces (alternative)

Create a Space with the **Streamlit** SDK, push this repository to it, and set
`app_file: app/streamlit_app.py` in the Space README header.

## 3. Zenodo DOI

1. Sign in to zenodo.org with GitHub and open **GitHub** in the account menu.
2. Switch the repository on (it must be public).
3. On GitHub, create a release (for example `v1.0.0`, "Final project
   submission"). Zenodo archives it and gives it a DOI.
4. Copy the DOI badge into the README and cite the DOI in the report.
5. Optionally add a `CITATION.cff` (included) so GitHub and Zenodo show the
   right authors.

## 4. Before the final release

- [ ] Real `data/processed/` files in place and `DATA_MODE = "real"` in `src/config.py`
- [ ] Ahmet's surname and student number in `src/config.py` and `CITATION.cff`
- [ ] Full training run (`python -m src.train_models`, `src.explain`, `src.value_map`)
- [ ] `pytest` passes and `python -m src.check_public_data` prints OK
- [ ] `models/` and `outputs/` committed
- [ ] App link and DOI badge added to the README
