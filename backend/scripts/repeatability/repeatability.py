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
    ids = list(ids)

    if not ids:
        return []

    placeholders = ", ".join(f"${i + 1}" for i in range(len(ids)))

    query = f"""
        SELECT
            traj_id,
            sidtw_act_x AS x_act,
            sidtw_act_y AS y_act,
            sidtw_act_z AS z_act,
            sidtw_cmd_x AS x_cmd,
            sidtw_cmd_y AS y_cmd,
            sidtw_cmd_z AS z_cmd,
            points_order
        FROM evaluation.sidtw_evaluation
        WHERE traj_id IN ({placeholders})
        ORDER BY traj_id, points_order
    """

    return await conn.fetch(query, *ids)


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


def grouping(data):
    direction_tolerance = 1e-3
    groups = {}

    for _, row in data.iterrows():
        direction_vector = [
            row.x_cmd - row.x_first,
            row.y_cmd - row.y_first,
            row.z_cmd - row.z_first,
        ]
        direction_length = math.sqrt(sum(component**2 for component in direction_vector))
        direction = (
            tuple(component / direction_length for component in direction_vector)
            if direction_length > 0
            else None
        )

        endpoint = (row.x_cmd, row.y_cmd, row.z_cmd)
        endpoint_groups = groups.setdefault(endpoint, [])

        for representative, segments in endpoint_groups:
            if direction is None and representative is None:
                segments.append(row.seg_id)
                break

            if direction is not None and representative is not None:
                distance = math.sqrt(
                    sum(
                        (component - reference) ** 2
                        for component, reference in zip(direction, representative)
                    )
                )
                if distance <= direction_tolerance:
                    segments.append(row.seg_id)
                    break
        else:
            endpoint_groups.append((direction, [row.seg_id]))

    return [
        segments
        for endpoint_groups in groups.values()
        for _, segments in endpoint_groups
    ]


def grouping_trajs(trajects, data):
    trajs = {}

    for traj in trajects:
        traj_data = data[data["seg_id"].str[:10] == traj]

        segs = list(
            zip(
                traj_data["x_cmd"],
                traj_data["y_cmd"],
                traj_data["z_cmd"],
            )
        )

        trajs[traj] = tuple(segs)

    groups = {}

    for traj, coords in trajs.items():
        if coords not in groups:
            groups[coords] = [traj]
        else:
            groups[coords].append(traj)

    return groups


def deviation_pos(group, data):
    x_q = 0
    y_q = 0
    z_q = 0
    for _, row in data.iterrows():
        if row.seg_id in group:
            x_q += row.x_act
            y_q += row.y_act
            z_q += row.z_act
    x_q /= len(group)
    y_q /= len(group)
    z_q /= len(group)

    l = []
    for _, row in data.iterrows():
        if row.seg_id in group:
            l_j = math.sqrt(
                (row.x_act - x_q) ** 2 + (row.y_act - y_q) ** 2 + (row.z_act - z_q) ** 2
            )
            l.append(l_j)

    l_q = sum(l) / len(l)
    S_l = math.sqrt(sum((i - l_q) ** 2 for i in l) / max((len(l) - 1), 1))

    RP = l_q + 3 * S_l
    return RP


def _clean_points(points):
    points = np.asarray(points, dtype=float)

    if points.size == 0:
        return np.empty((0, 3), dtype=float)

    points = points[np.all(np.isfinite(points), axis=1)]

    if len(points) < 2:
        return points

    distances = np.linalg.norm(np.diff(points, axis=0), axis=1)
    keep = np.concatenate(([True], distances > 1e-12))

    return points[keep]


def _cumulative_lengths(points):
    return np.concatenate(
        ([0.0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1)))
    )


def _point_and_tangent(reference, cumulative, s):
    idx = np.searchsorted(cumulative, s, side="right") - 1
    idx = int(np.clip(idx, 0, len(reference) - 2))

    length = cumulative[idx + 1] - cumulative[idx]

    if length <= 1e-12:
        raise ValueError("Sollbahn enthält ein Segment der Länge null.")

    alpha = np.clip((s - cumulative[idx]) / length, 0.0, 1.0)

    point = reference[idx] + alpha * (reference[idx + 1] - reference[idx])

    tangent = (reference[idx + 1] - reference[idx]) / length

    return point, tangent


def _intersections_with_plane(points, cumulative, center, normal):
    distances = (points - center) @ normal
    intersections = []
    tol = 1e-10

    for k in range(len(points) - 1):
        da = distances[k]
        db = distances[k + 1]

        # Beide Punkte liegen auf der Ebene: Die gesamte Verbindung liegt in der Ebene. Diese degenerierte Situation wird nicht als eindeutiger Schnittpunkt gewertet.
        if abs(da) <= tol and abs(db) <= tol:
            continue

        # Kein Schnitt, wenn beide Abstände dasselbe Vorzeichen haben.
        if da * db > 0:
            continue

        denominator = da - db

        if abs(denominator) <= 1e-14:
            continue

        alpha = da / denominator

        if not (-tol <= alpha <= 1.0 + tol):
            continue

        alpha = float(np.clip(alpha, 0.0, 1.0))

        point = points[k] + alpha * (points[k + 1] - points[k])

        s = cumulative[k] + alpha * (cumulative[k + 1] - cumulative[k])

        intersections.append((float(s), point))

    # Doppelte Treffer an gemeinsamen Istpunkten entfernen.
    intersections.sort(key=lambda item: item[0])
    unique = []

    for s, point in intersections:
        if not unique or abs(s - unique[-1][0]) > 1e-9:
            unique.append((s, point))

    return unique


