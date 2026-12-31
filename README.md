# Formula Car Strategy

Lap comparison and tyre stint pace analysis. Data: OpenF1 (unofficial; check its terms) and a synthetic demo.

## Setup (once)

    pip install -r backend/requirements.txt
    pip install -r frontend/requirements.txt

## Build the tyre model (once, from `backend`)

    python build_tyre_data.py 2025
    python train_tyres.py
    python -m pytest tests

## Run (two terminals)

    cd backend
    python -m uvicorn main:app --reload

    cd frontend
    python -m streamlit run app.py

## Documents
- `backend/DATA.md`: data fields and cleaning rules
- `backend/MODULE1.md`: model results, failure cases and limits