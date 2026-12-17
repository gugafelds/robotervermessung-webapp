import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import math
from dtaidistance import dtw
import matplotlib.font_manager as fm

for font in fm.findSystemFonts():
    if "CMU" in font:
        print(font)

tag = 'all-correction'

data = pd.read_csv(
    f"C:/Users/muell/Desktop/Uni/6. Semester/Bachelorarbeit/csvs/new/{tag}.csv"
)
data = data.drop(["tag"], axis=1)


def error_sidtw(row, mode, ctr=None):
    if mode == "control":
        return math.sqrt(
            (row["sidtw_act_x"] - row["sidtw_cmd_x"]) ** 2
            + (row["sidtw_act_y"] - row["sidtw_cmd_y"]) ** 2
            + (row["sidtw_act_z"] - row["sidtw_cmd_z"]) ** 2
        )
    return math.sqrt(
        (row["sidtw_act_x"] - ctr["sidtw_cmd_x"]) ** 2
        + (row["sidtw_act_y"] - ctr["sidtw_cmd_y"]) ** 2
        + (row["sidtw_act_z"] - ctr["sidtw_cmd_z"]) ** 2
    )


def error_raw(row, mode, ctr=None):
    if mode == "control":
        return math.sqrt(
            (row["x_act"] - row["x_cmd"]) ** 2
            + (row["y_act"] - row["y_cmd"]) ** 2
            + (row["z_act"] - row["z_cmd"]) ** 2
        )
    return math.sqrt(
        (row["x_act"] - ctr["x_cmd"]) ** 2
        + (row["y_act"] - ctr["y_cmd"]) ** 2
        + (row["z_act"] - ctr["z_cmd"]) ** 2
    )


def error_last_point(row, endpoint):
    return math.sqrt(
        (row["x_act"] - endpoint[0]) ** 2
        + (row["y_act"] - endpoint[1]) ** 2
        + (row["z_act"] - endpoint[2]) ** 2
    )


def statistics(errors_control, errors_correction):
    mean_con = np.mean(errors_control)
    mean_cor = np.mean(errors_correction)
    median_con = np.median(errors_control)
    median_cor = np.median(errors_correction)
    mse_con = np.mean(np.square(errors_control))
    mse_cor = np.mean(np.square(errors_correction))
    std_con = np.std(errors_control, ddof=1)
    std_cor = np.std(errors_correction, ddof=1)
    min_con = np.min(errors_control)
    min_cor = np.min(errors_correction)
    max_con = np.max(errors_control)
    max_cor = np.max(errors_correction)

    stats = pd.DataFrame(
        [
            ["mean", mean_con, mean_cor, (mean_con - mean_cor) / mean_con],
            ["median", median_con, median_cor, (median_con - median_cor) / median_con],
            ["mse", mse_con, mse_cor, (mse_con - mse_cor) / mse_con],
            ["std_dev", std_con, std_cor, (std_con - std_cor) / std_con],
            ["min", min_con, min_cor, (min_con - min_cor) / min_con],
            ["max", max_con, max_cor, (max_con - max_cor) / max_con],
        ],
        columns=["metric", "control", "correction", "improvement"],
    )

    return stats



def histo(control, correction, movement, mode, n_bins=20):

    plt.rcParams.update({
        "font.family": "DejaVu Serif",

        "font.size": 20,
        "axes.labelsize": 20,
        "axes.titlesize": 20,
        "xtick.labelsize": 20,
        "ytick.labelsize": 20,
    })

    fig, axs = plt.subplots(
        2, 1,
        figsize=(7, 6),
        sharex=True,
        sharey=True
    )

    # Histogramm Kontrollsatz
    axs[0].hist(
        control,
        bins=n_bins,
        range=(0, 0.8),
        edgecolor="black",
        linewidth=0.7
    )

    # Histogramm Korrektursatz
    axs[1].hist(
        correction,
        bins=n_bins,
        range=(0, 0.8),
        edgecolor="black",
        linewidth=0.7
    )

    # Überschriften
    axs[0].set_title(
        f"Kontrollsatz – {mode}, {movement} Bewegungen"
    )

    axs[1].set_title(
        f"Korrektursatz – {mode}, {movement} Bewegungen"
    )

    # Achsenbeschriftungen
    axs[0].set_ylabel("Anzahl der Punkte")
    axs[1].set_ylabel("Anzahl der Punkte")
    axs[1].set_xlabel("Fehler (mm)")

    # Gleiche x-Achse
    axs[1].set_xlim(0, 0.8)

    # Dezentes Gitter
    for ax in axs:
        ax.grid(
            axis="y",
            linestyle="--",
            linewidth=0.5,
            alpha=0.5
        )
        ax.set_axisbelow(True)

    # Abstände
    fig.tight_layout()

    fig.savefig(
        f"C:/Users/muell/Desktop/Uni/6. Semester/"
        f"Bachelorarbeit/assets/andere_neu/"
        f"hist_errors_correction-{tag}-{movement}-{mode}.svg",
        bbox_inches="tight"
    )

    plt.show()