def deviation_traj(group):
    # 1. Ist- und Sollpunkte je Bahn in points_order sortieren.
    trajectories = {}

    for row in group:
        traj_id = row["traj_id"]

        if traj_id not in trajectories:
            trajectories[traj_id] = []

        trajectories[traj_id].append(
            (
                row["points_order"],
                float(row["x_act"]),
                float(row["y_act"]),
                float(row["z_act"]),
                (float(row["x_cmd"]) if row["x_cmd"] is not None else np.nan),
                (float(row["y_cmd"]) if row["y_cmd"] is not None else np.nan),
                (float(row["z_cmd"]) if row["z_cmd"] is not None else np.nan),
            )
        )

    # 2. Koordinatensequenzen aufbauen.
    actual = {}
    commanded = {}

    for traj_id, rows in trajectories.items():
        rows.sort(key=lambda r: r[0])

        act = _clean_points([r[1:4] for r in rows])

        cmd = _clean_points([r[4:7] for r in rows])

        if len(act) >= 2:
            actual[traj_id] = act

        if len(cmd) >= 2:
            commanded[traj_id] = cmd

    if len(actual) < 2:
        return None

    if not commanded:
        raise ValueError(
            "Keine gültigen Sollkoordinaten gefunden. "
            "Prüfe sidtw_cmd_x/y/z in der Datenbank."
        )

    # 3. Die dichteste verfügbare Sollpunktfolge als Referenz wählen.
    reference_id = max(commanded, key=lambda traj_id: len(commanded[traj_id]))

    reference = commanded[reference_id]
    ref_cumulative = _cumulative_lengths(reference)
    ref_length = ref_cumulative[-1]

    if ref_length <= 1e-12:
        return None

    # 4. Gemeinsame Normalebenen entlang der Sollbahn.
    n_planes = min(200, max(20, len(reference)))

    plane_positions = np.linspace(0.0, ref_length, n_planes + 2)[1:-1]

    planes = []

    for s_ref in plane_positions:
        center, tangent = _point_and_tangent(reference, ref_cumulative, s_ref)

        planes.append((s_ref, center, tangent))

    # 5. Jede Istbahn mit jeder Normalebene schneiden.
    rtpi_values = []

    for s_ref, center, normal in planes:
        target_fraction = s_ref / ref_length
        points_at_plane = []

        for traj_id, points in actual.items():
            cumulative = _cumulative_lengths(points)
            total_length = cumulative[-1]

            if total_length <= 1e-12:
                continue

            intersections = _intersections_with_plane(
                points, cumulative, center, normal
            )

            if not intersections:
                continue

            # Bei mehreren Treffern den entlang der Bahn am ehesten entsprechenden Schnittpunkt verwenden.
            s_hit, point_hit = min(
                intersections,
                key=lambda item: abs(item[0] / total_length - target_fraction),
            )

            points_at_plane.append(point_hit)

        # Ohne mindestens zwei gültige Wiederholungen ist die Streuung an dieser Ebene nicht bestimmbar.
        if len(points_at_plane) < 2:
            continue

        points_at_plane = np.asarray(points_at_plane)

        # 6. Schwerpunkt und radiale Abstände.
        mean_position = np.mean(points_at_plane, axis=0)

        distances = np.linalg.norm(points_at_plane - mean_position, axis=1)

        mean_distance = np.mean(distances)
        std_distance = np.std(distances, ddof=1)

        rtpi = mean_distance + 3.0 * std_distance
        rtpi_values.append(rtpi)

    if not rtpi_values:
        raise ValueError(
            "Keine Normalebene besitzt genügend gültige "
            "Schnittpunkte. Prüfe die Soll- und Istbahnen."
        )

    # 7. Schlechteste Ebene liefert RTp.
    return float(max(rtpi_values))


