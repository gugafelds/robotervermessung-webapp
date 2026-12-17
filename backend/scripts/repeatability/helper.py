#letzte benötigte Daten holen

import pandas as pd
import math
import json
import sys
import numpy as np
from collections import defaultdict
from dtaidistance import dtw_ndim
import matplotlib.pyplot as plt

sys.path.append(
    r"c:\Users\muell\Desktop\Arbeit\Robotervermessung\robotervermessung-webapp\backend\app"
)
from fastapi import APIRouter, Depends, HTTPException, Query
from database import get_db
import logging
from fastapi_cache.decorator import cache
import csv
import matplotlib.dates as mdates

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()
import asyncio

async def fetch_traj_data(ids, conn):
    ids = list(
        dict.fromkeys(str(traj_id) for traj_id in ids if pd.notna(traj_id))
    )

    if not ids:
        return []

    query_results = []
    batch_size = 30_000

    for offset in range(0, len(ids), batch_size):
        batch_ids = ids[offset : offset + batch_size]
        placeholders = ", ".join(
            f"${i + 1}" for i in range(len(batch_ids))
        )
        query = f"""
            SELECT
                metadata.traj_id,
                metadata.length,
                metadata.duration
            FROM motion.traj_metadata AS metadata
            WHERE metadata.traj_id IN ({placeholders})
                AND metadata.traj_id = metadata.seg_id
            ORDER BY metadata.traj_id
        """
        query_results.extend(await conn.fetch(query, *batch_ids))

    return query_results


@router.get("/data")
async def get_traj_data(
    ids: list[str] = Query(...),
    conn=Depends(get_db),
):
    try:
        return await fetch_traj_data(ids, conn)

    except Exception as e:
        logger.exception("Fehler beim Laden der Bahndaten")
        raise HTTPException(
            status_code=500,
            detail="Interner Fehler beim Laden der Bahndaten",
        ) from e

async def main():
    async for conn in get_db():
        try:
            data = pd.read_csv(
                "C:/Users/muell/Desktop/Arbeit/Robotervermessung/csvs/"
                "wdh_genauigkeit_all_complete_start.csv"
            )
            data["id"] = data["id"].astype(str)
            data = data.drop_duplicates(subset="id", keep="first")
            data = data.loc[:, ~data.columns.duplicated()]
            columns_to_replace = [
                column
                for column in data.columns
                if column in {"length", "duration"}
                or column.startswith(("length_", "duration_"))
            ]
            data = data.drop(columns=columns_to_replace)

            additional_data = await fetch_traj_data(data["id"], conn)
            additional_data = pd.DataFrame(
                [dict(row) for row in additional_data],
                columns=["traj_id", "length", "duration"],
            ).rename(columns={"traj_id": "id"})
            additional_data["id"] = additional_data["id"].astype(str)
            all_data = pd.merge(
                data,
                additional_data,
                on="id",
                how="left",
                validate="one_to_one",
                sort=False,
            )
            all_data = all_data.loc[:, ~all_data.columns.duplicated()]
            print(all_data.head(), all_data.shape)

            all_data.to_csv(
                "C:/Users/muell/Desktop/Arbeit/Robotervermessung/csvs/"
                "wdh_genauigkeit_all_complete_start.csv",
                index=False,
            )

        except Exception as e:
            logger.exception("Fehler im Auswertungsscript: %s", e)

        break


if __name__ == "__main__":
    asyncio.run(main())



r'''
#aus den 4 repeatability datensätzen einen großen machen:

import pandas as pd

irb4400 = pd.read_csv("C:/Users/muell/Desktop/Arbeit/Robotervermessung/csvs/wdh_genauigkeit_reference_4400_meta.csv")
irb4400_dyn = pd.read_csv("C:/Users/muell/Desktop/Arbeit/Robotervermessung/csvs/wdh_genauigkeit_reference_dyn_4400_meta.csv")
irb4600 = pd.read_csv("C:/Users/muell/Desktop/Arbeit/Robotervermessung/csvs/wdh_genauigkeit_reference_4600_meta.csv")
irb4600_dyn = pd.read_csv("C:/Users/muell/Desktop/Arbeit/Robotervermessung/csvs/wdh_genauigkeit_reference_dyn_4600_meta.csv")

length_1 = len(irb4400["group_num"].unique())
length_2 = len(irb4400_dyn["group_num"].unique())
length_3 = len(irb4600["group_num"].unique())
length_4 = len(irb4600_dyn["group_num"].unique())

irb4400_dyn["group_num"] += length_1
irb4600["group_num"] += (length_1+length_2)
irb4600_dyn["group_num"] += (length_1+length_2+length_3)

irb4400["robot"] = "abb_irb4400"
irb4400_dyn["robot"] = "abb_irb4400"
irb4600["robot"] = "abb_irb4600"
irb4600_dyn["robot"] = "abb_irb4600"

irb4400["tag"] = "reference"
irb4400_dyn["tag"] = "reference-dyn"
irb4600["tag"] = "reference"
irb4600_dyn["tag"] = "reference-dyn"

result = pd.concat([irb4400, irb4400_dyn, irb4600, irb4600_dyn])
result.to_csv("C:/Users/muell/Desktop/Arbeit/Robotervermessung/csvs/wdh_genauigkeit_all.csv")'''


