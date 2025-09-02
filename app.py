from fastapi import FastAPI, UploadFile, File, HTTPException
import tempfile
import os
import tabula
import pandas as pd
from typing import List
import numpy as np

app = FastAPI()


def _clean_and_promote_header(df: pd.DataFrame) -> pd.DataFrame:
    # remove '\r' from all string cells using Series.map (avoid applymap)
    for col in df.columns:
        df[col] = df[col].map(lambda x: x.replace('\r', '') if isinstance(x, str) else x)
    # promote first row to header if there is at least one row
    if len(df) >= 1:
        header = df.iloc[0].tolist()
        df = df[1:].reset_index(drop=True)
        df.columns = header
        # Handle NaN in column names
        df.columns = [str(c) if pd.notna(c) else f"col_{i}" for i, c in enumerate(df.columns)]
    return df


@app.post("/extract")
async def extract_pdf_table(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    # save upload to a temporary file because tabula.read_pdf expects a path
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    try:
        content = await file.read()
        tmp.write(content)
        tmp.flush()
        tmp.close()

        try:
            tables: List[pd.DataFrame] = tabula.read_pdf(tmp.name, pages="all", multiple_tables=True)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to read PDF tables: {e}")

        if not tables:
            return []

        cleaned_tables = []
        for t in tables:
            try:
                cleaned = _clean_and_promote_header(t)
            except Exception:
                # fallback: keep original if cleaning fails
                cleaned = t
            cleaned_tables.append(cleaned)

        # find first table that has a column name containing "color"
        for idx, ct in enumerate(cleaned_tables):
            cols = [str(c).lower() for c in ct.columns]
            if any("color" in c for c in cols):
                # Replace NaN with None for JSON compatibility
                ct = ct.replace({np.nan: None})
                rows = ct.to_dict(orient="records")
                return rows

        return []
    finally:
        try:
            os.unlink(tmp.name)
        except Exception:
            pass


@app.post("/extract-all-table")
async def extract_all_pdf_tables(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    # save upload to a temporary file because tabula.read_pdf expects a path
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    try:
        content = await file.read()
        tmp.write(content)
        tmp.flush()
        tmp.close()

        try:
            tables: List[pd.DataFrame] = tabula.read_pdf(tmp.name, pages="all", multiple_tables=True)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to read PDF tables: {e}")

        if not tables:
            return []

        cleaned_tables = []
        for t in tables:
            try:
                cleaned = _clean_and_promote_header(t)
            except Exception:
                # fallback: keep original if cleaning fails
                cleaned = t
            cleaned_tables.append(cleaned)

        # collect rows from all tables
        all_rows = []
        for ct in cleaned_tables:
            # Replace NaN with None for JSON compatibility
            ct = ct.replace({np.nan: None})
            rows = ct.to_dict(orient="records")
            all_rows.append(rows)

        return all_rows
    finally:
        try:
            os.unlink(tmp.name)
        except Exception:
            pass


@app.get("/")
def index():
    return {"message": "POST a PDF file to /extract to get the table (json) that contains a 'color' column. POST to /extract-all-table to get all tables (json arrays)."}