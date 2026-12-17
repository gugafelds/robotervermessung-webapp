import pandas as pd
import matplotlib.pyplot as plt

from sklearn.ensemble import HistGradientBoostingRegressor

from sklearn.model_selection import (
    KFold, 
    LeaveOneOut, 
    cross_val_predict
)

from sklearn.dummy import DummyRegressor

data = pd.read_csv(
    "C:/Users/muell/Desktop/Arbeit/Robotervermessung/csvs/"
    "wdh_genauigkeit_all_complete_start.csv"
)



data["stop_points"] = data["stop_points"].str.strip("[]").astype(float)


feature_columns = [
    "weight",
    "max_vel",
    "min_accel",
    "max_accel",
    "x_start",
    "y_start",
    "z_start",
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
    "duration",
    "length",
]


data = data.loc[
    data["wdh_genauigkeit"].isna() | (data["wdh_genauigkeit"] >= 0.5)
].copy()

print("cutoff: > 0.5")

X = data[feature_columns]
y = data["wdh_genauigkeit"]

# Fehlende Werte entfernen
valid = X.notna().all(axis=1) & y.notna()
X = X.loc[valid]
y = y.loc[valid]


cv = KFold(n_splits=10, shuffle=True, random_state=42)

model = HistGradientBoostingRegressor(
    loss="absolute_error",
    max_iter=5000,
    max_leaf_nodes=16,
    learning_rate=0.01,
    min_samples_leaf=5,
    l2_regularization=0.8,
    random_state=42,
)

dummy_regr = DummyRegressor()
dummy_regr.fit(X, y)
dummy_pred = cross_val_predict(dummy_regr, X, y, cv=cv)


y_pred = cross_val_predict(model, X, y, cv=cv)


residuals = y - y_pred
res_dummy = y - dummy_pred


fig, ax1 = plt.subplots()
ax1.scatter(y, residuals, alpha=0.5)
ax1.scatter(y, res_dummy, alpha=0.5, c="red", s=1)

ax1.set(
    xlabel="Wiederholgenauigkeit",
    ylabel="Abweichung der Vorhersage mit HGB",
    title="Abweichung der Vorhersage des HGB von der gemessenen Wiederholgenauigkeit",
)
ax1.grid()
"""ax2.set(
    xlabel="Wiederholgenauigkeit",
    ylabel="Abweichung der Vorhersage mit Dummy",
    title="Abweichung der Vorhersage des Dummy von der gemessenen Wiederholgenauigkeit",
)
ax2.grid()"""

"""fig.savefig("C:/Users/muell/Desktop/Arbeit/Robotervermessung/assets/wdh_genauigkeit"
    "Vorhersage_dummy_vs_HGB_best_params_0_4.jpg")"""
plt.show()


results = pd.DataFrame({"actual": y, "predicted": y_pred})

results["absolute_error"] = (results["actual"] - results["predicted"]).abs()

results["error"] = results["actual"] - results["predicted"]

results["Bereich"] = pd.cut(results["actual"], bins=5)

print("HGB:")
print(
    results.groupby("Bereich", observed=True).agg(
        Anzahl=("actual", "count"),
        MAE=("absolute_error", "mean"),
        Mittlerer_Fehler=("error", "mean"),
    )
)


results_dummy = pd.DataFrame({"actual": y, "predicted": dummy_pred})

results_dummy["absolute_error"] = (
    results_dummy["actual"] - results_dummy["predicted"]
).abs()

results_dummy["error"] = results_dummy["actual"] - results_dummy["predicted"]

results_dummy["Bereich"] = pd.cut(results_dummy["actual"], bins=5)

print("\nDummy:")
print(
    results_dummy.groupby("Bereich", observed=True).agg(
        Anzahl=("actual", "count"),
        MAE=("absolute_error", "mean"),
        Mittlerer_Fehler=("error", "mean"),
    )
)
