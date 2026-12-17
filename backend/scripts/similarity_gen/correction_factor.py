import sys
import asyncio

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


traj = [
    {"x_cmd": 1150.548, "y_cmd": -9.187359, "z_cmd": 1111.452},
    {"x_cmd": 1083.5, "y_cmd": -229.5, "z_cmd": 1276},
    {"x_cmd": 1039, "y_cmd": -52, "z_cmd": 1094.5},
    {"x_cmd": 1263, "y_cmd": -52, "z_cmd": 1058.5},
]

# break down given trajectory in segments
segments = []
for i in traj:
    seg = []
    seg.append(i["x_cmd"])
    seg.append(i["y_cmd"])
    seg.append(i["z_cmd"])
    segments.append(seg)
print(segments)


traj_id = 1780494760  # nur als Info zum Testen, welche Bahn ist das gerade?


async def main():
    pool = await get_db_pool()
    conn = await db.get_connection()

    try:
        k = 5 # how many nearest segments should be used
        points = 10 # how many last points of the segment should be used

        result = await search_similar(
            str(traj),
            limit=k,
            stage2_active=True,
            metric="sidtw",
            pool=pool,
            conn=conn,
        )

        mode = "relative"  # "linear" or "relative": linear gives weights according to only k, relative takes dtw distance into accountS
        threshold = 10 # threshold for too big dtw-distance-differences, everything above should be ignored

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
                    break

                x_diff.append(float(res[1]))
                y_diff.append(float(res[2]))
                z_diff.append(float(res[3]))

                dtw.append(s["dtw_distance"])
                dtw_old = s["dtw_distance"]

            x_corr, y_corr, z_corr = 0, 0, 0

            # calculate the correction factors with weights based on order of dtw scores, but not the exact scores
            if mode == "linear":
                sum = (k * (k + 1)) / 2
                for i in range(k):
                    x_corr += ((k - i) / sum) * x_diff[i]
                    y_corr += ((k - i) / sum) * y_diff[i]
                    z_corr += ((k - i) / sum) * z_diff[i]

            # calculate the correction factors with weights based on dtw-scores
            else:
                eps = 1e-9
                inverse_dtw = [1.0 / (score + eps) for score in dtw]
                total_inverse = 0
                for j in inverse_dtw:
                    total_inverse += j

                weights = [value / total_inverse for value in inverse_dtw]

                for i, weight in enumerate(weights):
                    x_corr += weight * x_diff[i]
                    y_corr += weight * y_diff[i]
                    z_corr += weight * z_diff[i]

                correction.append([x_corr, y_corr, z_corr])

        # build and return the new segments-array (new trajectory) by adding the correction factors to the segment endpoints
        segments_new = [segments[0]]
        x_fac = -0.1
        y_fac = -0.3
        z_fac = -3.6
        # [0.3, 0.8, 2.8] [-0.1, -0.3, -3.6]
        for i in range(len(segments) - 1):
            seg = []
            seg.append(segments[i + 1][0] + x_fac * correction[i][0])
            seg.append(segments[i + 1][1] + y_fac * correction[i][1])
            seg.append(segments[i + 1][2] + z_fac * correction[i][2])
            segments_new.append(seg)

        print(segments_new)

    finally:
        await db.release_connection(conn)
        await db.disconnect()


if __name__ == "__main__":
    asyncio.run(main())


# TODO:
# segment wise
# pull necessary sidtw data and real data for k nearest segments
# calculate distance vector: direction vector and sidtw distance factor (evaluation/sidtw_evaluation)
# calculate weighted mean of deviations (weights according to distance between input-segment / db-segment)
# "add" factor in correct direction to input-segment
# return corrected setpoints as "new" / corrected trajectory

# Gewichtungsfaktor: maybe linear? maybe inverser Anteil an der Gesamtabweichung?
# maybe auch die db-Punkte an sich gewichten? Je später (also näher am "Ziel") umso stärker gewichtet?
# macht es Sinn, die "originalen" setpoints für die Korrekturberechnung zu verwenden, auch wenn das zweite Segment vom korrigierten Endpunkt des Ersten ausgeht?
# Ja, weil die originale Ähnlichkeitssuche ja auch von den korrekten Startpunkten für die Segmente ausgeht und es eh schon Segmentweise berechnet wurde


# verschiedene Punktzahlen versuchen
# threshold für zu sehr unterschiedliche Abstände in Liste
# Validierung in roboDK