def histo_cumulative(control, correction, movement, mode, n_bins=20):

    plt.rcParams.update({
        "font.family": "DejaVu Serif",

        "font.size": 20,
        "axes.labelsize": 20,
        "axes.titlesize": 20,
        "xtick.labelsize": 20,
        "ytick.labelsize": 20,
        "legend.fontsize": 20,
    })

    fig, axs = plt.subplots(
        2, 1,
        figsize=(7, 6),
        sharex=True,
        sharey=True
    )

    # Kumulatives Histogramm Kontrollsatz
    axs[0].hist(
        control,
        bins=n_bins,
        range=(0, 0.8),
        density=True,
        histtype="step",
        cumulative=True,
        linewidth=1.2
    )

    # Kumulatives Histogramm Korrektursatz
    axs[1].hist(
        correction,
        bins=n_bins,
        range=(0, 0.8),
        density=True,
        histtype="step",
        cumulative=True,
        linewidth=1.2
    )

    # Überschriften
    axs[0].set_title(
        f"Kontrollsatz – {mode}, {movement} Bewegungen"
    )

    axs[1].set_title(
        f"Korrektursatz – {mode}, {movement} Bewegungen"
    )

    # Achsenbeschriftungen
    axs[0].set_ylabel("Anteil")
    axs[1].set_ylabel("Anteil")
    axs[1].set_xlabel("Fehler (mm)")

    # Gleiche x-Achse
    axs[1].set_xlim(0, 0.8)

    # Dezentes Gitter
    for ax in axs:
        ax.grid(
            axis="y",
            linestyle="--",
            linewidth=0.5,
            alpha=0.5
        )
        ax.set_axisbelow(True)

    # Abstände
    fig.tight_layout()

    fig.savefig(
        f"C:/Users/muell/Desktop/Uni/6. Semester/"
        f"Bachelorarbeit/assets/andere_neu/"
        f"cfd_errors_correction-{tag}-{movement}-{mode}.svg",
        bbox_inches="tight"
    )

    plt.show()


def boxplot(control, correction, movement, mode):

    plt.rcParams.update({
        "font.family": "DejaVu Serif",

        "font.size": 20,
        "axes.labelsize": 20,
        "axes.titlesize": 20,
        "xtick.labelsize": 20,
        "ytick.labelsize": 20,
        "legend.fontsize": 20,
    })

    fig, axs = plt.subplots(
        2, 1,
        figsize=(7, 6),
        sharex=True,
        sharey=True
    )

    # Boxplot Kontrollsatz
    axs[0].boxplot(
        control,
        orientation="horizontal"
    )

    # Boxplot Korrektursatz
    axs[1].boxplot(
        correction,
        orientation="horizontal"
    )

    # Überschriften
    axs[0].set_title(
        f"Kontrollsatz – {mode}, {movement} Bewegungen"
    )

    axs[1].set_title(
        f"Korrektursatz – {mode}, {movement} Bewegungen"
    )

    # Achsenbeschriftungen
    axs[1].set_xlabel("Fehler (mm)")

    # Gleiche x-Achse
    axs[1].set_xlim(0, 0.8)

    # Dezentes Gitter
    for ax in axs:
        ax.grid(
            axis="x",
            linestyle="--",
            linewidth=0.5,
            alpha=0.5
        )
        ax.set_axisbelow(True)

    # Abstände
    fig.tight_layout()

    fig.savefig(
        f"C:/Users/muell/Desktop/Uni/6. Semester/"
        f"Bachelorarbeit/assets/andere_neu/"
        f"boxplot_errors_correction-{tag}-{movement}-{mode}.svg",
        bbox_inches="tight"
    )

    plt.show()


