from fastapi import FastAPI, File, UploadFile
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000"
    ],  # for dev only, adjust in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/dashboard", response_class=JSONResponse)
async def upload_file(file: UploadFile = File(...)):
    # Process the uploaded file
    data = await file.file()
    df = pd.read_csv(data)

    # storewise sales
    sales_storewise = df.groupby("Store")["Net_Amt"].sum().head(5).reset_index().to_dict("records") # Pie chart

    # gender wise season sales
    gender_season_sales = df.groupby(["Gender", "Season_Period"])["Net_Amt"].sum().head(5).reset_index().to_dict("records") # Bar Chart

    # overall sales chart
    overall_sales = df.groupby("Month")["Net_Amt"].sum().reset_index().to_dict("records") # Line Chart

    return JSONResponse(content={"filename": file.filename, "sales_storewise": sales_storewise, "gender_season_sales": gender_season_sales, "overall_sales": overall_sales})