r'''
#alle benötigten daten ziehen und ergänzen: 

import pandas as pd
import sys

sys.path.append(
    r"c:\Users\muell\Desktop\Arbeit\Robotervermessung\robotervermessung-webapp\backend\app"
)
from fastapi import APIRouter, Depends, HTTPException, Query
from database import get_db
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()
import asyncio


# Kennwerte je traj_id:
# - min/max velocity: motion.traj_vel_act
# - min/max acceleration: motion.traj_accel_act
# - stop points: motion.traj_setpoints
# - number of setpoints: motion.traj_info

async def fetch_traj_data(ids, conn):
    ids = list(
        dict.fromkeys(str(traj_id) for traj_id in ids if pd.notna(traj_id))
    )

    if not ids:
        return []

    query = """
        WITH velocity AS (
            SELECT
                traj_id,
                MIN(tcp_vel_act) AS min_vel,
                MAX(tcp_vel_act) AS max_vel
            FROM motion.traj_vel_act
            WHERE traj_id = ANY($1::text[])
            GROUP BY traj_id
        ),
        acceleration AS (
            SELECT
                traj_id,
                MIN(tcp_accel_act) AS min_accel,
                MAX(tcp_accel_act) AS max_accel
            FROM motion.traj_accel_act
            WHERE traj_id = ANY($1::text[])
            GROUP BY traj_id
        ),
        setpoints AS (
            SELECT
                traj_id,
                ARRAY_AGG(DISTINCT stop_point ORDER BY stop_point)
                    FILTER (WHERE stop_point IS NOT NULL) AS stop_points
            FROM motion.traj_setpoints
            WHERE traj_id = ANY($1::text[])
            GROUP BY traj_id
        ),
        start_position AS (
            SELECT DISTINCT ON (traj_id)
                traj_id,
                x_cmd AS x_start,
                y_cmd AS y_start,
                z_cmd AS z_start
            FROM motion.traj_position_cmd
            WHERE traj_id = ANY($1::text[])
            ORDER BY traj_id, timestamp
        ),
        whole_trajectory AS (
            SELECT
                traj_id,
                length,
                duration
            FROM motion.traj_metadata
            WHERE traj_id = ANY($1::text[])
                AND traj_id = seg_id
        ),
        ranked_poses AS (
            SELECT
                traj_id,
                qx_act,
                qy_act,
                qz_act,
                qw_act,
                ROW_NUMBER() OVER (
                    PARTITION BY traj_id
                    ORDER BY timestamp
                ) AS row_num,
                COUNT(*) OVER (
                    PARTITION BY traj_id
                ) AS row_count
            FROM motion.traj_pose_act
            WHERE traj_id = ANY($1::text[])
        ),
        poses AS (
            SELECT
                traj_id,
                MAX(qx_act) FILTER (WHERE row_num = 1) AS qx_strt,
                MAX(qx_act) FILTER (WHERE row_num = row_count) AS qx_end,
                MAX(qx_act) FILTER (
                    WHERE row_num = (row_count + 1) / 2 AND row_count > 2
                ) AS qx_middle,
                MAX(qy_act) FILTER (WHERE row_num = 1) AS qy_strt,
                MAX(qy_act) FILTER (WHERE row_num = row_count) AS qy_end,
                MAX(qy_act) FILTER (
                    WHERE row_num = (row_count + 1) / 2 AND row_count > 2
                ) AS qy_middle,
                MAX(qz_act) FILTER (WHERE row_num = 1) AS qz_strt,
                MAX(qz_act) FILTER (WHERE row_num = row_count) AS qz_end,
                MAX(qz_act) FILTER (
                    WHERE row_num = (row_count + 1) / 2 AND row_count > 2
                ) AS qz_middle,
                MAX(qw_act) FILTER (WHERE row_num = 1) AS qw_strt,
                MAX(qw_act) FILTER (WHERE row_num = row_count) AS qw_end,
                MAX(qw_act) FILTER (
                    WHERE row_num = (row_count + 1) / 2 AND row_count > 2
                ) AS qw_middle
            FROM ranked_poses
            GROUP BY traj_id
        )
        SELECT
            info.traj_id,
            velocity.min_vel,
            velocity.max_vel,
            acceleration.min_accel,
            acceleration.max_accel,
            setpoints.stop_points,
            info.number_setpoints,
            start_position.x_start,
            start_position.y_start,
            start_position.z_start,
            whole_trajectory.length,
            whole_trajectory.duration,
            poses.qx_strt,
            poses.qx_end,
            poses.qx_middle,
            poses.qy_strt,
            poses.qy_end,
            poses.qy_middle,
            poses.qz_strt,
            poses.qz_end,
            poses.qz_middle,
            poses.qw_strt,
            poses.qw_end,
            poses.qw_middle
        FROM motion.traj_info AS info
        LEFT JOIN velocity ON velocity.traj_id = info.traj_id
        LEFT JOIN acceleration ON acceleration.traj_id = info.traj_id
        LEFT JOIN setpoints ON setpoints.traj_id = info.traj_id
        LEFT JOIN start_position ON start_position.traj_id = info.traj_id
        LEFT JOIN whole_trajectory ON whole_trajectory.traj_id = info.traj_id
        LEFT JOIN poses ON poses.traj_id = info.traj_id
        WHERE info.traj_id = ANY($1::text[])
        ORDER BY info.traj_id
    """

    return await conn.fetch(query, ids)


@router.get("/data")
async def get_traj_data(
    ids: list[str] = Query(...),
    conn=Depends(get_db),
):
    try:
        return await fetch_traj_data(ids, conn)

    except Exception as e:
        logger.exception("Fehler beim Laden der Bahndaten")
        raise HTTPException(
            status_code=500,
            detail="Interner Fehler beim Laden der Bahndaten",
        ) from e



async def main():
    async for conn in get_db():
        try:
            data = pd.read_csv(
                "C:/Users/muell/Desktop/Arbeit/Robotervermessung/csvs/"
                "wdh_genauigkeit_all.csv",
                dtype={"id": "string"},
            )
            data = data.drop(
                columns=["Unnamed: 0.1", "Unnamed: 0"],
                errors="ignore",
            )
            additional_data = await fetch_traj_data(data["id"], conn)
            additional_columns = [
                "traj_id",
                "min_vel",
                "max_vel",
                "min_accel",
                "max_accel",
                "stop_points",
                "number_setpoints",
                "x_start",
                "y_start",
                "z_start",
                "length",
                "duration",
                "qx_strt",
                "qx_end",
                "qx_middle",
                "qy_strt",
                "qy_end",
                "qy_middle",
                "qz_strt",
                "qz_end",
                "qz_middle",
                "qw_strt",
                "qw_end",
                "qw_middle",
            ]
            additional_df = pd.DataFrame(
                (dict(row) for row in additional_data),
                columns=additional_columns,
            ).rename(columns={"traj_id": "id"})
            additional_df["id"] = additional_df["id"].astype("string")

            data = data.merge(
                additional_df,
                on="id",
                how="left",
                validate="many_to_one",
                sort=False,
            )
            data.to_csv("C:/Users/muell/Desktop/Arbeit/Robotervermessung/csvs/wdh_genauigkeit_all_complete_start.csv")

        except Exception as e:
            logger.exception("Fehler im Auswertungsscript: %s", e)

        break


if __name__ == "__main__":
    asyncio.run(main())'''


r'''#ganz viel plotten:

import pandas as pd
import matplotlib.pyplot as plt

data = pd.read_csv("C:/Users/muell/Desktop/Arbeit/Robotervermessung/csvs/wdh_genauigkeit_all_complete.csv")

fig, ax = plt.subplots()

ax.scatter(data["number_setpoints"], data["wdh_genauigkeit"], alpha=0.5)

ax.set_xlabel("Anzahl Setpoints")
ax.set_ylabel("Bahn-Wiederholgenauigkeit (mm)")
ax.set_title("Bahn-Wiederholgenauigkeit nach Anzahl an Setpoints")

plt.savefig("C:/Users/muell/Desktop/Arbeit/Robotervermessung/assets/wdh_genauigkeit/wdh_genauigkeit_number_setpoints.png")
plt.show()
'''