def boxplot_klein(control, correction, movement, mode):

    plt.rcParams.update({
        "font.family": "DejaVu Serif",

        "font.size": 15,
        "axes.labelsize": 15,
        "axes.titlesize": 15,
        "xtick.labelsize": 15,
        "ytick.labelsize": 15,
        "legend.fontsize": 15,
    })

    fig, axs = plt.subplots(
        2, 1,
        figsize=(7, 6),
        sharex=True,
        sharey=True
    )

    # Boxplot Kontrollsatz
    axs[0].boxplot(
        control,
        orientation="horizontal"
    )

    # Boxplot Korrektursatz
    axs[1].boxplot(
        correction,
        orientation="horizontal"
    )

    # Überschriften
    axs[0].set_title(
        f"Kontrollsatz – {mode}, {movement} Bewegungen"
    )

    axs[1].set_title(
        f"Korrektursatz – {mode}, {movement} Bewegungen"
    )

    # Achsenbeschriftungen
    axs[1].set_xlabel("Fehler (mm)")

    # Gleiche x-Achse
    axs[1].set_xlim(0, 0.8)

    # Dezentes Gitter
    for ax in axs:
        ax.grid(
            axis="x",
            linestyle="--",
            linewidth=0.5,
            alpha=0.5
        )
        ax.set_axisbelow(True)

    # Abstände
    fig.tight_layout()

    fig.savefig(
        f"C:/Users/muell/Desktop/Uni/6. Semester/"
        f"Bachelorarbeit/assets/andere_neu/"
        f"boxplot_klein_errors_correction-{tag}-{movement}-{mode}.svg",
        bbox_inches="tight"
    )

    plt.show()





def filter_duplicates(data):
    control_rows = []
    correction_rows = []
    pairs = {}
    processed = set()

    for _, row in data.iterrows():
        seg_id = row["seg_id"]

        if seg_id in processed:
            continue

        idx = has_duplicate(row, data, processed)
        if idx:
            pairs[seg_id] = idx
            processed.add(seg_id)
            processed.add(idx)

    data_by_id = data.set_index("seg_id", drop=False)

    for ctrl_id, corr_id in pairs.items():
        ctrl_block = data_by_id.loc[ctrl_id]
        corr_block = data_by_id.loc[corr_id]

        control_rows.append(ctrl_block)
        correction_rows.append(corr_block)

    df_control = pd.concat(control_rows, ignore_index=True)
    df_correction = pd.concat(correction_rows, ignore_index=True)

    return df_control, df_correction


def has_duplicate(row, data, processed):
    for _, ctr in data.iterrows():
        if str(row["seg_id"]) == str(ctr["seg_id"]):
            continue

        if ctr["seg_id"] in processed:
            continue

        if (
            abs(row["sidtw_cmd_x"] - ctr["sidtw_cmd_x"]) < 0.5
            and abs(row["sidtw_cmd_y"] - ctr["sidtw_cmd_y"]) < 0.5
            and abs(row["sidtw_cmd_z"] - ctr["sidtw_cmd_z"]) < 0.5
        ):
            return ctr["seg_id"]

    return None


def split_movement(data):
    linear = []
    circular = []
    for _, row in data.iterrows():
        if row["movement"] == "linear":
            linear.append(row)
        else:
            circular.append(row)
    return pd.DataFrame(linear), pd.DataFrame(circular)


control, correction = filter_duplicates(data)
control_l, control_c = split_movement(control)
correction_l, correction_c = split_movement(correction)
print(len(control_l), len(correction_l))
print(len(control_c), len(correction_c))

# __________________________________________________________________________________________________________________________________________

# errors sidtw

errors_control_l = []
errors_control_c = []
errors_correction_l = []
errors_correction_c = []

stats = pd.DataFrame(columns=["metric", "control", "correction", "improvement"])

for _, row in control_l.iterrows():
    errors_control_l.append(error_sidtw(row, "control"))

for _, row in control_c.iterrows():
    errors_control_c.append(error_sidtw(row, "control"))

for ctrl, corr in zip(control_l.iterrows(), correction_l.iterrows()):
    errors_correction_l.append(error_sidtw(corr[1], "correction", ctrl[1]))

for ctrl, corr in zip(control_c.iterrows(), correction_c.iterrows()):
    errors_correction_c.append(error_sidtw(corr[1], "correction", ctrl[1]))



