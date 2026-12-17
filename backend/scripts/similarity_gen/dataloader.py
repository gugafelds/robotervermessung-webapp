import sys

sys.path.append(
    r"c:\Users\muell\Desktop\Arbeit\Robotervermessung\robotervermessung-webapp\backend\app"
)
from fastapi import APIRouter, Depends, HTTPException
from database import get_db
import logging
import csv

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/data")
async def get_setpoint_data(conn=Depends(get_db)):
    try:
        query = """
            WITH reference_traj AS (
                SELECT traj_id, recording_date, weight
                FROM motion.traj_info
                WHERE tag = 'reference-dyn-4600'
            ),
            command_latest AS (
                SELECT
                    c.traj_id,
                    rt.recording_date,
                    rt.weight,
                    c.seg_id,
                    c.x_reached,
                    c.y_reached,
                    c.z_reached,
                    ROW_NUMBER() OVER (
                        PARTITION BY c.traj_id, c.seg_id
                        ORDER BY c.timestamp DESC
                    ) AS rn
                FROM motion.traj_setpoints AS c
                INNER JOIN reference_traj AS rt
                    ON rt.traj_id = c.traj_id
            ),
            actual_latest AS (
                SELECT
                    a.traj_id,
                    a.seg_id,
                    a.x_act,
                    a.y_act,
                    a.z_act,
                    ROW_NUMBER() OVER (
                        PARTITION BY a.traj_id, a.seg_id
                        ORDER BY a.timestamp DESC
                    ) AS rn
                FROM motion.traj_pose_act AS a
                INNER JOIN reference_traj AS rt
                    ON rt.traj_id = a.traj_id
            ),
            first AS (
                SELECT
                    b.traj_id,
                    b.seg_id,
                    b.x_act,
                    b.y_act,
                    b.z_act,
                    ROW_NUMBER() OVER (
                        PARTITION BY b.traj_id, b.seg_id
                        ORDER BY b.timestamp ASC
                    ) AS rn
                FROM motion.traj_pose_act AS b
                INNER JOIN reference_traj AS rt
                    ON rt.traj_id = b.traj_id
            )
            SELECT
                c.seg_id,
                c.recording_date,
                c.weight,
                c.x_reached as x_cmd,
                c.y_reached as y_cmd,
                c.z_reached as z_cmd,
                a.x_act,
                a.y_act,
                a.z_act,
                b.x_act as x_first,
                b.y_act as y_first,
                b.z_act as z_first
            FROM command_latest AS c
            INNER JOIN actual_latest AS a
                ON a.traj_id = c.traj_id
               AND a.seg_id = c.seg_id
            INNER JOIN first AS b
                ON b.traj_id = c.traj_id
                AND b.seg_id = c.seg_id
            WHERE c.rn = 1
              AND a.rn = 1
              AND b.rn = 1
        """

        result = await conn.fetch(query)

        return result

    except Exception as e:
        logger.error(f"Error fetching dashboard data: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


import asyncio


async def main():
    async for conn in get_db():
        try:
            data = await get_setpoint_data(conn)
            with open(
                "C:/Users/muell/Desktop/Arbeit/Robotervermessung/csvs/wdh_genauigkeit_reference_test.csv",
                "w",
                newline="",
            ) as f:
                writer = csv.writer(f)
                writer.writerow(
                    [
                        "seg_id",
                        "recording_date",
                        "weight",
                        "x_cmd",
                        "y_cmd",
                        "z_cmd",
                        "x_act",
                        "y_act",
                        "z_act",
                        "x_first",
                        "y_first",
                        "z_first",
                    ]
                )

                for row in data:
                    writer.writerow(
                        [
                            row["seg_id"],
                            row["recording_date"],
                            row["weight"],
                            row["x_cmd"],
                            row["y_cmd"],
                            row["z_cmd"],
                            row["x_act"],
                            row["y_act"],
                            row["z_act"],
                            row["x_first"],
                            row["y_first"],
                            row["z_first"],
                        ]
                    )

            print(f"CSV gespeichert ({len(data)} Punkte)")

        except Exception as e:
            logger.error(f"Fehler im Script: {e}")

        break


if __name__ == "__main__":
    asyncio.run(main())