async def main():
    async for conn in get_db():
        try:
            data_pos = pd.read_csv(
                "C:/Users/muell/Desktop/Arbeit/"
                "Robotervermessung/csvs/"
                "wdh_genauigkeit_reference_test.csv"
            )

            data_train = []

            recording_dates = pd.to_datetime(
                data_pos["recording_date"]
                .astype("string")
                .str.strip()
                .str[:10]
                .replace("", pd.NA),
                format="%Y-%m-%d",
                errors="coerce",
            )
            recording_days = recording_dates.dt.strftime("%Y-%m-%d").fillna(
                "Unbekannt"
            )
            datas = [
                (recording_day, day_data)
                for recording_day, day_data in data_pos.groupby(
                    recording_days, sort=True
                )
            ]

            """fig, ax = plt.subplots()
            plot_points = defaultdict(list)"""

            group_num = 1

            for recording_day, data2 in datas:
                print(f"\nAuswertung fuer Tag: {recording_day}")
                for weight, data in data2.groupby(
                    "weight", sort=True, dropna=False
                ):
                    print(f"Last: {weight}")
                    trajs = set(data["seg_id"].str[:10])

                    groups_trajs = grouping_trajs(trajs, data)

                    print("Bahnwiederholgenauigkeit:")

                    devs = []
                    weighted_deviation_sum = 0.0
                    trajectory_count = 0
                    for group in groups_trajs.values():
                        if len(group) < 2:
                            print(
                                "Gruppe (Vertreter):",
                                group[0],
                                ", Bahn-Wiederholgenauigkeit (in mm):",
                                "--",
                                ", Anzahl der Bahnen:",
                                len(group),
                            )
                            continue


                        group_data = await fetch_traj_data(group, conn)

                        dev = deviation_traj(group_data)

                        for traj in group:
                            data_train.append([traj, weight, dev, group_num])

                        group_num += 1

                        print(
                            "Gruppe (Vertreter):",
                            group[0],
                            ", Bahn-Wiederholgenauigkeit (in mm):",
                            dev,
                            ", Anzahl der Bahnen:",
                            len(group),
                        )
                        """if dev is not None:
                            devs.append(dev)
                            weighted_deviation_sum += len(group) * dev
                            trajectory_count += len(group)
                            date = pd.to_datetime(
                                recording_day,
                                format="%Y-%m-%d",
                                errors="coerce",
                            )
                            if pd.notna(date):
                                weight_label = (
                                    "<kein Gewicht>"
                                    if pd.isna(weight)
                                    else str(weight)
                                )
                                plot_points[weight_label].append(
                                    (date, dev)
                                )"""

                    if devs:
                        print(
                            "insgesamt: Abweichung (min, Gruppe):",
                            min(devs),
                            ", Abweichung (max, Gruppe):",
                            max(devs),
                        )
                    if trajectory_count:
                        print("Gesamtdurchschnitt:", weighted_deviation_sum / trajectory_count)
                    else:
                        print("Gesamtdurchschnitt: -- (keine gueltigen Bahngruppen)")

                    print("\nPositionswiederholgenauigkeit:")

                    groups = grouping(data)

                    devs = []
                    weighted_deviation_sum = 0.0
                    segment_count = 0
                    for i in groups:
                        if len(i) < 2:
                            print(
                                "Gruppe (Vertreter):",
                                i[0],
                                ", Positions-Wiederholgenauigkeit (in mm):",
                                "--",
                                ", Anzahl der Segmente:",
                                len(i),
                            )
                            continue
                        dev = deviation_pos(i, data)
                        print(
                            "Gruppe (Vertreter):",
                            i[0],
                            ", Positions-Wiederholgenauigkeit (in mm):",
                            dev,
                            ", Anzahl der Segmente:",
                            len(i),
                        )
                        devs.append(dev)
                        weighted_deviation_sum += len(i) * dev
                        segment_count += len(i)
                    #print(len(groups))
                    if devs:
                        print(
                            "insgesamt: Abweichung (min, Gruppe):",
                            min(devs),
                            ", Abweichung (max, Gruppe):",
                            max(devs),
                        )
                    if segment_count:
                        print("Gesamtdurchschnitt:", weighted_deviation_sum / segment_count)
                    else:
                        print("Gesamtdurchschnitt: -- (keine gueltigen Positionsgruppen)")

            """weights = sorted(plot_points)
            for weight in weights:
                points = plot_points[weight]
                ax.scatter(
                    [weight] * len(points),
                    [point[1] for point in points],
                    color="tab:blue",
                    alpha=0.5,
                )

            ax.set_xlabel("Gewicht")
            ax.set_ylabel("Bahn-Wiederholgenauigkeit (mm)")
            ax.set_title("Bahn-Wiederholgenauigkeit nach Gewicht")
            ax.grid(True, alpha=0.3)
            fig.tight_layout()
            fig.autofmt_xdate()
            plt.savefig("C:/Users/muell/Desktop/Arbeit/"
                            "Robotervermessung/assets/wdh_genauigkeit/"
                            "wdh_genauigkeit_reference_4400_weight.png")
            plt.show()"""

            train_exp = pd.DataFrame(data=data_train, columns=["id", "weight", "wdh_genauigkeit", "group_num"])
            train_exp.to_csv("C:/Users/muell/Desktop/Arbeit/"
                            "Robotervermessung/csvs/"
                            "wdh_genauigkeit_reference_dyn_4600_meta.csv")

        except Exception as e:
            logger.exception("Fehler im Auswertungsscript: %s", e)

        break


if __name__ == "__main__":
    asyncio.run(main())