# linear movement
if len(errors_control_l) > 0:
    stats = statistics(errors_control_l, errors_correction_l)
    print("sidtw, linear: \n", stats)
    #histo(errors_control_l, errors_correction_l, "lineare", "sidtw")
    #boxplot(errors_control_l, errors_correction_l, "lineare", "sidtw")
    #histo_cumulative(errors_control_l, errors_correction_l, "lineare", "sidtw")


# circular movement
if len(errors_control_c) > 0:
    stats = statistics(errors_control_c, errors_correction_c)
    print("\nsidtw, zirkulär: \n", stats)
    #histo(errors_control_c, errors_correction_c, "zirkuläre", "sidtw")
    #boxplot(errors_control_c, errors_correction_c, "zirkuläre", "sidtw")
    #histo_cumulative(errors_control_c, errors_correction_c, "zirkuläre", "sidtw")


# all movement
errors_control = []
errors_correction = []
for _, row in control_l.iterrows():
    errors_control.append(error_sidtw(row, "control"))

for _, row in control_c.iterrows():
    errors_control.append(error_sidtw(row, "control"))

for ctrl, corr in zip(control_l.iterrows(), correction_l.iterrows()):
    errors_correction.append(error_sidtw(corr[1], "correction", ctrl[1]))

for ctrl, corr in zip(control_c.iterrows(), correction_c.iterrows()):
    errors_correction.append(error_sidtw(corr[1], "correction", ctrl[1]))

if len(errors_control) > 0:
    stats = statistics(errors_control, errors_correction)
    print("\nsidtw, alle: \n", stats)
    #histo(errors_control, errors_correction, "alle", "sidtw")
    boxplot(errors_control, errors_correction, "alle", "sidtw")
    boxplot_klein(errors_control, errors_correction, "alle", "sidtw")
    #histo_cumulative(errors_control, errors_correction, "alle", "sidtw")

# __________________________________________________________________________________________________________________________________________

