# **************************************************************************** #
#                                                                              #
#                                                         :::      ::::::::    #
#    db.py                                              :+:      :+:    :+:    #
#                                                     +:+ +:+         +:+      #
#    By: yyaniv <yyaniv@student.42.fr>              +#+  +:+       +#+         #
#                                                 +#+#+#+#+#+   +#+            #
#    Created: 2026/12/02 14:29:15 by yyaniv            #+#    #+#              #
#    Updated: 2026/12/02 18:55:49 by yyaniv           ###   ########.fr        #
#                                                                              #
# **************************************************************************** #

import os
from sqlalchemy import (
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    Text,
    create_engine,
)
from sqlalchemy.engine import Engine

DEFAULT_DB_URL = "sqlite:///bdpm.db"

metadata = MetaData()

drugs = Table(
    "drugs",
    metadata,
    Column("cis", String(16), primary_key=True),
    Column("denomination", Text, nullable=False),
    Column("forme_pharmaceutique", String(255)),
    Column("voies_administration", Text),
    Column("statut_amm", String(128)),
    Column("type_procedure", String(128)),
    Column("etat_commercialisation", String(128)),
    Column("date_amm", Date),
    Column("statut_bdm", String(128)),
    Column("numero_autorisation_eu", String(128)),
    Column("surveillance_renforcee", String(16)),
)

drug_titulaires = Table(
    "drug_titulaires",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("cis", String(16), ForeignKey("drugs.cis"), nullable=False, index=True),
    Column("titulaire", String(255), nullable=False),
)

presentations = Table(
    "presentations",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("cis", String(16), ForeignKey("drugs.cis"), nullable=False, index=True),
    Column("cip7", String(16)),
    Column("libelle", Text),
    Column("statut_admin", String(128)),
    Column("etat_commercialisation", String(128)),
    Column("date_declaration", Date),
    Column("cip13", String(16)),
    Column("agrement_collectivites", String(16)),
    Column("taux_remboursement", String(64)),
    Column("prix_hors_honoraire", Numeric(10, 2)),
    Column("prix_avec_honoraire", Numeric(10, 2)),
    Column("honoraire_dispensation", Numeric(10, 2)),
    Column("indications_remboursement", Text),
)

compositions = Table(
    "compositions",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("cis", String(16), ForeignKey("drugs.cis"), nullable=False, index=True),
    Column("designation_element", String(255)),
    Column("code_substance", String(32)),
    Column("denomination_substance", Text),
    Column("dosage", String(255)),
    Column("reference_dosage", String(255)),
    Column("nature_composant", String(16)),
    Column("numero_liaison", String(16)),
)

etl_runs = Table(
    "etl_runs",
    metadata,
    Column("run_id", Integer, primary_key=True, autoincrement=True),
    Column("started_at", DateTime, nullable=False),
    Column("finished_at", DateTime, nullable=False),
    Column("status", String(32), nullable=False),
    Column("rows_read", Integer, nullable=False),
    Column("rows_loaded", Integer, nullable=False),
    Column("rows_rejected", Integer, nullable=False),
)

rejects = Table(
    "rejects",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("run_id", Integer, ForeignKey("etl_runs.run_id"), nullable=False),
    Column("table_name", String(64), nullable=False),
    Column("record_key", String(128)),
    Column("reason", String(128), nullable=False),
)


def get_engine(db_url: str | None = None) -> Engine:
    url = db_url or os.getenv("DATABASE_URL", DEFAULT_DB_URL)
    return create_engine(url, future=True)


def init_db(engine: Engine) -> None:
    metadata.create_all(engine)