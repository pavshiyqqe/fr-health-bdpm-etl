# **************************************************************************** #
#                                                                              #
#                                                         :::      ::::::::    #
#    transform.py                                       :+:      :+:    :+:    #
#                                                     +:+ +:+         +:+      #
#    By: yyaniv <yyaniv@student.42.fr>              +#+  +:+       +#+         #
#                                                 +#+#+#+#+#+   +#+            #
#    Created: 2026/12/01 05:19:24 by yyaniv            #+#    #+#              #
#    Updated: 2026/12/02 18:52:53 by yyaniv           ###   ########.fr        #
#                                                                              #
# **************************************************************************** #

from datetime import datetime, date
from decimal import Decimal, InvalidOperation
import pandas as pd


def parse_decimal(value: str) -> Decimal | None:
    cleaned = value.strip().replace(" ", "")
    if not cleaned:
        return None
    if "," in cleaned:
        parts = cleaned.split(",")
        if len(parts) > 2:
            cleaned = "".join(parts[:-1]) + "." + parts[-1]
        else:
            cleaned = cleaned.replace(",", ".")
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def parse_date(value: str) -> date | None:
    cleaned = value.strip()
    if not cleaned:
        return None
    try:
        return datetime.strptime(cleaned, "%d/%m/%Y").date()
    except ValueError:
        return None


def strip_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for col in df.columns:
        df[col] = df[col].str.strip()
    return df


def build_titulaires(df_cis: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for cis, raw_titulaires in zip(df_cis["cis"], df_cis["titulaires"]):
        if not raw_titulaires:
            continue
        for item in raw_titulaires.split(";"):
            name = item.strip()
            if name:
                rows.append({"cis": cis, "titulaire": name})
    return pd.DataFrame(rows, columns=["cis", "titulaire"]).drop_duplicates()


def transform_cis(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = strip_dataframe(df)
    df_titulaires = build_titulaires(df)
    df["date_amm_raw"] = df["date_amm"]
    df["date_amm"] = df["date_amm"].apply(parse_date)
    df = df.drop(columns=["titulaires"])
    return df, df_titulaires


def transform_cip(df: pd.DataFrame) -> pd.DataFrame:
    df = strip_dataframe(df)
    df["date_declaration_raw"] = df["date_declaration"]
    df["date_declaration"] = df["date_declaration"].apply(parse_date)

    for col in ["prix_hors_honoraire", "prix_avec_honoraire", "honoraire_dispensation"]:
        df[f"{col}_raw"] = df[col]
        df[col] = df[col].apply(parse_decimal)
    return df


def transform_compo(df: pd.DataFrame) -> pd.DataFrame:
    return strip_dataframe(df)


def transform_all(tables: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    df_cis, df_titulaires = transform_cis(tables["cis"])
    return {
        "cis": df_cis,
        "titulaires": df_titulaires,
        "cip": transform_cip(tables["cip"]),
        "compo": transform_compo(tables["compo"]),
    }


if __name__ == "__main__":
    from pathlib import Path
    from extract import extract_all

    raw = extract_all(Path("data/raw"))
    clean = transform_all(raw)
    for name, df in clean.items():
        print(f"{name}: {df.shape}")
    print("\nSample titulaires:")
    print(clean["titulaires"].head(3))
    print("\nSample prices:")
    print(clean["cip"][["cis", "cip7", "prix_avec_honoraire"]].dropna().head(3))