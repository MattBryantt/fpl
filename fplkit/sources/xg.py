from __future__ import annotations

import pandas as pd

from ..config import PENALTY_GOAL_SHARE
from . import fpl_api, history
from .understat import team_rates  # noqa: F401

COLUMNS = ["us_id", "us_name", "us_team", "us_minutes", "npxG", "xA", "position"]


def player_stats(season: str, force_refresh: bool = False) -> pd.DataFrame:
    if int(season) == fpl_api.season_start_year(force_refresh):
        df = fpl_api.players(force_refresh)
        raw = pd.DataFrame({
            "us_id": df["code"], "us_name": df["full_name"], "us_team": df["team"],
            "us_minutes": df["minutes"], "xG": df["expected_goals"],
            "xA": df["expected_assists"], "position": df["pos"]})
    else:
        folder = f"{history.BASE}/{history.season_folder(int(season))}"
        players = history._cached_csv("history", f"{folder}/players_raw.csv", force_refresh)
        teams = history._cached_csv("history", f"{folder}/teams.csv", force_refresh)
        raw = pd.DataFrame({
            "us_id": players["code"],
            "us_name": (players["first_name"] + " " + players["second_name"]).str.strip(),
            "us_team": players["team"].map(dict(zip(teams["id"], teams["name"]))),
            "us_minutes": players["minutes"], "xG": players["expected_goals"],
            "xA": players["expected_assists"], "position": players["element_type"]})

    df = raw.copy()
    for column in ["us_minutes", "xG", "xA"]:
        df[column] = pd.to_numeric(df[column], errors="coerce").fillna(0.0)
    df["npxG"] = df["xG"] * (1 - PENALTY_GOAL_SHARE)
    df["xGChain"] = df["shots"] = df["key_passes"] = 0.0

    per90 = df["us_minutes"].replace(0, pd.NA) / 90.0
    for source, target in [("npxG", "npxg_per90"), ("xA", "xa_per90"),
                           ("xGChain", "xgchain_per90"), ("shots", "shots_per90"),
                           ("key_passes", "key_passes_per90")]:
        df[target] = (df[source] / per90).fillna(0.0)

    df["us_team_list"] = df["us_team"].map(lambda team: [team] if isinstance(team, str) else [])
    df["moved_clubs"] = False
    return df.drop(columns="xG")
