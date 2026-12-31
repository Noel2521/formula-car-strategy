import io

import pandas as pd
from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from src.analysis import analyse
from src.demo import demo_data
from src.tyres.api import router as tyres

app = FastAPI(title="Lap Delta API")
app.include_router(tyres)


@app.post("/analyse")
def run(file: UploadFile | None = File(None),
        ref: int | None = Form(None), cmp: int | None = Form(None)):
    try:
        data = pd.read_csv(io.BytesIO(file.file.read())) if file else demo_data()
        return analyse(data, ref, cmp)
    except (ValueError, KeyError) as err:
        raise HTTPException(422, str(err))
