from fastapi import FastAPI
app = FastAPI(title="CareerPilot AI")

@app.get("/")
def home():
    return {"status": "CareerPilot AI is running"}
