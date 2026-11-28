from urllib.parse import urlparse

import duckdb

from coleta.config import ConfigS3


def conectar(config: ConfigS3 | None) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    if config is None:
        return con
    con.sql("INSTALL httpfs")
    con.sql("LOAD httpfs")
    endpoint = urlparse(config.endpoint)
    con.sql(f"SET s3_endpoint = '{endpoint.netloc}'")
    con.sql(f"SET s3_use_ssl = {'true' if endpoint.scheme == 'https' else 'false'}")
    con.sql("SET s3_url_style = 'path'")
    con.sql(f"SET s3_region = '{config.region}'")
    con.sql(f"SET s3_access_key_id = '{config.access_key}'")
    con.sql(f"SET s3_secret_access_key = '{config.secret_key}'")
    return con
