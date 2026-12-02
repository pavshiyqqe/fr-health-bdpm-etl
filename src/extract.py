# **************************************************************************** #
#                                                                              #
#                                                         :::      ::::::::    #
#    extract.py                                         :+:      :+:    :+:    #
#                                                     +:+ +:+         +:+      #
#    By: yyaniv <yyaniv@student.42.fr>              +#+  +:+       +#+         #
#                                                 +#+#+#+#+#+   +#+            #
#    Created: 2026/11/28 07:55:17 by yyaniv            #+#    #+#              #
#    Updated: 2026/12/02 18:24:54 by yyaniv           ###   ########.fr        #
#                                                                              #
# **************************************************************************** #

from pathlib import Path
import pandas as pd
from charset_normalizer import from_bytes

CIS_COLUMNS = [
    "cis",
    "denomination",
    "forme_pharmaceutique",
    "voies_administration",
    "statut_amm",
    "type_procedure",
    "etat_commercialisation",
    "date_amm",
    "statut_bdm",
    "numero_autorisation_eu",
    "titulaires",
    "surveillance_renforcee",
]

CIP_COLUMNS = [
    "cis",
    "cip7",
    "libelle",
    "statut_admin",
    "etat_commercialisation",
    "date_declaration",
    "cip13",
    "agrement_collectivites",
    "taux_remboursement",
    "prix_hors_honoraire",
    "prix_avec_honoraire",
    "honoraire_dispensation",
    "indications_remboursement",
]

COMPO_COLUMNS = [
    "cis",
    "designation_element",
    "code_substance",
    "denomination_substance",
    "dosage",
    "reference_dosage",
    "nature_composant",
    "numero_liaison",
]


def detect_encoding(path: Path, sample_size: int = 200_000) -> str:
    with open(path, "rb") as f:
        sample = f.read(sample_size)
    match = from_bytes(sample).best()
    return match.encoding if match else "cp1252"


def read_bdpm_tsv(path: Path, columns: list[str]) -> pd.DataFrame:
    encoding = detect_encoding(path)
    return pd.read_csv(
        path,
        sep="\t",
        header=None,
        names=columns,
        dtype=str,
        encoding=encoding,
        keep_default_na=False,
    )


def extract_all(raw_dir: Path) -> dict[str, pd.DataFrame]:
    return {
        "cis": read_bdpm_tsv(raw_dir / "CIS_bdpm.txt", CIS_COLUMNS),
        "cip": read_bdpm_tsv(raw_dir / "CIS_CIP_bdpm.txt", CIP_COLUMNS),
        "compo": read_bdpm_tsv(raw_dir / "CIS_COMPO_bdpm.txt", COMPO_COLUMNS),
    }


if __name__ == "__main__":
    tables = extract_all(Path("data/raw"))
    for name, df in tables.items():
        print(f"{name}: {df.shape}")