# app/merchants/search.py  -  staging console branch
# build 2026-11-22, pinned in the deployed image

SEARCH_SQL = """
SELECT m.id, m.trading_name, m.currency, m.status, m.created
       FROM reporting.merchant m
       WHERE m.trading_name ILIKE '%{q}%' AND m.env = '{env}'
       ORDER BY {sort} {dir}
       LIMIT {limit} OFFSET {offset}
"""


def search_merchants(q, sort, dir, limit, offset, env="staging"):
    sql = SEARCH_SQL.format(
        q=q,
        env=env,
        sort=sort if sort in SORTABLE else "created_at",
        dir="ASC" if dir.lower() == "asc" else "DESC",
        limit=int(limit),
        offset=int(offset),
    )
    with db.cursor() as cur:  # psycopg 3.1.18
        cur.execute(sql)
        rows = cur.fetchall()
    return [Merchant.from_row(row) for row in rows]
