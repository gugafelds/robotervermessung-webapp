import sys
import asyncio
from plot import plot

sys.path.append(
    r"c:\Users\muell\Desktop\Arbeit\Robotervermessung\robotervermessung-webapp\backend"
)
from scripts.similarity_gen.similarity_search import search_similar
from app.database import get_db_pool, db

traj = [
    {"x_cmd": 1150.548, "y_cmd": -9.187359, "z_cmd": 1111.452},
    {"x_cmd": 1083.5, "y_cmd": -229.5, "z_cmd": 1276},
    {"x_cmd": 1039, "y_cmd": -52, "z_cmd": 1094.5},
    {"x_cmd": 1263, "y_cmd": -52, "z_cmd": 1058.5},
]

traj_id = 1780494760 # nur als Info zum Testen, welche Bahn ist das gerade?

async def main():
    pool = await get_db_pool()
    conn = await db.get_connection()

    try:
        result = await search_similar(
            str(traj),
            limit=5,
            stage2_active=True,
            metric="sidtw",
            pool=pool,
            conn=conn,
        )
        plot(result)
    finally:
        await db.release_connection(conn)
        await db.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
