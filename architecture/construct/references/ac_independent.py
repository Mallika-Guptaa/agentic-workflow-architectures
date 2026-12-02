"""PRIVATE independent AC admittance builder (standard pi-model), written WITHOUT PYPOWER."""
import math
import numpy as np

BUS_I, GS, BS = 0, 4, 5
F_BUS, T_BUS, BR_R, BR_X, BR_B, TAP, SHIFT, BR_STATUS = 0, 1, 2, 3, 4, 8, 9, 10


def ybus(case):
    bus, branch, base = case['bus'], case['branch'], float(case['baseMVA'])
    br = branch[branch[:, BR_STATUS] > 0]
    index = {int(b): i for i, b in enumerate(bus[:, BUS_I])}
    nb, nl = len(bus), len(br)
    Ys = 1.0 / (br[:, BR_R] + 1j * br[:, BR_X])
    Bc = br[:, BR_B]
    tap = np.where(br[:, TAP] == 0, 1.0, br[:, TAP]) * np.exp(1j * math.pi / 180 * br[:, SHIFT])
    Ytt = Ys + 1j * Bc / 2
    Yff = Ytt / (tap * np.conj(tap))
    Yft = -Ys / np.conj(tap)
    Ytf = -Ys / tap
    f = np.array([index[int(x)] for x in br[:, F_BUS]])
    t = np.array([index[int(x)] for x in br[:, T_BUS]])
    Yf = np.zeros((nl, nb), complex)
    Yt = np.zeros((nl, nb), complex)
    Yf[np.arange(nl), f] += Yff
    Yf[np.arange(nl), t] += Yft
    Yt[np.arange(nl), f] += Ytf
    Yt[np.arange(nl), t] += Ytt
    Cf = np.zeros((nl, nb))
    Cf[np.arange(nl), f] = 1
    Ct = np.zeros((nl, nb))
    Ct[np.arange(nl), t] = 1
    Ysh = (bus[:, GS] + 1j * bus[:, BS]) / base
    Y = Cf.T @ Yf + Ct.T @ Yt + np.diag(Ysh)
    return Y, Yf, Yt
