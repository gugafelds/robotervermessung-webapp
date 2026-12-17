import sys
import asyncio
import pandas as pd

sys.path.append(
    r"c:\Users\muell\Desktop\Arbeit\Robotervermessung\robotervermessung-webapp\backend"
)
from scripts.similarity_gen.similarity_search import search_similar
from app.database import get_db_pool, db, get_db
from fastapi import APIRouter, Depends, HTTPException
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()

# function for fetching dtw-data of segments relevant to calculate the correction factor
@router.get("/data")
async def get_segment_data(conn=Depends(get_db), ids: list = None, last_points: int = 10):
    try:
        # query: fetch 10 last points of every segment involved
        query = """
                SELECT seg_id, sidtw_deviation, sidtw_cmd_x, sidtw_cmd_y, sidtw_cmd_z, sidtw_act_x, sidtw_act_y, sidtw_act_z
                FROM (
                    SELECT seg_id, sidtw_deviation, sidtw_cmd_x, sidtw_cmd_y, sidtw_cmd_z, sidtw_act_x, sidtw_act_y, sidtw_act_z,
                        ROW_NUMBER() OVER (
                            PARTITION BY seg_id
                            ORDER BY points_order DESC
                        ) AS rn
                    FROM evaluation.sidtw_evaluation
                    WHERE seg_id = ANY($1::text[])
                ) t
                WHERE rn <= $2
                ORDER BY seg_id, rn;
        """
        
        result = await conn.fetch(query, ids, last_points)
        dict = {}
        res = 0
        x_diff, y_diff, z_diff = 0, 0, 0

        # calculate the mean differences in x-, y- and z-coordinates over last points and store in dictionary per segments (seg_id)
        for row in result:
            res = row["sidtw_deviation"] / last_points
            x_diff = (row["sidtw_cmd_x"] - row["sidtw_act_x"]) / last_points
            y_diff = (row["sidtw_cmd_y"] - row["sidtw_act_y"]) / last_points
            z_diff = (row["sidtw_cmd_z"] - row["sidtw_act_z"]) / last_points

            if str(row["seg_id"]) in dict.keys():
                dict[str(row["seg_id"])][0] += res
                dict[str(row["seg_id"])][1] += x_diff
                dict[str(row["seg_id"])][2] += y_diff
                dict[str(row["seg_id"])][3] += z_diff
            else:
                dict[str(row["seg_id"])] = [res, x_diff, y_diff, z_diff]

        return dict

    except Exception as e:
        logger.error(f"Error fetching dashboard data: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")



trajs = pd.read_csv(
    f"C:/Users/muell/Desktop/Uni/6. Semester/Bachelorarbeit/csvs/new/control-2.csv"
)

traj_data = []
for i in range(len(trajs)):
    if i%10 == 0:
        traj_data.append([trajs.iloc[i]["sidtw_cmd_x"], trajs.iloc[i]["sidtw_cmd_y"], trajs.iloc[i]["sidtw_cmd_z"]])

trajectories = pd.DataFrame(data=traj_data, columns=["x_cmd", "y_cmd", "z_cmd"])


async def main():
    pool = await get_db_pool()
    conn = await db.get_connection()
    count_break = 0
    count_continue = 0

    try:
        k = 5 # how many nearest segments should be used
        points = 10 # how many last points of the segment should be used
        traj = trajectories.to_dict(orient="records")
        result = await search_similar(
            str(traj),
            limit=k,
            stage2_active=True,
            metric="sidtw",
            pool=pool,
            conn=conn,
        )

        threshold = 15 # threshold for too big dtw-distance-differences, everything above should be ignored

        seg = result["segment_similarity"]
        correction = []

        # get all ids for most similar segments and fetch all needed data at once
        ids = []
        for i in range(len(seg)):
            for j in seg[i]["similar_segments"]["results"]:
                ids.append(j["seg_id"])

        query_data = await get_segment_data(conn=conn, ids=ids, last_points=points)

        # main loop to calculate the correction factor
        for i in range(len(seg)):
            dtw = []

            # get the measured x-, y- and z-deviations as well as the dtw-scores for all segments
            x_diff, y_diff, z_diff = [], [], []
            dtw_old = seg[i]["similar_segments"]["results"][0]["dtw_distance"]

            for s in seg[i]["similar_segments"]["results"]:
                res = query_data[s["seg_id"]]

                if s["dtw_distance"] > threshold * dtw_old:
                    count_break += 1
                    break

                
            count_continue += 1

    finally:
        print("break: ", count_break, ", continued: ", count_continue-count_break)
        await db.release_connection(conn)
        await db.disconnect()


if __name__ == "__main__":
    asyncio.run(main())





# Maybe mal mit dtw-threshold rumspielen bzw versuchen herauszufinden, was da am sinnvollsten ist
#	Maybe mal schauen wie oft das so ausgelöst wird
#	Maybe mal 5 versuchen
#	Maybe sogar noch niedriger mit ganzer db?


# Dinge über besten threshold für DTW herausfinden:
# -sich einen Datensatz raussuchen
# -dafür schauen, wo der cutoff ist bzw wie oft es abgebrochen wurde bei weniger als 10 Bahnen
# -dafür evtl die Verbesserungen vergleichen, ist aber nicht so super aussagekräftig
# -schauen wie das verhältnismäßig bei anderen DTW-thresholds (größer und kleiner als 10) aussieht, wie viele da frühzeitig abgebrochen werden
# -wenn ganze DB betrachtet: evtl schauen, wie k liegen müsste, dass in x% der Fälle früher abgebrochen wird? 
# -Aber maybe auch nicht so sinnvoll, lieber mal schauen, wies mit verschiedenen Werten in Datensätzen aussíeht?