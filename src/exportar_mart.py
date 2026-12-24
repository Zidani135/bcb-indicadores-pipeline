from pathlib import Path

import duckdb

BANCO = Path("data/bcb.duckdb")
SAIDA = Path("data/mart_indicadores_mensal.csv")


def exportar() -> None:
    con = duckdb.connect(str(BANCO), read_only=True)
    con.execute(
        f"""
        COPY (
            SELECT *
            FROM mart_indicadores_mensal
            ORDER BY mes
        ) TO '{SAIDA.as_posix()}' (HEADER, DELIMITER ',')
        """
    )
    con.close()
    print(f"Mart exportado para {SAIDA}")


if __name__ == "__main__":
    exportar()