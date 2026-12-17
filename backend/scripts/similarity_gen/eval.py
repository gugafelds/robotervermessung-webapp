import pandas as pd
import numpy as np
import matplotlib.pyplot as plt


def histo(data1, data2, title, mode, bins=None):
    bin_edges = np.histogram_bin_edges(
        np.concatenate([data1, data2]),
        bins=20
    )
    
    fig, axs = plt.subplots(2, 1, sharex=True, sharey=False, tight_layout=True)
    axs[0].hist(data1, bins=bin_edges)
    axs[1].hist(data2, bins=bin_edges)

    axs[0].tick_params(labelbottom=True)
    axs[1].tick_params(labelbottom=True)

    axs[0].set_title(f"total {title} data in {mode} set, top 100")
    axs[0].set_xlabel(f"{title} in {mode}")
    axs[0].set_ylabel("amount of points")

    axs[1].set_title(f"total {title} data in {mode} set, overall")
    axs[1].set_xlabel(f"{title} in {mode}")
    axs[1].set_ylabel("amount of points")

    print(f"mean ({title})\n top 100: ", np.mean(data1), " overall: ", np.mean(data2))
    print(f"median ({title})\n top 100: ", np.median(data1), " overall: ", np.median(data2))
    print(f"std dev ({title})\n top 100: ", np.std(data1), " overall: ", np.std(data2))

    """fig.savefig(
            f"C:/Users/muell/Desktop/Uni/6. Semester/Bachelorarbeit/assets/00_parameter_overall/{title}-{mode}.png",
            bbox_inches="tight",
    )
    plt.show()"""


"""top_100 = pd.read_csv(
    f"C:/Users/muell/Desktop/Uni/6. Semester/Bachelorarbeit/csvs/new/all-correction-top100.csv"
)"""

control_params = pd.read_csv(
    f"C:/Users/muell/Desktop/Uni/6. Semester/Bachelorarbeit/csvs/new/all-control-parameters.csv"
)

correction_params = pd.read_csv(
    f"C:/Users/muell/Desktop/Uni/6. Semester/Bachelorarbeit/csvs/new/all-correction-parameters.csv"
)

control_params_overall = pd.read_csv(
    f"C:/Users/muell/Desktop/Uni/6. Semester/Bachelorarbeit/csvs/new/all-control-parameters-overall.csv"
)

correction_params_overall = pd.read_csv(
    f"C:/Users/muell/Desktop/Uni/6. Semester/Bachelorarbeit/csvs/new/all-correction-parameters-overall.csv"
)


# movement
movement_control = np.array(control_params["movement_type"])
movement_control = [1 if x=="linear" else 0 for x in movement_control]
movement_control_overall = np.array(control_params_overall["movement_type"])
movement_control_overall = [1 if x=="linear" else 0 for x in movement_control_overall]
histo(movement_control, movement_control_overall, "movement", "control")

movement_correction = np.array(correction_params["movement_type"])
movement_correction = [1 if x=="linear" else 0 for x in movement_correction]
movement_correction_overall = np.array(correction_params_overall["movement_type"])
movement_correction_overall = [1 if x=="linear" else 0 for x in movement_correction_overall]
histo(movement_correction, movement_correction_overall, "movement", "correction")



# weight
histo(control_params["weight"], control_params_overall["weight"], "weight", "control")
histo(correction_params["weight"], correction_params_overall["weight"], "weight", "correction")


# length 
histo(control_params["length"], control_params_overall["length"], "length", "control", bins=20)
histo(correction_params["length"], correction_params_overall["length"], "length", "correction", bins=20)


# min_vel
histo(control_params["min_vel"], control_params_overall["min_vel"], "min_vel", "control", bins=20)
histo(correction_params["min_vel"], correction_params_overall["min_vel"], "min_vel", "correction", bins=20)


# max_vel
histo(control_params["max_vel"], control_params_overall["max_vel"], "max_vel", "control", bins=20)
histo(correction_params["max_vel"], correction_params_overall["max_vel"], "max_vel", "correction", bins=20)


# min_accel
histo(control_params["min_accel"], control_params_overall["min_accel"], "min_accel", "control", bins=20)
histo(correction_params["min_accel"], correction_params_overall["min_accel"], "min_accel", "correction", bins=20)


# max_accel
histo(control_params["max_accel"], control_params_overall["max_accel"], "max_accel", "control", bins=20)
histo(correction_params["max_accel"], correction_params_overall["max_accel"], "max_accel", "correction", bins=20)


# joint 1
histo(control_params["joint_1"], control_params_overall["joint_1"], "joint_1", "control", bins=20)
histo(correction_params["joint_1"], correction_params_overall["joint_1"], "joint_1", "correction", bins=20)


# joint 2
histo(control_params["joint_2"], control_params_overall["joint_2"], "joint_2", "control", bins=20)
histo(correction_params["joint_2"], correction_params_overall["joint_2"], "joint_2", "correction", bins=20)


# joint 3
histo(control_params["joint_3"], control_params_overall["joint_3"], "joint_3", "control", bins=20)
histo(correction_params["joint_3"], correction_params_overall["joint_3"], "joint_3", "correction", bins=20)


# joint 4
histo(control_params["joint_4"], control_params_overall["joint_4"], "joint_4", "control", bins=20)
histo(correction_params["joint_4"], correction_params_overall["joint_4"], "joint_4", "correction", bins=20)


# joint 5
histo(control_params["joint_5"], control_params_overall["joint_5"], "joint_5", "control", bins=20)
histo(correction_params["joint_5"], correction_params_overall["joint_5"], "joint_5", "correction", bins=20)


# joint 6
histo(control_params["joint_6"], control_params_overall["joint_6"], "joint_6", "control", bins=20)
histo(correction_params["joint_6"], correction_params_overall["joint_6"], "joint_6", "correction", bins=20)