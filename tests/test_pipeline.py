from datetime import date, datetime, timezone
from decimal import Decimal
import pandas as pd
from sqlalchemy import create_engine, select, func

from src.db import drugs, etl_runs
from src.load import load_all
from src.quality import run_quality_checks
from src.transform import build_titulaires, parse_date, parse_decimal, transform_all


def test_parse_decimal_standard_and_thousands():
    assert parse_decimal("24,34") == Decimal("24.34")
    assert parse_decimal("1,466,29") == Decimal("1466.29")
    assert parse_decimal(" 7,518,58 ") == Decimal("7518.58")
    assert parse_decimal("") is None
    assert parse_decimal("invalid") is None


def test_parse_date_valid_and_edge_cases():
    assert parse_date("12/03/1998") == date(1998, 3, 12)
    assert parse_date("") is None
    assert parse_date("31/02/2020") is None
    assert parse_date("not-a-date") is None


def test_build_titulaires_splits_semicolons():
    df = pd.DataFrame(
        [
            {"cis": "60000001", "titulaires": " PFIZER ; SANOFI "},
            {"cis": "60000002", "titulaires": ""},
        ]
    )
    res = build_titulaires(df)
    assert len(res) == 2
    assert set(res["titulaire"]) == {"PFIZER", "SANOFI"}


def test_quality_rejects_bad_rows():
    raw = {
        "cis": pd.DataFrame(
            [
                {
                    "cis": "100",
                    "denomination": "Drug A",
                    "forme_pharmaceutique": "comprimé",
                    "voies_administration": "orale",
                    "statut_amm": "active",
                    "type_procedure": "nat",
                    "etat_commercialisation": "ok",
                    "date_amm": "12/03/1998",
                    "statut_bdm": "",
                    "numero_autorisation_eu": "",
                    "titulaires": "LAB A",
                    "surveillance_renforcee": "Non",
                },
                {
                    "cis": "",
                    "denomination": "Empty CIS",
                    "forme_pharmaceutique": "comprimé",
                    "voies_administration": "orale",
                    "statut_amm": "active",
                    "type_procedure": "nat",
                    "etat_commercialisation": "ok",
                    "date_amm": "12/03/1998",
                    "statut_bdm": "",
                    "numero_autorisation_eu": "",
                    "titulaires": "LAB B",
                    "surveillance_renforcee": "Non",
                },
                {
                    "cis": "100",
                    "denomination": "Duplicate CIS",
                    "forme_pharmaceutique": "comprimé",
                    "voies_administration": "orale",
                    "statut_amm": "active",
                    "type_procedure": "nat",
                    "etat_commercialisation": "ok",
                    "date_amm": "12/03/1998",
                    "statut_bdm": "",
                    "numero_autorisation_eu": "",
                    "titulaires": "LAB A",
                    "surveillance_renforcee": "Non",
                },
            ]
        ),
        "cip": pd.DataFrame(
            [
                {
                    "cis": "100",
                    "cip7": "111",
                    "libelle": "Box 30",
                    "statut_admin": "active",
                    "etat_commercialisation": "ok",
                    "date_declaration": "01/01/2020",
                    "cip13": "34009111",
                    "agrement_collectivites": "oui",
                    "taux_remboursement": "65%",
                    "prix_hors_honoraire": "10,00",
                    "prix_avec_honoraire": "-5,00",
                    "honoraire_dispensation": "1,02",
                    "indications_remboursement": "",
                },
                {
                    "cis": "999",
                    "cip7": "222",
                    "libelle": "Orphan",
                    "statut_admin": "active",
                    "etat_commercialisation": "ok",
                    "date_declaration": "01/01/2020",
                    "cip13": "34009222",
                    "agrement_collectivites": "oui",
                    "taux_remboursement": "65%",
                    "prix_hors_honoraire": "10,00",
                    "prix_avec_honoraire": "11,02",
                    "honoraire_dispensation": "1,02",
                    "indications_remboursement": "",
                },
            ]
        ),
        "compo": pd.DataFrame(
            columns=[
                "cis",
                "designation_element",
                "code_substance",
                "denomination_substance",
                "dosage",
                "reference_dosage",
                "nature_composant",
                "numero_liaison",
            ]
        ),
    }

    transformed = transform_all(raw)
    clean, rejects = run_quality_checks(transformed)

    assert len(clean["cis"]) == 1
    assert len(clean["cip"]) == 0
    assert set(rejects["reason"]) == {
        "empty_cis",
        "duplicate_cis",
        "invalid_or_negative_price",
        "orphan_cis",
    }


def test_load_is_idempotent():
    engine = create_engine("sqlite:///:memory:", future=True)
    clean = {
        "cis": pd.DataFrame(
            [
                {
                    "cis": "100",
                    "denomination": "Drug A",
                    "forme_pharmaceutique": "comprimé",
                    "voies_administration": "orale",
                    "statut_amm": "active",
                    "type_procedure": "nat",
                    "etat_commercialisation": "ok",
                    "date_amm": date(1998, 3, 12),
                    "statut_bdm": "",
                    "numero_autorisation_eu": "",
                    "surveillance_renforcee": "Non",
                }
            ]
        ),
        "titulaires": pd.DataFrame([{"cis": "100", "titulaire": "LAB A"}]),
        "cip": pd.DataFrame(
            columns=[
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
        ),
        "compo": pd.DataFrame(
            columns=[
                "cis",
                "designation_element",
                "code_substance",
                "denomination_substance",
                "dosage",
                "reference_dosage",
                "nature_composant",
                "numero_liaison",
            ]
        ),
    }
    rejects_df = pd.DataFrame(columns=["table_name", "record_key", "reason"])
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    load_all(engine, clean, rejects_df, rows_read=1, started_at=now)
    load_all(engine, clean, rejects_df, rows_read=1, started_at=now)

    with engine.connect() as conn:
        drug_count = conn.execute(select(func.count()).select_from(drugs)).scalar()
        run_count = conn.execute(select(func.count()).select_from(etl_runs)).scalar()

    assert drug_count == 1
    assert run_count == 2