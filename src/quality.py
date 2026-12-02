# **************************************************************************** #
#                                                                              #
#                                                         :::      ::::::::    #
#    quality.py                                         :+:      :+:    :+:    #
#                                                     +:+ +:+         +:+      #
#    By: yyaniv <yyaniv@student.42.fr>              +#+  +:+       +#+         #
#                                                 +#+#+#+#+#+   +#+            #
#    Created: 2026/12/02 11:08:57 by yyaniv            #+#    #+#              #
#    Updated: 2026/12/02 18:52:30 by yyaniv           ###   ########.fr        #
#                                                                              #
# **************************************************************************** #

import pandas as pd


def _reject_rows(
    df: pd.DataFrame, mask: pd.Series, table_name: str, reason: str
) -> list[dict]:
    bad = df[mask]
    if bad.empty:
        return []
    records = []
    for _, row in bad.iterrows():
        key = row["cis"]
        if "cip7" in bad.columns and row["cip7"]:
            key = f"{key}|{row['cip7']}"
        records.append(
            {
                "table_name": table_name,
                "record_key": key,
                "reason": reason,
            }
        )
    return records


def validate_cis(df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    rejects = []

    empty_cis = df["cis"] == ""
    rejects.extend(_reject_rows(df, empty_cis, "cis", "empty_cis"))

    dup_cis = (~empty_cis) & df["cis"].duplicated(keep="first")
    rejects.extend(_reject_rows(df, dup_cis, "cis", "duplicate_cis"))

    bad_date = (df["date_amm_raw"] != "") & (df["date_amm"].isna())
    rejects.extend(_reject_rows(df, bad_date, "cis", "invalid_date_amm"))

    bad_mask = empty_cis | dup_cis | bad_date
    clean = df[~bad_mask].drop(columns=["date_amm_raw"]).reset_index(drop=True)
    return clean, rejects


def validate_cip(
    df: pd.DataFrame, valid_cis: set[str]
) -> tuple[pd.DataFrame, list[dict]]:
    rejects = []

    orphan = ~df["cis"].isin(valid_cis)
    rejects.extend(_reject_rows(df, orphan, "cip", "orphan_cis"))

    bad_date = (df["date_declaration_raw"] != "") & (df["date_declaration"].isna())
    rejects.extend(_reject_rows(df, bad_date, "cip", "invalid_date_declaration"))

    price_cols = ["prix_hors_honoraire", "prix_avec_honoraire", "honoraire_dispensation"]
    bad_price = pd.Series(False, index=df.index)
    for col in price_cols:
        unparseable = (df[f"{col}_raw"] != "") & (df[col].isna())
        negative = df[col].apply(lambda x: x is not None and x < 0)
        bad_price = bad_price | unparseable | negative

    rejects.extend(_reject_rows(df, bad_price, "cip", "invalid_or_negative_price"))

    bad_mask = orphan | bad_date | bad_price
    drop_cols = ["date_declaration_raw"] + [f"{c}_raw" for c in price_cols]
    clean = df[~bad_mask].drop(columns=drop_cols).reset_index(drop=True)
    return clean, rejects


def validate_child_table(
    df: pd.DataFrame, valid_cis: set[str], table_name: str
) -> tuple[pd.DataFrame, list[dict]]:
    orphan = ~df["cis"].isin(valid_cis)
    rejects = _reject_rows(df, orphan, table_name, "orphan_cis")
    clean = df[~orphan].reset_index(drop=True)
    return clean, rejects


def run_quality_checks(
    tables: dict[str, pd.DataFrame],
) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    all_rejects: list[dict] = []

    clean_cis, r_cis = validate_cis(tables["cis"])
    all_rejects.extend(r_cis)

    valid_cis = set(clean_cis["cis"])

    clean_cip, r_cip = validate_cip(tables["cip"], valid_cis)
    all_rejects.extend(r_cip)

    clean_titulaires, r_tit = validate_child_table(
        tables["titulaires"], valid_cis, "titulaires"
    )
    all_rejects.extend(r_tit)

    clean_compo, r_compo = validate_child_table(
        tables["compo"], valid_cis, "compo"
    )
    all_rejects.extend(r_compo)

    df_rejects = pd.DataFrame(
        all_rejects, columns=["table_name", "record_key", "reason"]
    )
    clean_tables = {
        "cis": clean_cis,
        "titulaires": clean_titulaires,
        "cip": clean_cip,
        "compo": clean_compo,
    }
    return clean_tables, df_rejects


if __name__ == "__main__":
    from pathlib import Path
    from extract import extract_all
    from transform import transform_all

    raw = extract_all(Path("data/raw"))
    transformed = transform_all(raw)
    clean, rejects = run_quality_checks(transformed)

    for name, df in clean.items():
        print(f"clean {name}: {df.shape}")
    print(f"rejects: {rejects.shape}")
    if not rejects.empty:
        print(rejects["reason"].value_counts())