# errors raw (traj_position)
"""errors_control_l = []
errors_control_c = []
errors_correction_l = []
errors_correction_c = []

stats = pd.DataFrame(columns=["metric", "control", "correction", "improvement"])

for _, row in control_l.iterrows():
    errors_control_l.append(error_raw(row, "control"))

for _, row in control_c.iterrows():
    errors_control_c.append(error_raw(row, "control"))

for ctrl, corr in zip(control_l.iterrows(), correction_l.iterrows()):
    errors_correction_l.append(error_raw(corr[1], "correction", ctrl[1]))

for ctrl, corr in zip(control_c.iterrows(), correction_c.iterrows()):
    errors_correction_c.append(error_raw(corr[1], "correction", ctrl[1]))


# linear movement
if len(errors_control_l) > 0:
    stats = statistics(errors_control_l, errors_correction_l)
    print("\n\nletzte 10 Punkte, lineare: \n", stats)
    histo(errors_control_l, errors_correction_l, "lineare", "letzte 10 Punkte")
    boxplot(errors_control_l, errors_correction_l, "lineare", "letzte 10 Punkte")
    histo_cumulative(errors_control_l, errors_correction_l, "lineare", "letzte 10 Punkte")


# circular movement
if len(errors_control_c) > 0:
    stats = statistics(errors_control_c, errors_correction_c)
    print("\nletzte 10 Punkte, zirkulär: \n", stats)
    histo(errors_control_c, errors_correction_c, "zirkuläre", "letzte 10 Punkte")
    boxplot(errors_control_c, errors_correction_c, "zirkuläre", "letzte 10 Punkte")
    histo_cumulative(errors_control_c, errors_correction_c, "zirkuläre", "letzte 10 Punkte")


# all movement
errors_control = []
errors_correction = []
for _, row in control_l.iterrows():
    errors_control.append(error_raw(row, "control"))

for _, row in control_c.iterrows():
    errors_control.append(error_raw(row, "control"))

for ctrl, corr in zip(control_l.iterrows(), correction_l.iterrows()):
    errors_correction.append(error_raw(corr[1], "correction", ctrl[1]))

for ctrl, corr in zip(control_c.iterrows(), correction_c.iterrows()):
    errors_correction.append(error_raw(corr[1], "correction", ctrl[1]))

if len(errors_control) > 0:
    stats = statistics(errors_control, errors_correction)
    print("\nletzte 10 Punkte, alle: \n", stats)
    histo(errors_control, errors_correction, "alle", "letzte 10 Punkte")
    boxplot(errors_control, errors_correction, "alle", "letzte 10 Punkte")
    histo_cumulative(errors_control, errors_correction, "alle", "letzte 10 Punkte")


# __________________________________________________________________________________________________________________________________________

# errors relative to segment endpoint
errors_control_l = []
errors_control_c = []
errors_correction_l = []
errors_correction_c = []

endpoints_l = []
endpoints_c = []
count = 0

for _, row in control_l.iterrows():
    if count == 9:
        endpoints_l.append([row["x_cmd"], row["y_cmd"], row["z_cmd"]])
    count += 1
    count %= 10

count = 0

for _, row in control_c.iterrows():
    if count == 9:
        endpoints_c.append([row["x_cmd"], row["y_cmd"], row["z_cmd"]])
    count += 1
    count %= 10




stats = pd.DataFrame(columns=["metric", "control", "correction", "improvement"])

i = 0
j = 0
for _, row in control_l.iterrows():
    endpoint = endpoints_l[i]
    errors_control_l.append(error_last_point(row, endpoint))
    j += 1
    if j == 10:
        j = 0
        i += 1

i = 0
j = 0
for _, row in control_c.iterrows():
    endpoint = endpoints_c[i]
    errors_control_c.append(error_last_point(row, endpoint))
    j += 1
    if j == 10:
        j = 0
        i += 1


i = 0
j = 0
for ctrl, corr in zip(control_l.iterrows(), correction_l.iterrows()):
    endpoint = endpoints_l[i]
    errors_correction_l.append(error_last_point(corr[1], endpoint))
    j += 1
    if j == 10:
        j = 0
        i += 1

i = 0
j = 0
for ctrl, corr in zip(control_c.iterrows(), correction_c.iterrows()):
    endpoint = endpoints_c[i]
    errors_correction_c.append(error_last_point(corr[1], endpoint))
    j += 1
    if j == 10:
        j = 0
        i += 1


# linear movement
if len(errors_control_l) > 0:
    stats = statistics(errors_control_l, errors_correction_l)
    print("\n\nEndpunkt, linear: \n", stats)
    histo(errors_control_l, errors_correction_l, "lineare", "Endpunkt")
    boxplot(errors_control_l, errors_correction_l, "lineare", "Endpunkt")
    histo_cumulative(errors_control_l, errors_correction_l, "lineare", "Endpunkt")


# circular movement
if len(errors_control_c) > 0:
    stats = statistics(errors_control_c, errors_correction_c)
    print("\nEndpunkt, zirkulär: \n", stats)
    histo(errors_control_c, errors_correction_c, "zirkuläre", "Endpunkt")
    boxplot(errors_control_c, errors_correction_c, "zirkuläre", "Endpunkt")
    histo_cumulative(errors_control_c, errors_correction_c, "zirkuläre", "Endpunkt")


# all movement
errors_control = []
errors_correction = []

i = 0
j = 0
for _, row in control_l.iterrows():
    endpoint = endpoints_l[i]
    errors_control.append(error_last_point(row, endpoint))
    j += 1
    if j == 10:
        j = 0
        i += 1

i = 0
j = 0
for _, row in control_c.iterrows():
    endpoint = endpoints_c[i]
    errors_control.append(error_last_point(row, endpoint))
    j += 1
    if j == 10:
        j = 0
        i += 1

i = 0
j = 0
for ctrl, corr in zip(control_l.iterrows(), correction_l.iterrows()):
    endpoint = endpoints_l[i]
    errors_correction.append(error_last_point(corr[1], endpoint))
    j += 1
    if j == 10:
        j = 0
        i += 1

i = 0
j = 0
for ctrl, corr in zip(control_c.iterrows(), correction_c.iterrows()):
    endpoint = endpoints_c[i]
    errors_correction.append(error_last_point(corr[1], endpoint))
    j += 1
    if j == 10:
        j = 0
        i += 1


if len(errors_control) > 0:
    stats = statistics(errors_control, errors_correction)
    print("\nEndpunkt, alle: \n", stats)
    histo(errors_control, errors_correction, "alle", "Endpunkt")
    boxplot(errors_control, errors_correction, "alle", "Endpunkt")
    histo_cumulative(errors_control, errors_correction, "alle", "Endpunkt")"""