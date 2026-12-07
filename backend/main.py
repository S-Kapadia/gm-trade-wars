from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import league

USE_MOCK = True

if USE_MOCK:
    from engine_mock import run_offer, run_respond
else:
    from engine import run_offer, run_respond

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class OfferRequest(BaseModel):
    rival: str
    text: str


class RespondRequest(BaseModel):
    rival: str
    choice: str


@app.get("/league")
def get_league():
    return league.load()


@app.post("/offer")
def post_offer(req: OfferRequest):
    return run_offer(req.rival, req.text)


@app.post("/respond")
def post_respond(req: RespondRequest):
    return run_respond(req.rival, req.choice)


@app.post("/reset")
def post_reset():
    return league.reset()
