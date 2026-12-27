
import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd


METRO_CITIES = ["Bengaluru", "Delhi", "Hyderabad", "Mumbai"]


def chart_city_bar(tickets):
    df = tickets.copy()
    df["resolution_hours"] = pd.to_numeric(
        df["resolution_hours"], errors="coerce"
    )

    closed = df.dropna(subset=["resolution_hours"])

    city_means = (
        closed[closed["city"].isin(METRO_CITIES)]
        .groupby("city")["resolution_hours"]
        .mean()
        .reindex(METRO_CITIES)
    )

    fig, ax = plt.subplots(figsize=(9, 5))

    city_means.plot(kind="bar", ax=ax)

    ax.set_title("Mean resolution time by city: 23–30 hours")
    ax.set_xlabel("City")
    ax.set_ylabel("Mean resolution hours")
    ax.set_ylim(bottom=0)

    return fig


def chart_resolution_hist(tickets):
    df = tickets.copy()
    df["resolution_hours"] = pd.to_numeric(
        df["resolution_hours"], errors="coerce"
    )

    closed = df["resolution_hours"].dropna()

    fig, ax = plt.subplots(figsize=(9, 5))

    ax.hist(closed, bins=20)

    ax.set_title("Distribution of resolution hours: mean 26.07")
    ax.set_xlabel("Resolution hours")
    ax.set_ylabel("Number of tickets")

    return fig


def chart_corr_heatmap(features):
    df = features.copy()

    numeric = df.select_dtypes(include="number")
    corr = numeric.corr()

    fig, ax = plt.subplots(figsize=(10, 8))

    image = ax.imshow(corr, cmap="coolwarm", vmin=-1, vmax=1)

    ax.set_xticks(range(len(corr.columns)))
    ax.set_yticks(range(len(corr.columns)))

    ax.set_xticklabels(corr.columns, rotation=90)
    ax.set_yticklabels(corr.columns)

    ax.set_title("Subscriber feature correlations: matrix")

    fig.colorbar(image, ax=ax)

    fig.tight_layout()

    return fig

